"""Emprunts, retours, prolongations, retards (F7 à F10, F14 à F16)."""
from flask import Blueprint, current_app, g, jsonify, request
from sqlalchemy import desc

from ..decorators import role_required
from ..models import Emprunt, Livre, Role, Utilisateur
from ..services import emprunt_service
from ..services.emprunt_service import RegleEmpruntError

bp = Blueprint("emprunts", __name__, url_prefix="/api")


# ---------------------------------------------------------------- Adhérent
@bp.get("/mes-emprunts")
@role_required(Role.ADHERENT)
def mes_emprunts():
    base = Emprunt.query.filter(Emprunt.utilisateur_id == g.current_user.id)
    en_cours = (
        base.filter(Emprunt.date_retour_effective.is_(None))
        .order_by(Emprunt.date_retour_prevue)
        .all()
    )
    historique = (
        base.filter(Emprunt.date_retour_effective.isnot(None))
        .order_by(desc(Emprunt.date_retour_effective))
        .all()
    )
    nb_retards = sum(1 for e in en_cours if e.est_en_retard())
    return jsonify(
        {
            "en_cours": [e.to_dict() for e in en_cours],
            "historique": [e.to_dict() for e in historique],
            "nb_retards": nb_retards,
            "max_loans": current_app.config["MAX_LOANS"],
        }
    )


@bp.post("/emprunts/<int:emprunt_id>/prolonger")
@role_required(Role.ADHERENT)
def prolonger(emprunt_id):
    try:
        emprunt = emprunt_service.prolonger(emprunt_id, g.current_user.id)
        return jsonify(
            {
                "message": f"Emprunt prolongé : nouveau retour prévu le {emprunt.date_retour_prevue:%d/%m/%Y}.",
                "emprunt": emprunt.to_dict(),
            }
        )
    except RegleEmpruntError as erreur:
        return jsonify({"error": str(erreur)}), 400


# ---------------------------------------------------------- Bibliothécaire
@bp.get("/emprunts")
@role_required(Role.BIBLIOTHECAIRE)
def liste_en_cours():
    emprunts = (
        Emprunt.query.filter(Emprunt.date_retour_effective.is_(None))
        .order_by(Emprunt.date_retour_prevue)
        .all()
    )
    return jsonify({"emprunts": [e.to_dict() for e in emprunts]})


@bp.get("/emprunts/retards")
@role_required(Role.BIBLIOTHECAIRE)
def retards():
    emprunts = emprunt_service.lister_retards()
    return jsonify({"emprunts": [e.to_dict() for e in emprunts]})


@bp.get("/emprunts/nouveau-options")
@role_required(Role.BIBLIOTHECAIRE)
def nouveau_options():
    adherents = (
        Utilisateur.query.filter_by(role=Role.ADHERENT, actif=True)
        .order_by(Utilisateur.nom, Utilisateur.prenom)
        .all()
    )
    livres = Livre.query.filter(Livre.exemplaires_disponibles > 0).order_by(Livre.titre).all()
    return jsonify(
        {
            "adherents": [u.to_dict() for u in adherents],
            "livres": [l.to_dict() for l in livres],
            "loan_days": current_app.config["LOAN_DAYS"],
            "max_loans": current_app.config["MAX_LOANS"],
        }
    )


@bp.post("/emprunts")
@role_required(Role.BIBLIOTHECAIRE)
def creer():
    data = request.get_json(silent=True) or {}
    try:
        utilisateur_id = int(data.get("utilisateur_id"))
        livre_id = int(data.get("livre_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "Adhérent et livre obligatoires."}), 400

    try:
        emprunt = emprunt_service.creer_emprunt(utilisateur_id, livre_id)
        return (
            jsonify(
                {
                    "message": (
                        f"Emprunt enregistré : « {emprunt.livre.titre} » pour {emprunt.utilisateur.nom_complet}, "
                        f"retour prévu le {emprunt.date_retour_prevue:%d/%m/%Y}."
                    ),
                    "emprunt": emprunt.to_dict(),
                }
            ),
            201,
        )
    except RegleEmpruntError as erreur:
        return jsonify({"error": str(erreur)}), 400


@bp.post("/emprunts/<int:emprunt_id>/retour")
@role_required(Role.BIBLIOTHECAIRE)
def retour(emprunt_id):
    try:
        emprunt = emprunt_service.enregistrer_retour(emprunt_id)
        return jsonify(
            {
                "message": f"Retour enregistré : « {emprunt.livre.titre} ».",
                "emprunt": emprunt.to_dict(),
            }
        )
    except RegleEmpruntError as erreur:
        return jsonify({"error": str(erreur)}), 400

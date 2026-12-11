"""Espace bibliothécaire : livres, catégories, adhérents, statistiques (F11, F12, F13, F17)."""
from datetime import date

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import desc, func, or_

from ..decorators import role_required
from ..extensions import db
from ..models import Categorie, Emprunt, Livre, Role, Utilisateur

bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def _isbn_deja_utilise(isbn, livre_courant_id=None):
    if not isbn:
        return False
    existant = Livre.query.filter_by(isbn=isbn).first()
    return existant is not None and existant.id != livre_courant_id


def _valider_livre_payload(data: dict, livre_courant_id: int | None = None):
    erreurs = {}
    titre = (data.get("titre") or "").strip()
    auteur = (data.get("auteur") or "").strip()
    isbn = (data.get("isbn") or "").strip() or None
    resume = (data.get("resume") or "").strip() or None

    if not titre:
        erreurs["titre"] = "Ce champ est obligatoire."
    elif len(titre) > 200:
        erreurs["titre"] = "200 caractères maximum."

    if not auteur:
        erreurs["auteur"] = "Ce champ est obligatoire."
    elif len(auteur) > 120:
        erreurs["auteur"] = "120 caractères maximum."

    if isbn and len(isbn) > 20:
        erreurs["isbn"] = "20 caractères maximum."
    elif _isbn_deja_utilise(isbn, livre_courant_id):
        erreurs["isbn"] = "Cet ISBN existe déjà dans le catalogue."

    if resume and len(resume) > 3000:
        erreurs["resume"] = "3000 caractères maximum."

    annee = data.get("annee_publication")
    if annee in ("", None):
        annee = None
    else:
        try:
            annee = int(annee)
            if not (1000 <= annee <= date.today().year + 1):
                erreurs["annee_publication"] = "Année invalide."
        except (TypeError, ValueError):
            erreurs["annee_publication"] = "Année invalide."

    total = data.get("exemplaires_total")
    if total in ("", None):
        erreurs["exemplaires_total"] = "Ce champ est obligatoire."
    else:
        try:
            total = int(total)
            if not (0 <= total <= 1000):
                erreurs["exemplaires_total"] = "Entre 0 et 1000."
        except (TypeError, ValueError):
            erreurs["exemplaires_total"] = "Nombre invalide."

    cat_id = data.get("categorie_id")
    if cat_id in ("", None, 0, "0"):
        cat_id = None
    else:
        try:
            cat_id = int(cat_id)
            if db.session.get(Categorie, cat_id) is None:
                erreurs["categorie_id"] = "Catégorie introuvable."
        except (TypeError, ValueError):
            erreurs["categorie_id"] = "Catégorie invalide."

    return erreurs, {
        "titre": titre,
        "auteur": auteur,
        "isbn": isbn,
        "resume": resume,
        "annee_publication": annee,
        "exemplaires_total": total,
        "categorie_id": cat_id,
    }


# ------------------------------------------------------------------ Livres
@bp.get("/livres")
@role_required(Role.BIBLIOTHECAIRE)
def livres():
    terme = request.args.get("q", "").strip()[:100]
    page = max(1, request.args.get("page", 1, type=int))
    requete = Livre.query
    if terme:
        motif = f"%{terme}%"
        requete = requete.filter(or_(Livre.titre.ilike(motif), Livre.auteur.ilike(motif)))
    pagination = requete.order_by(Livre.titre).paginate(
        page=page, per_page=current_app.config["BOOKS_PER_PAGE"], error_out=False
    )
    return jsonify(
        {
            "items": [l.to_dict() for l in pagination.items],
            "page": pagination.page,
            "pages": pagination.pages,
            "total": pagination.total,
            "per_page": pagination.per_page,
            "has_prev": pagination.has_prev,
            "has_next": pagination.has_next,
        }
    )


@bp.post("/livres")
@role_required(Role.BIBLIOTHECAIRE)
def livre_nouveau():
    data = request.get_json(silent=True) or {}
    erreurs, champs = _valider_livre_payload(data)
    if erreurs:
        return jsonify({"error": "Données invalides.", "errors": erreurs}), 400

    livre = Livre(
        titre=champs["titre"],
        auteur=champs["auteur"],
        isbn=champs["isbn"],
        resume=champs["resume"],
        annee_publication=champs["annee_publication"],
        exemplaires_total=champs["exemplaires_total"],
        exemplaires_disponibles=champs["exemplaires_total"],
        categorie_id=champs["categorie_id"],
    )
    db.session.add(livre)
    db.session.commit()
    return jsonify({"message": f"Livre « {livre.titre} » ajouté.", "livre": livre.to_dict()}), 201


@bp.put("/livres/<int:livre_id>")
@role_required(Role.BIBLIOTHECAIRE)
def livre_modifier(livre_id):
    livre = db.get_or_404(Livre, livre_id)
    data = request.get_json(silent=True) or {}
    erreurs, champs = _valider_livre_payload(data, livre.id)
    en_cours = livre.emprunts.filter(Emprunt.date_retour_effective.is_(None)).count()
    if not erreurs.get("exemplaires_total") and champs["exemplaires_total"] < en_cours:
        erreurs["exemplaires_total"] = (
            f"Impossible : {en_cours} exemplaire(s) sont actuellement empruntés."
        )
    if erreurs:
        return jsonify({"error": "Données invalides.", "errors": erreurs}), 400

    livre.titre = champs["titre"]
    livre.auteur = champs["auteur"]
    livre.isbn = champs["isbn"]
    livre.resume = champs["resume"]
    livre.annee_publication = champs["annee_publication"]
    livre.categorie_id = champs["categorie_id"]
    livre.exemplaires_total = champs["exemplaires_total"]
    livre.exemplaires_disponibles = livre.exemplaires_total - en_cours
    db.session.commit()
    return jsonify({"message": f"Livre « {livre.titre} » modifié.", "livre": livre.to_dict()})


@bp.delete("/livres/<int:livre_id>")
@role_required(Role.BIBLIOTHECAIRE)
def livre_supprimer(livre_id):
    livre = db.get_or_404(Livre, livre_id)
    if livre.emprunts.count() > 0:
        return (
            jsonify(
                {"error": "Suppression impossible : ce livre a des emprunts (en cours ou passés)."}
            ),
            400,
        )
    titre = livre.titre
    db.session.delete(livre)
    db.session.commit()
    return jsonify({"message": f"Livre « {titre} » supprimé."})


# -------------------------------------------------------------- Catégories
@bp.get("/categories")
@role_required(Role.BIBLIOTHECAIRE)
def categories():
    liste = (
        db.session.query(Categorie, func.count(Livre.id))
        .outerjoin(Livre)
        .group_by(Categorie.id)
        .order_by(Categorie.nom)
        .all()
    )
    return jsonify({"categories": [c.to_dict(nb_livres=nb) for c, nb in liste]})


@bp.post("/categories")
@role_required(Role.BIBLIOTHECAIRE)
def categorie_nouvelle():
    data = request.get_json(silent=True) or {}
    nom = (data.get("nom") or "").strip()
    if not nom:
        return jsonify({"error": "Le nom est obligatoire.", "errors": {"nom": "Ce champ est obligatoire."}}), 400
    if len(nom) > 80:
        return jsonify({"error": "80 caractères maximum.", "errors": {"nom": "80 caractères maximum."}}), 400
    if Categorie.query.filter(func.lower(Categorie.nom) == nom.lower()).first():
        return jsonify({"error": "Cette catégorie existe déjà.", "errors": {"nom": "Cette catégorie existe déjà."}}), 400

    categorie = Categorie(nom=nom)
    db.session.add(categorie)
    db.session.commit()
    return jsonify({"message": "Catégorie ajoutée.", "categorie": categorie.to_dict(nb_livres=0)}), 201


@bp.delete("/categories/<int:categorie_id>")
@role_required(Role.BIBLIOTHECAIRE)
def categorie_supprimer(categorie_id):
    categorie = db.get_or_404(Categorie, categorie_id)
    if categorie.livres.count() > 0:
        return (
            jsonify({"error": "Suppression impossible : des livres utilisent cette catégorie."}),
            400,
        )
    db.session.delete(categorie)
    db.session.commit()
    return jsonify({"message": "Catégorie supprimée."})


# --------------------------------------------------------------- Adhérents
@bp.get("/adherents")
@role_required(Role.BIBLIOTHECAIRE)
def adherents():
    liste = (
        Utilisateur.query.filter_by(role=Role.ADHERENT)
        .order_by(Utilisateur.nom, Utilisateur.prenom)
        .all()
    )
    return jsonify({"adherents": [u.to_dict() for u in liste]})


@bp.post("/adherents/<int:utilisateur_id>/basculer")
@role_required(Role.BIBLIOTHECAIRE)
def adherent_basculer(utilisateur_id):
    utilisateur = db.get_or_404(Utilisateur, utilisateur_id)
    if utilisateur.role != Role.ADHERENT:
        return jsonify({"error": "Seuls les comptes adhérents peuvent être désactivés ici."}), 400
    utilisateur.actif = not utilisateur.actif
    db.session.commit()
    etat = "activé" if utilisateur.actif else "désactivé"
    return jsonify(
        {"message": f"Compte de {utilisateur.nom_complet} {etat}.", "utilisateur": utilisateur.to_dict()}
    )


# ------------------------------------------------------------ Statistiques
@bp.get("/statistiques")
@role_required(Role.BIBLIOTHECAIRE)
def statistiques():
    from ..services.emprunt_service import lister_retards

    top = (
        db.session.query(Livre.titre, Livre.auteur, func.count(Emprunt.id).label("nb"))
        .join(Emprunt, Emprunt.livre_id == Livre.id)
        .group_by(Livre.id, Livre.titre, Livre.auteur)
        .order_by(desc("nb"), Livre.titre)
        .limit(5)
        .all()
    )
    stats = {
        "nb_livres": Livre.query.count(),
        "nb_adherents": Utilisateur.query.filter_by(role=Role.ADHERENT).count(),
        "nb_en_cours": Emprunt.query.filter(Emprunt.date_retour_effective.is_(None)).count(),
        "nb_retards": len(lister_retards()),
    }
    return jsonify(
        {
            "stats": stats,
            "top": [{"titre": t, "auteur": a, "nb": nb} for t, a, nb in top],
        }
    )

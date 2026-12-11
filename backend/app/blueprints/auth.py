"""Inscription, connexion, déconnexion, changement de mot de passe (F4, F5, F6)."""
import re

from flask import Blueprint, g, jsonify, request

from ..auth_tokens import generer_token
from ..decorators import login_required
from ..extensions import db
from ..models import Role, Utilisateur

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _donnees_json() -> dict:
    return request.get_json(silent=True) or {}


@bp.post("/inscription")
def inscription():
    data = _donnees_json()
    nom = (data.get("nom") or "").strip()
    prenom = (data.get("prenom") or "").strip()
    email = (data.get("email") or "").strip().lower()
    mot_de_passe = data.get("mot_de_passe") or ""
    confirmation = data.get("confirmation") or ""

    erreurs = {}
    if not nom:
        erreurs["nom"] = "Ce champ est obligatoire."
    elif len(nom) > 80:
        erreurs["nom"] = "80 caractères maximum."
    if not prenom:
        erreurs["prenom"] = "Ce champ est obligatoire."
    elif len(prenom) > 80:
        erreurs["prenom"] = "80 caractères maximum."
    if not email:
        erreurs["email"] = "Ce champ est obligatoire."
    elif len(email) > 120 or not _EMAIL_RE.match(email):
        erreurs["email"] = "E-mail invalide."
    elif Utilisateur.query.filter_by(email=email).first():
        erreurs["email"] = "Cette adresse e-mail est déjà utilisée."
    if not mot_de_passe:
        erreurs["mot_de_passe"] = "Ce champ est obligatoire."
    elif not (8 <= len(mot_de_passe) <= 128):
        erreurs["mot_de_passe"] = "8 à 128 caractères."
    if confirmation != mot_de_passe:
        erreurs["confirmation"] = "Les mots de passe diffèrent."

    if erreurs:
        return jsonify({"error": "Données invalides.", "errors": erreurs}), 400

    # Le rôle est fixé côté serveur : une inscription crée toujours un ADHERENT.
    utilisateur = Utilisateur(nom=nom, prenom=prenom, email=email, role=Role.ADHERENT)
    utilisateur.definir_mot_de_passe(mot_de_passe)
    db.session.add(utilisateur)
    db.session.commit()
    return jsonify(
        {"message": "Compte créé. Vous pouvez vous connecter.", "utilisateur": utilisateur.to_dict()}
    ), 201


@bp.post("/connexion")
def connexion():
    data = _donnees_json()
    email = (data.get("email") or "").strip().lower()
    mot_de_passe = data.get("mot_de_passe") or ""
    if not email or not mot_de_passe:
        return jsonify({"error": "E-mail et mot de passe obligatoires."}), 400

    utilisateur = Utilisateur.query.filter_by(email=email).first()
    # Message volontairement identique si l'e-mail ou le mot de passe est faux.
    if utilisateur is None or not utilisateur.verifier_mot_de_passe(mot_de_passe):
        return jsonify({"error": "E-mail ou mot de passe incorrect."}), 401
    if not utilisateur.actif:
        return jsonify({"error": "Ce compte est désactivé. Contactez la bibliothèque."}), 403

    token = generer_token(utilisateur.id)
    return jsonify({"token": token, "utilisateur": utilisateur.to_dict()})


@bp.post("/deconnexion")
@login_required
def deconnexion():
    return jsonify({"message": "Vous êtes déconnecté."})


@bp.get("/moi")
@login_required
def moi():
    return jsonify({"utilisateur": g.current_user.to_dict()})


@bp.post("/mot-de-passe")
@login_required
def mot_de_passe():
    data = _donnees_json()
    ancien = data.get("ancien") or ""
    nouveau = data.get("nouveau") or ""
    confirmation = data.get("confirmation") or ""

    erreurs = {}
    if not ancien:
        erreurs["ancien"] = "Ce champ est obligatoire."
    elif not g.current_user.verifier_mot_de_passe(ancien):
        erreurs["ancien"] = "Mot de passe actuel incorrect."
    if not nouveau:
        erreurs["nouveau"] = "Ce champ est obligatoire."
    elif not (8 <= len(nouveau) <= 128):
        erreurs["nouveau"] = "8 à 128 caractères."
    if confirmation != nouveau:
        erreurs["confirmation"] = "Les mots de passe diffèrent."

    if erreurs:
        return jsonify({"error": "Données invalides.", "errors": erreurs}), 400

    g.current_user.definir_mot_de_passe(nouveau)
    db.session.commit()
    return jsonify({"message": "Mot de passe modifié."})

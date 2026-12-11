"""Gestion des jetons d'authentification signés (Bearer token)."""
from flask import current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from .extensions import db
from .models import Utilisateur

_SALT = "biblio-auth-token"


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=_SALT)


def generer_token(utilisateur_id: int) -> str:
    """Génère un jeton signé contenant l'identifiant utilisateur."""
    return _serializer().dumps({"uid": utilisateur_id})


def verifier_token(token: str) -> Utilisateur | None:
    """Vérifie le jeton et retourne l'utilisateur actif correspondant, sinon None."""
    if not token:
        return None
    try:
        data = _serializer().loads(token, max_age=current_app.config["TOKEN_EXPIRATION"])
    except (BadSignature, SignatureExpired):
        return None
    uid = data.get("uid")
    if not isinstance(uid, int):
        return None
    utilisateur = db.session.get(Utilisateur, uid)
    if utilisateur is None or not utilisateur.actif:
        return None
    return utilisateur


def charger_utilisateur_requete() -> None:
    """Extrait le jeton Bearer de l'en-tête Authorization et peuple g.current_user."""
    g.current_user = None
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[7:].strip()
        g.current_user = verifier_token(token)

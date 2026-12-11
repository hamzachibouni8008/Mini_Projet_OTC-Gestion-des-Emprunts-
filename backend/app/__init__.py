"""Application Flask (API JSON) : gestion des emprunts d'une bibliothèque universitaire."""
import os
import secrets
from pathlib import Path

from flask import Flask, jsonify, make_response, request

from .auth_tokens import charger_utilisateur_requete
from .config import Config
from .extensions import db


def _configurer_cle_secrete(app: Flask) -> None:
    """Refuse de démarrer en production sans vraie clé secrète."""
    cle = app.config.get("SECRET_KEY")
    if cle and not cle.startswith("change-me"):
        return
    if app.config.get("TESTING") or os.environ.get("APP_ENV") == "development":
        app.config["SECRET_KEY"] = secrets.token_hex(32)
        app.logger.warning(
            "SECRET_KEY absente : clé temporaire (les jetons seront invalidés au redémarrage)."
        )
        return
    raise RuntimeError(
        "SECRET_KEY manquante. Définissez-la dans .env (voir .env.example) ou en variable d'environnement."
    )


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    os.makedirs(app.instance_path, exist_ok=True)
    _configurer_cle_secrete(app)
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        chemin = Path(app.instance_path) / "bibliotheque.db"
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{chemin.as_posix()}"

    db.init_app(app)

    from . import models  # noqa: F401  (enregistre les modèles)
    from .blueprints import admin, auth, catalogue, emprunts

    for module in (catalogue, auth, emprunts, admin):
        app.register_blueprint(module.bp)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/config")
    def public_config():
        return jsonify(
            {
                "loan_days": app.config["LOAN_DAYS"],
                "max_loans": app.config["MAX_LOANS"],
                "extension_days": app.config["EXTENSION_DAYS"],
                "books_per_page": app.config["BOOKS_PER_PAGE"],
            }
        )

    @app.before_request
    def _gerer_preflight_et_auth():
        if request.method == "OPTIONS":
            return make_response("", 204)
        charger_utilisateur_requete()

    @app.after_request
    def _en_tetes_cors_et_securite(reponse):
        origine = request.headers.get("Origin")
        autorisees = app.config.get("CORS_ORIGINS", [])
        if "*" in autorisees:
            reponse.headers["Access-Control-Allow-Origin"] = "*"
            reponse.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            reponse.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        elif origine and origine in autorisees:
            reponse.headers["Access-Control-Allow-Origin"] = origine
            reponse.headers["Vary"] = "Origin"
            reponse.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            reponse.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        reponse.headers.setdefault("X-Content-Type-Options", "nosniff")
        reponse.headers.setdefault("X-Frame-Options", "DENY")
        reponse.headers.setdefault("Referrer-Policy", "same-origin")
        return reponse

    _enregistrer_erreurs(app)

    from .cli import enregistrer_commandes

    enregistrer_commandes(app)

    return app


def _enregistrer_erreurs(app: Flask) -> None:
    messages = {
        400: "Requête invalide.",
        401: "Authentification requise.",
        403: "Accès refusé : vous n'avez pas les droits pour cette ressource.",
        404: "Ressource introuvable.",
        405: "Méthode non autorisée.",
        500: "Erreur interne du serveur. Veuillez réessayer.",
    }

    def gerer(erreur):
        code = getattr(erreur, "code", 500)
        if code == 500:
            db.session.rollback()
        return jsonify({"error": messages.get(code, "Erreur.")}), code

    for code in messages:
        app.register_error_handler(code, gerer)

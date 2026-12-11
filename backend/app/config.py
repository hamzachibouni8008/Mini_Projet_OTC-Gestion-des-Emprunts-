"""Configuration lue depuis les variables d'environnement (fichier .env en local)."""
import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")  # None -> SQLite dans instance/
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    CORS_ORIGINS = [
        o.strip()
        for o in os.environ.get("CORS_ORIGINS", "*").split(",")
        if o.strip()
    ]
    TOKEN_EXPIRATION = int(os.environ.get("TOKEN_EXPIRATION", 86400))

    # Règles de gestion (cahier des charges, section 2.1)
    LOAN_DAYS = int(os.environ.get("LOAN_DAYS", 14))
    MAX_LOANS = int(os.environ.get("MAX_LOANS", 3))
    EXTENSION_DAYS = int(os.environ.get("EXTENSION_DAYS", 7))

    BOOKS_PER_PAGE = 10

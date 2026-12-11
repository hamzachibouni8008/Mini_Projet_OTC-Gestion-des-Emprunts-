"""Extensions Flask partagées (instanciées ici pour éviter les imports circulaires)."""
import sqlite3

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def _activer_cles_etrangeres_sqlite(dbapi_connection, _record):
    """SQLite n'applique pas les clés étrangères par défaut : on les active."""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

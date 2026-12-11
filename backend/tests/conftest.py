"""Fixtures communes : application sur base SQLite en mémoire, fabriques de données."""
import itertools
import json
import os
from datetime import date, timedelta

import pytest
from flask import g

from app import create_app
from app.extensions import db
from app.models import Categorie, Emprunt, Livre, Role, Utilisateur
from tests import helpers


@pytest.fixture
def app():
    application = create_app(
        {"TESTING": True, "SECRET_KEY": "cle-de-test", "SQLALCHEMY_DATABASE_URI": "sqlite://"}
    )

    @application.teardown_request
    def _vider_g(exc):
        for cle in list(g):
            g.pop(cle)

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def creer_utilisateur(app):
    compteur = itertools.count(1)

    def _creer(role=Role.ADHERENT, actif=True, email=None, nom="Dupont", prenom="Jean"):
        n = next(compteur)
        u = Utilisateur(
            nom=nom,
            prenom=prenom,
            role=role,
            actif=actif,
            email=email or f"user{n}@example.com",
        )
        u.definir_mot_de_passe(helpers.MDP)
        db.session.add(u)
        db.session.commit()
        return u

    return _creer


@pytest.fixture
def creer_livre(app):
    compteur = itertools.count(1)

    def _creer(titre=None, auteur="Auteur", total=2, dispo=None, categorie=None, isbn=None):
        n = next(compteur)
        livre = Livre(
            titre=titre or f"Livre {n:02d}",
            auteur=auteur,
            exemplaires_total=total,
            exemplaires_disponibles=total if dispo is None else dispo,
            categorie=categorie,
            isbn=isbn,
        )
        db.session.add(livre)
        db.session.commit()
        return livre

    return _creer


@pytest.fixture
def creer_categorie(app):
    def _creer(nom):
        c = Categorie(nom=nom)
        db.session.add(c)
        db.session.commit()
        return c

    return _creer


@pytest.fixture
def emprunt_passe(app):
    """Crée un emprunt daté dans le passé. retour_il_y_a=None -> emprunt en cours (stock décrémenté)."""

    def _creer(utilisateur, livre, jours_depuis=0, retour_il_y_a=None, prolonge=False):
        aujourdhui = date.today()
        debut = aujourdhui - timedelta(days=jours_depuis)
        e = Emprunt(
            utilisateur=utilisateur,
            livre=livre,
            date_emprunt=debut,
            date_retour_prevue=debut + timedelta(days=14),
            prolonge=prolonge,
            date_retour_effective=None
            if retour_il_y_a is None
            else aujourdhui - timedelta(days=retour_il_y_a),
        )
        db.session.add(e)
        if retour_il_y_a is None:
            livre.exemplaires_disponibles -= 1
        db.session.commit()
        return e

    return _creer


@pytest.fixture
def connecte(app, creer_utilisateur):
    """Retourne (client authentifié, utilisateur) pour le rôle demandé."""

    def _connecte(role=Role.ADHERENT, **kwargs):
        utilisateur = creer_utilisateur(role=role, **kwargs)
        c = app.test_client()
        rep = helpers.se_connecter(c, utilisateur.email)
        token = rep.get_json()["token"]
        return helpers.AuthTestClient(c, token), utilisateur

    return _connecte


# --------------------------------------------------------------------------
# Collecte des résultats pour le rapport (actif si RAPPORT_JSON est défini)
# --------------------------------------------------------------------------
_RESULTATS = []


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" or (rep.when == "setup" and rep.outcome != "passed"):
        doc = (item.function.__doc__ or "").strip().split("\n")[0]
        _RESULTATS.append(
            {"nodeid": item.nodeid, "fichier": item.path.name, "doc": doc, "resultat": rep.outcome}
        )


def pytest_sessionfinish(session, exitstatus):
    chemin = os.environ.get("RAPPORT_JSON")
    if chemin:
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump(_RESULTATS, f, ensure_ascii=False, indent=1)

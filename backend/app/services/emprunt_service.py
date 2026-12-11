"""Règles de gestion des emprunts (couche « services »).

Toutes les règles du cahier des charges (section 2.1) sont ici, et non dans les
routes, afin de pouvoir les tester sans passer par l'interface web.
"""
from datetime import date, timedelta

from flask import current_app
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Emprunt, Livre, Role, Utilisateur


class RegleEmpruntError(Exception):
    """Une règle de gestion est violée ; le message est affiché à l'utilisateur."""


def _emprunts_en_cours(utilisateur_id: int):
    return Emprunt.query.filter(
        Emprunt.utilisateur_id == utilisateur_id,
        Emprunt.date_retour_effective.is_(None),
    )


def creer_emprunt(utilisateur_id: int, livre_id: int, aujourdhui: date | None = None) -> Emprunt:
    aujourdhui = aujourdhui or date.today()
    utilisateur = db.session.get(Utilisateur, utilisateur_id)
    livre = db.session.get(Livre, livre_id)

    if utilisateur is None or livre is None:
        raise RegleEmpruntError("Adhérent ou livre introuvable.")
    if utilisateur.role != Role.ADHERENT:
        raise RegleEmpruntError("Seuls les adhérents peuvent emprunter des livres.")
    if not utilisateur.actif:
        raise RegleEmpruntError("Le compte de cet adhérent est désactivé.")
    if not livre.est_disponible():
        raise RegleEmpruntError("Aucun exemplaire de ce livre n'est disponible.")

    en_cours = _emprunts_en_cours(utilisateur.id).all()
    if len(en_cours) >= current_app.config["MAX_LOANS"]:
        raise RegleEmpruntError(
            f"Limite atteinte : {current_app.config['MAX_LOANS']} emprunts en cours maximum."
        )
    if any(e.est_en_retard(aujourdhui) for e in en_cours):
        raise RegleEmpruntError("Cet adhérent a un emprunt en retard : nouvel emprunt refusé.")

    emprunt = Emprunt(
        utilisateur=utilisateur,
        livre=livre,
        date_emprunt=aujourdhui,
        date_retour_prevue=aujourdhui + timedelta(days=current_app.config["LOAN_DAYS"]),
    )
    livre.exemplaires_disponibles -= 1  # même transaction que l'INSERT de l'emprunt
    db.session.add(emprunt)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise RegleEmpruntError("Emprunt impossible : le stock a changé, veuillez réessayer.")
    return emprunt


def enregistrer_retour(emprunt_id: int, aujourdhui: date | None = None) -> Emprunt:
    aujourdhui = aujourdhui or date.today()
    emprunt = db.session.get(Emprunt, emprunt_id)
    if emprunt is None:
        raise RegleEmpruntError("Emprunt introuvable.")
    if not emprunt.est_en_cours():
        raise RegleEmpruntError("Ce livre a déjà été retourné.")

    emprunt.date_retour_effective = aujourdhui
    emprunt.livre.exemplaires_disponibles += 1
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise RegleEmpruntError("Retour impossible : incohérence de stock détectée.")
    return emprunt


def prolonger(emprunt_id: int, utilisateur_id: int, aujourdhui: date | None = None) -> Emprunt:
    aujourdhui = aujourdhui or date.today()
    emprunt = db.session.get(Emprunt, emprunt_id)
    # Même message si l'emprunt appartient à quelqu'un d'autre : on ne révèle rien.
    if emprunt is None or emprunt.utilisateur_id != utilisateur_id:
        raise RegleEmpruntError("Emprunt introuvable.")
    if not emprunt.est_en_cours():
        raise RegleEmpruntError("Cet emprunt est déjà terminé.")
    if emprunt.prolonge:
        raise RegleEmpruntError("Cet emprunt a déjà été prolongé une fois.")
    if emprunt.est_en_retard(aujourdhui):
        raise RegleEmpruntError("Un emprunt en retard ne peut pas être prolongé : rendez le livre.")

    emprunt.date_retour_prevue += timedelta(days=current_app.config["EXTENSION_DAYS"])
    emprunt.prolonge = True
    db.session.commit()
    return emprunt


def lister_retards(aujourdhui: date | None = None) -> list[Emprunt]:
    aujourdhui = aujourdhui or date.today()
    return (
        Emprunt.query.filter(
            Emprunt.date_retour_effective.is_(None),
            Emprunt.date_retour_prevue < aujourdhui,
        )
        .order_by(Emprunt.date_retour_prevue)
        .all()
    )

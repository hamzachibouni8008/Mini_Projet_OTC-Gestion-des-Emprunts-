"""Tests unitaires des modèles et des contraintes de la base."""
from datetime import date, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Emprunt, Livre, Role, Utilisateur


def test_mot_de_passe_stocke_hache(creer_utilisateur):
    """Le mot de passe n'est pas stocké en clair. Attendu : hash différent du clair, vérification correcte."""
    u = creer_utilisateur()
    assert u.mot_de_passe_hash != "motdepasse1"
    assert u.verifier_mot_de_passe("motdepasse1")
    assert not u.verifier_mot_de_passe("autre-mot-de-passe")


def test_hachages_differents_pour_meme_mot_de_passe(creer_utilisateur):
    """Le hachage est salé. Attendu : deux utilisateurs au même mot de passe ont des hachages distincts."""
    assert creer_utilisateur().mot_de_passe_hash != creer_utilisateur().mot_de_passe_hash


def test_email_unique(creer_utilisateur):
    """Contrainte d'unicité de l'e-mail. Attendu : IntegrityError à la seconde insertion."""
    creer_utilisateur(email="a@example.com")
    db.session.add(Utilisateur(nom="X", prenom="Y", email="a@example.com", mot_de_passe_hash="h"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_role_invalide_refuse(app):
    """Contrainte CHECK sur le rôle. Attendu : IntegrityError pour un rôle inconnu."""
    db.session.add(Utilisateur(nom="X", prenom="Y", email="r@example.com", mot_de_passe_hash="h", role="ROOT"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_compte_desactive_non_actif_pour_flask_login(creer_utilisateur):
    """Un compte désactivé n'est pas « actif » pour Flask-Login. Attendu : is_active False."""
    assert creer_utilisateur(actif=True).is_active is True
    assert creer_utilisateur(actif=False).is_active is False


def test_est_bibliothecaire(creer_utilisateur):
    """Détection du rôle. Attendu : True seulement pour BIBLIOTHECAIRE."""
    assert creer_utilisateur(role=Role.BIBLIOTHECAIRE).est_bibliothecaire()
    assert not creer_utilisateur(role=Role.ADHERENT).est_bibliothecaire()


def test_livre_disponible(creer_livre):
    """Disponibilité d'un livre. Attendu : disponible si au moins un exemplaire libre."""
    assert creer_livre(total=2, dispo=1).est_disponible()
    assert not creer_livre(total=2, dispo=0).est_disponible()


@pytest.mark.parametrize("total,dispo", [(2, 3), (2, -1), (-1, -1)])
def test_contraintes_stock(app, total, dispo):
    """Contraintes CHECK du stock. Attendu : IntegrityError si dispo > total ou valeurs négatives."""
    db.session.add(Livre(titre="X", auteur="Y", exemplaires_total=total, exemplaires_disponibles=dispo))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_isbn_unique(creer_livre):
    """Unicité de l'ISBN. Attendu : IntegrityError pour un doublon."""
    creer_livre(isbn="ISBN-1")
    db.session.add(Livre(titre="Z", auteur="Y", isbn="ISBN-1", exemplaires_total=1, exemplaires_disponibles=1))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_cles_etrangeres_actives(app):
    """Les clés étrangères SQLite sont appliquées. Attendu : IntegrityError pour un emprunt orphelin."""
    db.session.add(Emprunt(utilisateur_id=999, livre_id=999, date_retour_prevue=date.today()))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


@pytest.mark.parametrize(
    "decalage,retourne,attendu",
    [(-1, False, True), (0, False, False), (3, False, False), (-5, True, False)],
    ids=["echeance_hier", "echeance_aujourdhui", "echeance_future", "en_retard_mais_rendu"],
)
def test_emprunt_est_en_retard(decalage, retourne, attendu):
    """Calcul du retard. Attendu : en retard seulement si en cours et échéance strictement dépassée."""
    aujourdhui = date.today()
    e = Emprunt(
        date_retour_prevue=aujourdhui + timedelta(days=decalage),
        date_retour_effective=aujourdhui if retourne else None,
    )
    assert e.est_en_retard(aujourdhui) is attendu


def test_emprunt_est_en_cours():
    """État d'un emprunt. Attendu : en cours tant que la date de retour effective est vide."""
    assert Emprunt(date_retour_effective=None).est_en_cours()
    assert not Emprunt(date_retour_effective=date.today()).est_en_cours()

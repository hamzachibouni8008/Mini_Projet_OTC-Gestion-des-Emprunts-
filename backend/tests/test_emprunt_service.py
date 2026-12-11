"""Tests unitaires des règles de gestion (couche services), sans passer par HTTP."""
from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models import Emprunt, Role
from app.services import emprunt_service as svc
from app.services.emprunt_service import RegleEmpruntError


# ------------------------------------------------------------- creer_emprunt
def test_creer_emprunt_nominal(creer_utilisateur, creer_livre):
    """Emprunt valide. Attendu : emprunt créé, retour prévu à J+14, stock décrémenté de 1."""
    u, l = creer_utilisateur(), creer_livre(total=2)
    aujourdhui = date(2026, 12, 1)
    e = svc.creer_emprunt(u.id, l.id, aujourdhui)
    assert e.id is not None and e.date_emprunt == aujourdhui
    assert e.date_retour_prevue == aujourdhui + timedelta(days=14)
    assert e.date_retour_effective is None and e.prolonge is False
    assert l.exemplaires_disponibles == 1


def test_creer_emprunt_dernier_exemplaire(creer_utilisateur, creer_livre):
    """Dernier exemplaire emprunté. Attendu : stock à 0, puis refus pour un autre adhérent."""
    l = creer_livre(total=1)
    svc.creer_emprunt(creer_utilisateur().id, l.id)
    assert l.exemplaires_disponibles == 0
    with pytest.raises(RegleEmpruntError, match="disponible"):
        svc.creer_emprunt(creer_utilisateur().id, l.id)


def test_creer_emprunt_stock_jamais_negatif(creer_utilisateur, creer_livre):
    """Aucun exemplaire libre. Attendu : refus et stock inchangé à 0."""
    l = creer_livre(total=1, dispo=0)
    with pytest.raises(RegleEmpruntError):
        svc.creer_emprunt(creer_utilisateur().id, l.id)
    assert l.exemplaires_disponibles == 0
    assert Emprunt.query.count() == 0


def test_limite_de_trois_emprunts(creer_utilisateur, creer_livre):
    """Limite de 3 emprunts en cours. Attendu : les 3 premiers acceptés, le 4e refusé sans modifier le stock."""
    u = creer_utilisateur()
    livres = [creer_livre() for _ in range(4)]
    for l in livres[:3]:
        svc.creer_emprunt(u.id, l.id)
    with pytest.raises(RegleEmpruntError, match="Limite atteinte"):
        svc.creer_emprunt(u.id, livres[3].id)
    assert livres[3].exemplaires_disponibles == 2


def test_limite_configurable(app, creer_utilisateur, creer_livre):
    """La limite vient de la configuration. Attendu : avec MAX_LOANS=1, le 2e emprunt est refusé."""
    app.config["MAX_LOANS"] = 1
    u = creer_utilisateur()
    svc.creer_emprunt(u.id, creer_livre().id)
    with pytest.raises(RegleEmpruntError, match="Limite"):
        svc.creer_emprunt(u.id, creer_livre().id)


def test_duree_configurable(app, creer_utilisateur, creer_livre):
    """La durée vient de la configuration. Attendu : avec LOAN_DAYS=7, retour prévu à J+7."""
    app.config["LOAN_DAYS"] = 7
    jour = date(2026, 12, 1)
    e = svc.creer_emprunt(creer_utilisateur().id, creer_livre().id, jour)
    assert e.date_retour_prevue == jour + timedelta(days=7)


def test_emprunt_refuse_si_retard(creer_utilisateur, creer_livre, emprunt_passe):
    """Adhérent avec un emprunt en retard. Attendu : nouvel emprunt refusé, stock inchangé."""
    u, l1, l2 = creer_utilisateur(), creer_livre(), creer_livre()
    emprunt_passe(u, l1, jours_depuis=20)  # échéance dépassée de 6 jours
    with pytest.raises(RegleEmpruntError, match="retard"):
        svc.creer_emprunt(u.id, l2.id)
    assert l2.exemplaires_disponibles == 2


def test_emprunt_accepte_echeance_aujourdhui(creer_utilisateur, creer_livre, emprunt_passe):
    """Échéance exactement aujourd'hui (limite). Attendu : pas en retard, nouvel emprunt accepté."""
    u = creer_utilisateur()
    emprunt_passe(u, creer_livre(), jours_depuis=14)
    assert svc.creer_emprunt(u.id, creer_livre().id) is not None


def test_emprunt_refuse_compte_desactive(creer_utilisateur, creer_livre):
    """Compte désactivé. Attendu : emprunt refusé."""
    with pytest.raises(RegleEmpruntError, match="désactivé"):
        svc.creer_emprunt(creer_utilisateur(actif=False).id, creer_livre().id)


def test_emprunt_refuse_pour_bibliothecaire(creer_utilisateur, creer_livre):
    """Seuls les adhérents empruntent. Attendu : refus pour un bibliothécaire."""
    with pytest.raises(RegleEmpruntError, match="adhérents"):
        svc.creer_emprunt(creer_utilisateur(role=Role.BIBLIOTHECAIRE).id, creer_livre().id)


def test_emprunt_ids_inconnus(creer_utilisateur, creer_livre):
    """Adhérent ou livre inexistant. Attendu : RegleEmpruntError « introuvable »."""
    with pytest.raises(RegleEmpruntError, match="introuvable"):
        svc.creer_emprunt(9999, creer_livre().id)
    with pytest.raises(RegleEmpruntError, match="introuvable"):
        svc.creer_emprunt(creer_utilisateur().id, 9999)


def test_emprunt_possible_apres_retour(creer_utilisateur, creer_livre):
    """Un retour libère une place. Attendu : après 3 emprunts et 1 retour, un nouvel emprunt est accepté."""
    u = creer_utilisateur()
    emprunts = [svc.creer_emprunt(u.id, creer_livre().id) for _ in range(3)]
    svc.enregistrer_retour(emprunts[0].id)
    assert svc.creer_emprunt(u.id, creer_livre().id) is not None


# --------------------------------------------------------- enregistrer_retour
def test_retour_nominal(creer_utilisateur, creer_livre):
    """Retour d'un livre. Attendu : date de retour renseignée, stock incrémenté."""
    l = creer_livre(total=1)
    e = svc.creer_emprunt(creer_utilisateur().id, l.id)
    jour = date.today() + timedelta(days=3)
    svc.enregistrer_retour(e.id, jour)
    assert e.date_retour_effective == jour and not e.est_en_cours()
    assert l.exemplaires_disponibles == 1


def test_retour_double_refuse(creer_utilisateur, creer_livre):
    """Second retour du même emprunt. Attendu : refus, stock non incrémenté deux fois."""
    l = creer_livre(total=2)
    e = svc.creer_emprunt(creer_utilisateur().id, l.id)
    svc.enregistrer_retour(e.id)
    with pytest.raises(RegleEmpruntError, match="déjà"):
        svc.enregistrer_retour(e.id)
    assert l.exemplaires_disponibles == 2


def test_retour_emprunt_inconnu(app):
    """Retour d'un emprunt inexistant. Attendu : RegleEmpruntError « introuvable »."""
    with pytest.raises(RegleEmpruntError, match="introuvable"):
        svc.enregistrer_retour(12345)


def test_retour_possible_meme_en_retard(creer_utilisateur, creer_livre, emprunt_passe):
    """Retour d'un livre en retard. Attendu : accepté (le retard n'empêche pas de rendre)."""
    l = creer_livre(total=1)
    e = emprunt_passe(creer_utilisateur(), l, jours_depuis=30)
    svc.enregistrer_retour(e.id)
    assert l.exemplaires_disponibles == 1


# ------------------------------------------------------------------ prolonger
def test_prolongation_nominal(creer_utilisateur, creer_livre):
    """Prolongation valide. Attendu : échéance +7 jours, indicateur « prolongé » à vrai."""
    u = creer_utilisateur()
    jour = date(2026, 12, 1)
    e = svc.creer_emprunt(u.id, creer_livre().id, jour)
    avant = e.date_retour_prevue
    svc.prolonger(e.id, u.id, jour)
    assert e.date_retour_prevue == avant + timedelta(days=7) and e.prolonge is True


def test_prolongation_unique(creer_utilisateur, creer_livre):
    """Une seule prolongation autorisée. Attendu : la seconde est refusée, échéance inchangée."""
    u = creer_utilisateur()
    e = svc.creer_emprunt(u.id, creer_livre().id)
    svc.prolonger(e.id, u.id)
    echeance = e.date_retour_prevue
    with pytest.raises(RegleEmpruntError, match="déjà été prolongé"):
        svc.prolonger(e.id, u.id)
    assert e.date_retour_prevue == echeance


def test_prolongation_refusee_si_en_retard(creer_utilisateur, creer_livre, emprunt_passe):
    """Emprunt en retard. Attendu : prolongation refusée."""
    u = creer_utilisateur()
    e = emprunt_passe(u, creer_livre(), jours_depuis=20)
    with pytest.raises(RegleEmpruntError, match="retard"):
        svc.prolonger(e.id, u.id)


def test_prolongation_acceptee_echeance_aujourdhui(creer_utilisateur, creer_livre, emprunt_passe):
    """Échéance aujourd'hui (limite). Attendu : prolongation acceptée car pas encore en retard."""
    u = creer_utilisateur()
    e = emprunt_passe(u, creer_livre(), jours_depuis=14)
    svc.prolonger(e.id, u.id)
    assert e.prolonge


def test_prolongation_emprunt_d_un_autre_refusee(creer_utilisateur, creer_livre):
    """Emprunt d'un autre adhérent. Attendu : refus « introuvable » et emprunt inchangé."""
    proprietaire, intrus = creer_utilisateur(), creer_utilisateur()
    e = svc.creer_emprunt(proprietaire.id, creer_livre().id)
    with pytest.raises(RegleEmpruntError, match="introuvable"):
        svc.prolonger(e.id, intrus.id)
    assert e.prolonge is False


def test_prolongation_emprunt_termine_refusee(creer_utilisateur, creer_livre):
    """Emprunt déjà rendu. Attendu : prolongation refusée."""
    u = creer_utilisateur()
    e = svc.creer_emprunt(u.id, creer_livre().id)
    svc.enregistrer_retour(e.id)
    with pytest.raises(RegleEmpruntError, match="terminé"):
        svc.prolonger(e.id, u.id)


def test_prolongation_inconnue(creer_utilisateur):
    """Emprunt inexistant. Attendu : RegleEmpruntError."""
    with pytest.raises(RegleEmpruntError):
        svc.prolonger(4242, creer_utilisateur().id)


# -------------------------------------------------------------- lister_retards
def test_lister_retards(creer_utilisateur, creer_livre, emprunt_passe):
    """Liste des retards. Attendu : seulement les emprunts en cours à échéance dépassée, du plus ancien au plus récent."""
    u = creer_utilisateur()
    ancien = emprunt_passe(u, creer_livre(), jours_depuis=40)
    recent = emprunt_passe(u, creer_livre(), jours_depuis=20)
    emprunt_passe(u, creer_livre(), jours_depuis=5)                         # dans les temps
    emprunt_passe(u, creer_livre(), jours_depuis=30, retour_il_y_a=10)      # rendu
    assert [e.id for e in svc.lister_retards()] == [ancien.id, recent.id]


def test_lister_retards_vide(creer_utilisateur, creer_livre):
    """Aucun retard. Attendu : liste vide."""
    svc.creer_emprunt(creer_utilisateur().id, creer_livre().id)
    assert svc.lister_retards() == []


def test_transaction_atomique_sur_erreur_stock(creer_utilisateur, creer_livre, monkeypatch):
    """Échec de COMMIT (IntegrityError). Attendu : RegleEmpruntError et aucun emprunt persisté."""
    from sqlalchemy.exc import IntegrityError

    u, l = creer_utilisateur(), creer_livre(total=1)
    reel = db.session.commit

    def commit_en_echec():
        raise IntegrityError("simulé", None, Exception("simulé"))

    monkeypatch.setattr(db.session, "commit", commit_en_echec)
    with pytest.raises(RegleEmpruntError, match="stock a changé"):
        svc.creer_emprunt(u.id, l.id)
    monkeypatch.setattr(db.session, "commit", reel)
    db.session.expire_all()
    assert Emprunt.query.count() == 0 and l.exemplaires_disponibles == 1

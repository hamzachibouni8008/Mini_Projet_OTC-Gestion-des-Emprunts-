"""Tests d'intégration : espace adhérent (API JSON)."""
from app.extensions import db
from tests.helpers import MDP, se_connecter


def test_mes_emprunts_en_cours_et_historique(connecte, creer_livre, emprunt_passe):
    """F7/F8 - Tableau de bord. Attendu : emprunt en cours et historique retournés séparément."""
    client, u = connecte()
    emprunt_passe(u, creer_livre(titre="En cours X"), jours_depuis=3)
    emprunt_passe(u, creer_livre(titre="Ancien Y"), jours_depuis=30, retour_il_y_a=20)
    r = client.get("/api/mes-emprunts")
    assert r.status_code == 200
    data = r.get_json()
    assert [e["livre_titre"] for e in data["en_cours"]] == ["En cours X"]
    assert [e["livre_titre"] for e in data["historique"]] == ["Ancien Y"]
    assert data["max_loans"] == 3


def test_mes_emprunts_n_affiche_pas_ceux_des_autres(
    connecte, creer_utilisateur, creer_livre, emprunt_passe
):
    """F7 / Sécurité - Isolation des données. Attendu : un adhérent ne voit pas les emprunts d'un autre."""
    client, _ = connecte()
    autre = creer_utilisateur()
    emprunt_passe(autre, creer_livre(titre="Livre secret"), jours_depuis=2)
    data = client.get("/api/mes-emprunts").get_json()
    assert data["en_cours"] == [] and data["historique"] == []


def test_alerte_retard(connecte, creer_livre, emprunt_passe):
    """F10 - Alerte de retard. Attendu : nb_retards >= 1 et en_retard=True."""
    client, u = connecte()
    emprunt_passe(u, creer_livre(), jours_depuis=25)
    data = client.get("/api/mes-emprunts").get_json()
    assert data["nb_retards"] == 1
    assert data["en_cours"][0]["en_retard"] is True


def test_pas_d_alerte_sans_retard(connecte, creer_livre, emprunt_passe):
    """F10 - Pas de retard. Attendu : nb_retards == 0 et en_retard=False."""
    client, u = connecte()
    emprunt_passe(u, creer_livre(), jours_depuis=2)
    data = client.get("/api/mes-emprunts").get_json()
    assert data["nb_retards"] == 0
    assert data["en_cours"][0]["en_retard"] is False


def test_prolongation_via_interface(connecte, creer_livre, emprunt_passe):
    """F9 - Prolongation. Attendu : message de succès, échéance +7 jours, prolonge=True."""
    client, u = connecte()
    e = emprunt_passe(u, creer_livre(), jours_depuis=2)
    avant = e.date_retour_prevue
    r = client.post(f"/api/emprunts/{e.id}/prolonger")
    db.session.refresh(e)
    assert r.status_code == 200
    assert "prolongé" in r.get_json()["message"].lower()
    assert (e.date_retour_prevue - avant).days == 7
    assert e.prolonge is True


def test_seconde_prolongation_refusee(connecte, creer_livre, emprunt_passe):
    """F9 - Double prolongation. Attendu : 400 avec message d'erreur, échéance inchangée."""
    client, u = connecte()
    e = emprunt_passe(u, creer_livre(), jours_depuis=2, prolonge=True)
    avant = e.date_retour_prevue
    r = client.post(f"/api/emprunts/{e.id}/prolonger")
    db.session.refresh(e)
    assert r.status_code == 400
    assert "déjà été prolongé" in r.get_json()["error"]
    assert e.date_retour_prevue == avant


def test_prolongation_emprunt_d_autrui_refusee(
    connecte, creer_utilisateur, creer_livre, emprunt_passe
):
    """F9 / Sécurité - IDOR. Attendu : prolonger l'emprunt d'un autre adhérent échoue sans le modifier."""
    client, _ = connecte()
    e = emprunt_passe(creer_utilisateur(), creer_livre(), jours_depuis=2)
    avant = e.date_retour_prevue
    r = client.post(f"/api/emprunts/{e.id}/prolonger")
    db.session.refresh(e)
    assert r.status_code == 400
    assert "introuvable" in r.get_json()["error"]
    assert e.date_retour_prevue == avant and not e.prolonge


def test_changement_mot_de_passe(app, connecte):
    """F6 - Changement de mot de passe. Attendu : nouveau mot de passe accepté, ancien refusé."""
    client, u = connecte()
    r = client.post(
        "/api/auth/mot-de-passe",
        json={"ancien": MDP, "nouveau": "nouveaumdp99", "confirmation": "nouveaumdp99"},
    )
    assert r.status_code == 200 and "Mot de passe modifié" in r.get_json()["message"]
    autre = app.test_client()
    assert se_connecter(autre, u.email, MDP).status_code == 401
    assert se_connecter(autre, u.email, "nouveaumdp99").status_code == 200


def test_changement_mot_de_passe_ancien_faux(connecte):
    """F6 - Ancien mot de passe erroné. Attendu : 400, mot de passe inchangé."""
    client, u = connecte()
    r = client.post(
        "/api/auth/mot-de-passe",
        json={"ancien": "faux", "nouveau": "nouveaumdp99", "confirmation": "nouveaumdp99"},
    )
    assert r.status_code == 400
    assert "actuel incorrect" in r.get_json()["errors"]["ancien"]
    assert u.verifier_mot_de_passe(MDP)


def test_changement_mot_de_passe_confirmation_differente(connecte):
    """F6 - Confirmation différente. Attendu : 400, mot de passe inchangé."""
    client, u = connecte()
    r = client.post(
        "/api/auth/mot-de-passe",
        json={"ancien": MDP, "nouveau": "nouveaumdp99", "confirmation": "different99"},
    )
    assert r.status_code == 400
    assert "diffèrent" in r.get_json()["errors"]["confirmation"]
    db.session.refresh(u)
    assert u.verifier_mot_de_passe(MDP)

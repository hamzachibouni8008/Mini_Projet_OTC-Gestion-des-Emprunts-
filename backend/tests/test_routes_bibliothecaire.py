"""Tests d'intégration : espace bibliothécaire (emprunts, livres, catégories, adhérents, statistiques)."""
from app.extensions import db
from app.models import Categorie, Emprunt, Livre, Role


# ----------------------------------------------------------------- emprunts
def test_enregistrer_un_emprunt(connecte, creer_utilisateur, creer_livre):
    """F14 - Enregistrement d'un emprunt. Attendu : 201, emprunt créé, stock décrémenté."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    adherent, livre = creer_utilisateur(), creer_livre(total=2)
    r = client.post("/api/emprunts", json={"utilisateur_id": adherent.id, "livre_id": livre.id})
    db.session.refresh(livre)
    assert r.status_code == 201 and "Emprunt enregistré" in r.get_json()["message"]
    assert Emprunt.query.filter_by(utilisateur_id=adherent.id, livre_id=livre.id).count() == 1
    assert livre.exemplaires_disponibles == 1


def test_formulaire_emprunt_liste_seulement_choix_valides(
    connecte, creer_utilisateur, creer_livre
):
    """F14 - Choix proposés. Attendu : adhérents actifs et livres disponibles uniquement."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    creer_utilisateur(nom="Actif", actif=True)
    creer_utilisateur(nom="Inactif", actif=False)
    creer_utilisateur(nom="Biblio", role=Role.BIBLIOTHECAIRE)
    creer_livre(titre="Dispo")
    creer_livre(titre="Epuise", total=1, dispo=0)
    data = client.get("/api/emprunts/nouveau-options").get_json()
    noms_adh = [u["nom"] for u in data["adherents"]]
    titres_livres = [l["titre"] for l in data["livres"]]
    assert "Actif" in noms_adh and "Inactif" not in noms_adh and "Biblio" not in noms_adh
    assert titres_livres == ["Dispo"]


def test_emprunt_refuse_adherent_en_retard(
    connecte, creer_utilisateur, creer_livre, emprunt_passe
):
    """F14 - Règle du retard. Attendu : 400, aucun emprunt créé, stock inchangé."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    adherent, cible = creer_utilisateur(), creer_livre()
    emprunt_passe(adherent, creer_livre(), jours_depuis=30)
    r = client.post("/api/emprunts", json={"utilisateur_id": adherent.id, "livre_id": cible.id})
    db.session.refresh(cible)
    assert r.status_code == 400 and "retard" in r.get_json()["error"]
    assert Emprunt.query.count() == 1 and cible.exemplaires_disponibles == 2


def test_emprunt_refuse_quatrieme(connecte, creer_utilisateur, creer_livre, emprunt_passe):
    """F14 - Limite de 3. Attendu : le 4e emprunt est refusé avec « Limite atteinte »."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    adherent = creer_utilisateur()
    for _ in range(3):
        emprunt_passe(adherent, creer_livre(), jours_depuis=1)
    cible = creer_livre()
    r = client.post("/api/emprunts", json={"utilisateur_id": adherent.id, "livre_id": cible.id})
    assert r.status_code == 400 and "Limite atteinte" in r.get_json()["error"]
    assert Emprunt.query.count() == 3


def test_emprunt_donnees_forgees(connecte, creer_livre):
    """F14 - Identifiants forgés. Attendu : rejeté (400), aucun emprunt créé."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    creer_livre()
    r = client.post("/api/emprunts", json={"utilisateur_id": 9999, "livre_id": 9999})
    assert r.status_code == 400 and Emprunt.query.count() == 0
    r = client.post("/api/emprunts", json={"utilisateur_id": "abc", "livre_id": ""})
    assert r.status_code == 400 and Emprunt.query.count() == 0


def test_liste_emprunts_en_cours(connecte, creer_utilisateur, creer_livre, emprunt_passe):
    """F15 - Liste des emprunts en cours. Attendu : seuls les emprunts non rendus sont listés."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    u = creer_utilisateur()
    emprunt_passe(u, creer_livre(titre="Encours A"), jours_depuis=2)
    emprunt_passe(u, creer_livre(titre="Rendu B"), jours_depuis=20, retour_il_y_a=10)
    emprunts = client.get("/api/emprunts").get_json()["emprunts"]
    assert [e["livre_titre"] for e in emprunts] == ["Encours A"]


def test_enregistrer_un_retour(connecte, creer_utilisateur, creer_livre, emprunt_passe):
    """F15 - Retour. Attendu : confirmation, date de retour renseignée, stock incrémenté."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    livre = creer_livre(total=1)
    e = emprunt_passe(creer_utilisateur(), livre, jours_depuis=3)
    r = client.post(f"/api/emprunts/{e.id}/retour")
    db.session.refresh(e)
    db.session.refresh(livre)
    assert r.status_code == 200 and "Retour enregistré" in r.get_json()["message"]
    assert e.date_retour_effective is not None and livre.exemplaires_disponibles == 1


def test_double_retour_refuse(connecte, creer_utilisateur, creer_livre, emprunt_passe):
    """F15 - Double retour. Attendu : 400, stock non incrémenté deux fois."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    livre = creer_livre(total=2)
    e = emprunt_passe(creer_utilisateur(), livre, jours_depuis=3)
    client.post(f"/api/emprunts/{e.id}/retour")
    r = client.post(f"/api/emprunts/{e.id}/retour")
    db.session.refresh(livre)
    assert r.status_code == 400 and "déjà été retourné" in r.get_json()["error"]
    assert livre.exemplaires_disponibles == 2


def test_page_retards(connecte, creer_utilisateur, creer_livre, emprunt_passe):
    """F16 - Retards. Attendu : seuls les emprunts en retard sont listés."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    u = creer_utilisateur(nom="Retardataire")
    emprunt_passe(u, creer_livre(titre="Livre en retard"), jours_depuis=30)
    emprunt_passe(creer_utilisateur(nom="Ponctuel"), creer_livre(titre="Livre ok"), jours_depuis=2)
    emprunts = client.get("/api/emprunts/retards").get_json()["emprunts"]
    assert len(emprunts) == 1
    assert emprunts[0]["livre_titre"] == "Livre en retard"
    assert "Retardataire" in emprunts[0]["utilisateur_nom"]


# ------------------------------------------------------------------- livres
FORM_LIVRE = {
    "titre": "Nouveau livre",
    "auteur": "Auteur",
    "isbn": "ISBN-N",
    "annee_publication": 2020,
    "exemplaires_total": 3,
    "categorie_id": 0,
    "resume": "Un résumé.",
}


def test_ajouter_un_livre(connecte):
    """F11 - Ajout. Attendu : livre créé avec stock disponible = total."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    r = client.post("/api/admin/livres", json=FORM_LIVRE)
    l = Livre.query.filter_by(isbn="ISBN-N").one()
    assert r.status_code == 201 and "ajouté" in r.get_json()["message"]
    assert l.exemplaires_total == 3 and l.exemplaires_disponibles == 3 and l.categorie_id is None


def test_ajouter_un_livre_zero_exemplaire(connecte):
    """F11 - Cas limite 0 exemplaire. Attendu : accepté (livre catalogué mais non empruntable)."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    r = client.post("/api/admin/livres", json={**FORM_LIVRE, "exemplaires_total": 0})
    assert r.status_code == 201
    assert Livre.query.one().exemplaires_disponibles == 0


def test_ajouter_un_livre_champs_invalides(connecte):
    """F11 - Validation. Attendu : erreurs par champ (titre vide, stock négatif, année texte), rien créé."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    r = client.post(
        "/api/admin/livres",
        json={**FORM_LIVRE, "titre": "", "exemplaires_total": -3, "annee_publication": "abc"},
    )
    assert r.status_code == 400
    errs = r.get_json()["errors"]
    assert "obligatoire" in errs["titre"]
    assert "Entre 0 et 1000" in errs["exemplaires_total"]
    assert "invalide" in errs["annee_publication"].lower()
    assert Livre.query.count() == 0


def test_isbn_en_double_refuse(connecte, creer_livre):
    """F11 - ISBN dupliqué. Attendu : 400, pas de second livre."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    creer_livre(isbn="ISBN-N")
    r = client.post("/api/admin/livres", json=FORM_LIVRE)
    assert r.status_code == 400 and "existe déjà" in r.get_json()["errors"]["isbn"]
    assert Livre.query.count() == 1


def test_modifier_un_livre_met_a_jour_le_stock(
    connecte, creer_utilisateur, creer_livre, emprunt_passe
):
    """F11 - Modification du nombre d'exemplaires. Attendu : disponibles = nouveau total - emprunts en cours."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    l = creer_livre(titre="Avant", total=2)
    emprunt_passe(creer_utilisateur(), l, jours_depuis=1)  # 1 en cours, 1 disponible
    r = client.put(
        f"/api/admin/livres/{l.id}",
        json={**FORM_LIVRE, "isbn": "", "titre": "Après", "exemplaires_total": 5},
    )
    db.session.refresh(l)
    assert r.status_code == 200 and "modifié" in r.get_json()["message"]
    assert l.titre == "Après" and l.exemplaires_total == 5 and l.exemplaires_disponibles == 4


def test_reduire_total_sous_les_emprunts_en_cours_refuse(
    connecte, creer_utilisateur, creer_livre, emprunt_passe
):
    """F11 - Total inférieur aux emprunts en cours. Attendu : refus avec message, stock inchangé."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    l = creer_livre(total=2)
    emprunt_passe(creer_utilisateur(), l, jours_depuis=1)
    emprunt_passe(creer_utilisateur(), l, jours_depuis=1)
    r = client.put(
        f"/api/admin/livres/{l.id}",
        json={**FORM_LIVRE, "isbn": "", "exemplaires_total": 1},
    )
    db.session.refresh(l)
    assert r.status_code == 400
    assert "actuellement empruntés" in r.get_json()["errors"]["exemplaires_total"]
    assert l.exemplaires_total == 2 and l.exemplaires_disponibles == 0


def test_supprimer_un_livre_sans_emprunt(connecte, creer_livre):
    """F11 - Suppression d'un livre jamais emprunté. Attendu : livre supprimé."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    l = creer_livre()
    r = client.delete(f"/api/admin/livres/{l.id}")
    assert r.status_code == 200 and "supprimé" in r.get_json()["message"]
    assert Livre.query.count() == 0


def test_supprimer_un_livre_avec_historique_refuse(
    connecte, creer_utilisateur, creer_livre, emprunt_passe
):
    """F11 - Livre avec historique d'emprunts. Attendu : suppression refusée, livre conservé."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    l = creer_livre()
    emprunt_passe(creer_utilisateur(), l, jours_depuis=30, retour_il_y_a=20)
    r = client.delete(f"/api/admin/livres/{l.id}")
    assert r.status_code == 400 and "impossible" in r.get_json()["error"].lower()
    assert Livre.query.count() == 1


def test_liste_et_recherche_admin_livres(connecte, creer_livre):
    """F11 - Liste d'administration. Attendu : recherche par titre fonctionnelle."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    creer_livre(titre="Alpha")
    creer_livre(titre="Beta")
    items = client.get("/api/admin/livres?q=alp").get_json()["items"]
    assert [i["titre"] for i in items] == ["Alpha"]


# --------------------------------------------------------------- catégories
def test_ajouter_categorie(connecte):
    """F12 - Ajout d'une catégorie. Attendu : 201, catégorie créée."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    r = client.post("/api/admin/categories", json={"nom": "Art"})
    assert r.status_code == 201 and "Catégorie ajoutée" in r.get_json()["message"]
    assert Categorie.query.count() == 1


def test_categorie_en_double_insensible_a_la_casse(connecte, creer_categorie):
    """F12 - Doublon (casse différente). Attendu : 400 avec message."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    creer_categorie("Art")
    r = client.post("/api/admin/categories", json={"nom": "art"})
    assert r.status_code == 400 and "existe déjà" in r.get_json()["error"]
    assert Categorie.query.count() == 1


def test_supprimer_categorie_vide_et_utilisee(connecte, creer_categorie, creer_livre):
    """F12 - Suppression. Attendu : refusée si des livres l'utilisent, acceptée sinon."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    utilisee, vide = creer_categorie("Utilisée"), creer_categorie("Vide")
    creer_livre(categorie=utilisee)
    r1 = client.delete(f"/api/admin/categories/{utilisee.id}")
    r2 = client.delete(f"/api/admin/categories/{vide.id}")
    assert r1.status_code == 400 and "impossible" in r1.get_json()["error"].lower()
    assert r2.status_code == 200 and "supprimée" in r2.get_json()["message"]
    assert [c.nom for c in Categorie.query.all()] == ["Utilisée"]


# ---------------------------------------------------------------- adhérents
def test_desactiver_puis_reactiver_un_adherent(connecte, creer_utilisateur):
    """F13 - Activation/désactivation. Attendu : l'état bascule à chaque action."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    a = creer_utilisateur()
    r1 = client.post(f"/api/admin/adherents/{a.id}/basculer")
    db.session.refresh(a)
    assert r1.status_code == 200 and "désactivé" in r1.get_json()["message"] and a.actif is False
    r2 = client.post(f"/api/admin/adherents/{a.id}/basculer")
    db.session.refresh(a)
    assert r2.status_code == 200 and "activé" in r2.get_json()["message"] and a.actif is True


def test_impossible_de_desactiver_un_bibliothecaire(connecte, creer_utilisateur):
    """F13 - Compte bibliothécaire. Attendu : désactivation refusée via cette fonction."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    autre = creer_utilisateur(role=Role.BIBLIOTHECAIRE)
    r = client.post(f"/api/admin/adherents/{autre.id}/basculer")
    db.session.refresh(autre)
    assert r.status_code == 400 and "Seuls les comptes adhérents" in r.get_json()["error"]
    assert autre.actif is True


def test_liste_des_adherents(connecte, creer_utilisateur):
    """F13 - Liste. Attendu : les adhérents sont listés, pas les bibliothécaires, sans fuite du hachage."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    a = creer_utilisateur(nom="Adherent1")
    creer_utilisateur(nom="Bibli2", role=Role.BIBLIOTHECAIRE)
    adherents = client.get("/api/admin/adherents").get_json()["adherents"]
    assert [u["nom"] for u in adherents] == ["Adherent1"]
    assert "mot_de_passe_hash" not in adherents[0]


# ------------------------------------------------------------- statistiques
def test_statistiques(connecte, creer_utilisateur, creer_livre, emprunt_passe):
    """F17 - Statistiques. Attendu : livre le plus emprunté en tête, compteurs cohérents."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    a = creer_utilisateur()
    populaire, autre = creer_livre(titre="Populaire", total=5), creer_livre(titre="Discret", total=5)
    for _ in range(3):
        emprunt_passe(a, populaire, jours_depuis=40, retour_il_y_a=30)
    emprunt_passe(a, autre, jours_depuis=1)
    data = client.get("/api/admin/statistiques").get_json()
    assert data["top"][0]["titre"] == "Populaire"
    assert data["top"][1]["titre"] == "Discret"
    assert data["stats"]["nb_livres"] == 2
    assert data["stats"]["nb_en_cours"] == 1


def test_statistiques_sans_donnees(connecte):
    """F17 - Base vide. Attendu : 200 avec top vide et compteurs à 0."""
    client, _ = connecte(Role.BIBLIOTHECAIRE)
    r = client.get("/api/admin/statistiques")
    assert r.status_code == 200
    assert r.get_json()["top"] == []
    assert r.get_json()["stats"]["nb_livres"] == 0

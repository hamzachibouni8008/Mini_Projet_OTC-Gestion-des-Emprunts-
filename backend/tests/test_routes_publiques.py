"""Tests d'intégration : catalogue public, inscription, connexion, CORS (visiteur)."""
import pytest

from app.models import Role, Utilisateur
from tests.helpers import MDP, se_connecter


# ------------------------------------------------------------------ catalogue
def test_catalogue_liste_les_livres(client, creer_livre):
    """F1 - Catalogue public. Attendu : 200 JSON listant les livres et leur disponibilité."""
    creer_livre(titre="Algorithmique", total=3, dispo=2)
    r = client.get("/api/catalogue")
    assert r.status_code == 200
    data = r.get_json()
    assert len(data["items"]) == 1
    assert data["items"][0]["titre"] == "Algorithmique"
    assert data["items"][0]["exemplaires_disponibles"] == 2
    assert data["items"][0]["exemplaires_total"] == 3


def test_catalogue_vide(client):
    """F1 - Catalogue vide. Attendu : liste vide sans erreur."""
    r = client.get("/api/catalogue")
    assert r.status_code == 200
    assert r.get_json()["items"] == []


def test_catalogue_pagination(client, creer_livre):
    """F1 - Pagination par 10. Attendu : 12 livres répartis en 2 pages (10 puis 2)."""
    for _ in range(12):
        creer_livre()
    p1 = client.get("/api/catalogue").get_json()
    p2 = client.get("/api/catalogue?page=2").get_json()
    assert p1["page"] == 1 and p1["pages"] == 2 and len(p1["items"]) == 10
    assert p1["items"][-1]["titre"] == "Livre 10"
    assert len(p2["items"]) == 2 and p2["items"][0]["titre"] == "Livre 11"


def test_catalogue_page_hors_limites(client, creer_livre):
    """F1 - Page inexistante. Attendu : pas d'erreur 500 (réponse 200)."""
    creer_livre()
    assert client.get("/api/catalogue?page=99").status_code == 200
    assert client.get("/api/catalogue?page=abc").status_code == 200


@pytest.mark.parametrize(
    "terme", ["guido", "GUIDO", "pyth"], ids=["auteur", "majuscules", "titre_partiel"]
)
def test_recherche_titre_ou_auteur(client, creer_livre, terme):
    """F2 - Recherche insensible à la casse. Attendu : seul le livre correspondant est retourné."""
    creer_livre(titre="Python avance", auteur="Guido")
    creer_livre(titre="Cuisine facile", auteur="Chef")
    items = client.get(f"/api/catalogue?q={terme}").get_json()["items"]
    titres = [i["titre"] for i in items]
    assert titres == ["Python avance"]


def test_recherche_sans_resultat(client, creer_livre):
    """F2 - Recherche sans résultat. Attendu : liste vide."""
    creer_livre(titre="Python")
    assert client.get("/api/catalogue?q=zzzzzz").get_json()["items"] == []


def test_filtre_par_categorie(client, creer_livre, creer_categorie):
    """F2 - Filtre par catégorie. Attendu : seuls les livres de la catégorie sont retournés."""
    info, hist = creer_categorie("Informatique"), creer_categorie("Histoire")
    creer_livre(titre="Livre info", categorie=info)
    creer_livre(titre="Livre histoire", categorie=hist)
    items = client.get(f"/api/catalogue?categorie={info.id}").get_json()["items"]
    assert [i["titre"] for i in items] == ["Livre info"]


def test_fiche_livre(client, creer_livre):
    """F3 - Fiche d'un livre. Attendu : 200 avec titre, auteur et disponibilité."""
    l = creer_livre(titre="Fiche test", auteur="Auteur Z", total=2, dispo=1)
    r = client.get(f"/api/livres/{l.id}")
    assert r.status_code == 200
    livre = r.get_json()["livre"]
    assert livre["titre"] == "Fiche test"
    assert livre["auteur"] == "Auteur Z"
    assert livre["exemplaires_disponibles"] == 1
    assert livre["exemplaires_total"] == 2
    assert livre["disponible"] is True


def test_fiche_livre_indisponible(client, creer_livre):
    """F3 - Livre sans exemplaire libre. Attendu : disponible=False."""
    l = creer_livre(total=1, dispo=0)
    assert client.get(f"/api/livres/{l.id}").get_json()["livre"]["disponible"] is False


def test_page_inexistante(client):
    """Gestion d'erreur 404. Attendu : code 404 JSON."""
    r = client.get("/api/nimporte-quoi")
    assert r.status_code == 404 and "introuvable" in r.get_json()["error"].lower()
    assert client.get("/api/livres/9999").status_code == 404


def test_cors_autorise_origine_configuree(app, client):
    """CORS - Origine autorisée. Attendu : en-tête Access-Control-Allow-Origin présent."""
    r = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert r.status_code == 200
    assert r.headers.get("Access-Control-Allow-Origin") in ("*", "http://localhost:5173")

    app.config["CORS_ORIGINS"] = ["http://localhost:5500"]
    r2 = client.get("/api/health", headers={"Origin": "http://localhost:5500"})
    assert r2.headers.get("Access-Control-Allow-Origin") == "http://localhost:5500"


# ----------------------------------------------------------------- inscription
DONNEES = {
    "nom": "Ben Ali",
    "prenom": "Sara",
    "email": "Sara@Example.com",
    "mot_de_passe": MDP,
    "confirmation": MDP,
}


def test_inscription_reussie(client):
    """F4 - Inscription valide. Attendu : compte ADHERENT créé, e-mail normalisé, mot de passe haché."""
    r = client.post("/api/auth/inscription", json=DONNEES)
    assert r.status_code == 201 and "Compte créé" in r.get_json()["message"]
    u = Utilisateur.query.filter_by(email="sara@example.com").one()
    assert u.role == Role.ADHERENT and u.actif and u.mot_de_passe_hash != MDP


def test_inscription_email_deja_utilise(client, creer_utilisateur):
    """F4 - E-mail déjà pris (casse différente). Attendu : 400, aucun second compte."""
    creer_utilisateur(email="sara@example.com")
    r = client.post("/api/auth/inscription", json=DONNEES)
    assert r.status_code == 400
    assert "déjà utilisée" in r.get_json()["errors"]["email"]
    assert Utilisateur.query.count() == 1


def test_inscription_champs_invalides(client):
    """F4 - Données invalides. Attendu : 400 avec erreurs par champ, aucun compte créé."""
    r = client.post(
        "/api/auth/inscription",
        json={
            "nom": "",
            "prenom": "S",
            "email": "pas-un-email",
            "mot_de_passe": "court",
            "confirmation": "autre",
        },
    )
    assert r.status_code == 400
    errs = r.get_json()["errors"]
    assert "obligatoire" in errs["nom"]
    assert "E-mail invalide" in errs["email"]
    assert "8 à 128" in errs["mot_de_passe"]
    assert "diffèrent" in errs["confirmation"]
    assert Utilisateur.query.count() == 0


def test_inscription_ne_permet_pas_de_choisir_le_role(client):
    """F4 / Sécurité - Champ « role » forgé. Attendu : le compte créé reste ADHERENT."""
    client.post(
        "/api/auth/inscription",
        json={**DONNEES, "role": Role.BIBLIOTHECAIRE, "actif": False},
    )
    assert Utilisateur.query.one().role == Role.ADHERENT


# -------------------------------------------------------------------- connexion
def test_connexion_retourne_token_et_role(client, creer_utilisateur):
    """F5 - Connexion adhérent et bibliothécaire. Attendu : 200 avec token et rôle."""
    adh = creer_utilisateur()
    r1 = se_connecter(client, adh.email)
    assert r1.status_code == 200
    d1 = r1.get_json()
    assert d1["token"] and d1["utilisateur"]["role"] == Role.ADHERENT

    bib = creer_utilisateur(role=Role.BIBLIOTHECAIRE)
    r2 = se_connecter(client, bib.email)
    assert r2.status_code == 200
    assert r2.get_json()["utilisateur"]["role"] == Role.BIBLIOTHECAIRE


def test_connexion_email_insensible_a_la_casse(client, creer_utilisateur):
    """F5 - E-mail saisi en majuscules. Attendu : connexion réussie."""
    creer_utilisateur(email="mixte@example.com")
    assert se_connecter(client, "MIXTE@Example.COM").status_code == 200


def test_connexion_mauvais_mot_de_passe(client, creer_utilisateur):
    """F5 - Mot de passe faux. Attendu : 401 et aucun accès aux routes protégées."""
    u = creer_utilisateur()
    r = se_connecter(client, u.email, "mauvais-mdp")
    assert r.status_code == 401 and "incorrect" in r.get_json()["error"]
    assert client.get("/api/mes-emprunts").status_code == 401


def test_connexion_message_identique_email_inconnu(client, creer_utilisateur):
    """Sécurité - Pas d'énumération de comptes. Attendu : même message pour e-mail inconnu et mot de passe faux."""
    u = creer_utilisateur()
    faux_mdp = se_connecter(client, u.email, "mauvais-mdp").get_json()["error"]
    inconnu = se_connecter(client, "inconnu@example.com", "mauvais-mdp").get_json()["error"]
    assert faux_mdp == inconnu == "E-mail ou mot de passe incorrect."


def test_connexion_compte_desactive(client, creer_utilisateur):
    """F5 / F13 - Compte désactivé. Attendu : 403 avec message dédié."""
    u = creer_utilisateur(actif=False)
    r = se_connecter(client, u.email)
    assert r.status_code == 403 and "désactivé" in r.get_json()["error"]


def test_deconnexion_par_post(connecte, client):
    """F6 - Déconnexion. Attendu : POST 200, GET refusé (405), accès sans token refusé (401)."""
    auth_client, _ = connecte()
    assert auth_client.get("/api/auth/deconnexion").status_code == 405
    r = auth_client.post("/api/auth/deconnexion")
    assert r.status_code == 200 and "déconnecté" in r.get_json()["message"]
    assert client.get("/api/mes-emprunts").status_code == 401


def test_route_protegee_exige_token_et_role(client, connecte):
    """Sécurité - Accès sans jeton -> 401 ; rôle insuffisant -> 403."""
    assert client.get("/api/mes-emprunts").status_code == 401
    auth_client, _ = connecte(Role.ADHERENT)
    assert auth_client.get("/api/admin/statistiques").status_code == 403

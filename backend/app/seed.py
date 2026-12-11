"""Données de démonstration (FICTIVES) : livres, adhérents et quelques emprunts."""
from datetime import date, timedelta

from .extensions import db
from .models import Categorie, Emprunt, Livre, Role, Utilisateur

CATEGORIES = ["Informatique", "Mathématiques", "Littérature", "Sciences", "Histoire"]

# (titre, auteur, catégorie, année, exemplaires, résumé)
LIVRES = [
    ("Introduction à l'algorithmique", "T. Cormen et al.", "Informatique", 2010, 3, "Référence sur les structures de données et les algorithmes."),
    ("Clean Code", "R. C. Martin", "Informatique", 2008, 2, "Bonnes pratiques pour écrire du code lisible et maintenable."),
    ("Fluent Python", "L. Ramalho", "Informatique", 2015, 2, "Aller plus loin avec Python et ses idiomes."),
    ("Design Patterns", "E. Gamma et al.", "Informatique", 1994, 1, "Catalogue de patrons de conception orientés objet."),
    ("Réseaux", "A. Tanenbaum", "Informatique", 2011, 2, "Fondements des réseaux informatiques."),
    ("Bases de données relationnelles", "Auteur exemple", "Informatique", 2018, 3, "Modèle relationnel, SQL et normalisation (ouvrage de démonstration)."),
    ("Algèbre linéaire", "Auteur exemple", "Mathématiques", 2015, 2, "Espaces vectoriels et matrices (ouvrage de démonstration)."),
    ("Probabilités et statistiques", "Auteur exemple", "Mathématiques", 2017, 2, "Introduction aux probabilités (ouvrage de démonstration)."),
    ("Le Petit Prince", "A. de Saint-Exupéry", "Littérature", 1943, 1, "Conte poétique et philosophique."),
    ("L'Étranger", "A. Camus", "Littérature", 1942, 2, "Roman de l'absurde."),
    ("Les Misérables", "V. Hugo", "Littérature", 1862, 1, "Grand roman social du XIXe siècle."),
    ("Une brève histoire du temps", "S. Hawking", "Sciences", 1988, 2, "Cosmologie pour le grand public."),
    ("Physique générale", "Auteur exemple", "Sciences", 2014, 3, "Mécanique et thermodynamique (ouvrage de démonstration)."),
    ("Histoire de la Méditerranée", "Auteur exemple", "Histoire", 2012, 2, "Panorama historique (ouvrage de démonstration)."),
    ("Histoire de la Tunisie", "Auteur exemple", "Histoire", 2016, 1, "Synthèse historique (ouvrage de démonstration)."),
]

BIBLIOTHECAIRE = ("Bouazizi", "Nadia", "bibliothecaire@example.com")
ADHERENTS = [
    ("Trabelsi", "Amel", "amel.trabelsi@example.com"),
    ("Ben Salah", "Karim", "karim.bensalah@example.com"),
    ("Gharbi", "Yasmine", "yasmine.gharbi@example.com"),
    ("Jlassi", "Mehdi", "mehdi.jlassi@example.com"),
    ("Haddad", "Ines", "ines.haddad@example.com"),
    ("Mansouri", "Sami", "sami.mansouri@example.com"),
]


def peupler(mot_de_passe: str, aujourdhui: date | None = None) -> None:
    """Remplit une base VIDE. Tous les comptes de démonstration partagent `mot_de_passe`."""
    aujourdhui = aujourdhui or date.today()
    if Utilisateur.query.first() is not None:
        raise RuntimeError("La base contient déjà des données : seed annulé.")

    categories = {nom: Categorie(nom=nom) for nom in CATEGORIES}
    db.session.add_all(categories.values())

    livres = {}
    for i, (titre, auteur, cat, annee, total, resume) in enumerate(LIVRES, start=1):
        livres[titre] = Livre(
            titre=titre, auteur=auteur, isbn=f"DEMO-{i:04d}", resume=resume,
            annee_publication=annee, exemplaires_total=total, exemplaires_disponibles=total,
            categorie=categories[cat],
        )
    db.session.add_all(livres.values())

    comptes = []
    for nom, prenom, email in [BIBLIOTHECAIRE]:
        u = Utilisateur(nom=nom, prenom=prenom, email=email, role=Role.BIBLIOTHECAIRE)
        u.definir_mot_de_passe(mot_de_passe)
        comptes.append(u)
    adherents = []
    for nom, prenom, email in ADHERENTS:
        u = Utilisateur(nom=nom, prenom=prenom, email=email, role=Role.ADHERENT)
        u.definir_mot_de_passe(mot_de_passe)
        adherents.append(u)
    db.session.add_all(comptes + adherents)

    jour = lambda n: aujourdhui - timedelta(days=n)  # noqa: E731
    # (adhérent, titre, jours depuis l'emprunt, jours depuis le retour ou None si en cours)
    scenario = [
        (0, "Clean Code", 5, None),                  # en cours, dans les temps
        (0, "Le Petit Prince", 30, 20),              # historique
        (1, "Fluent Python", 20, None),              # EN RETARD (échéance dépassée de 6 jours)
        (2, "Introduction à l'algorithmique", 3, None),
        (2, "Réseaux", 2, None),
        (2, "Les Misérables", 40, 30),
        (3, "L'Étranger", 25, 15),
        (4, "Une brève histoire du temps", 10, None),
        (5, "Design Patterns", 60, 50),
    ]
    for idx, titre, depuis, retour in scenario:
        db.session.add(Emprunt(
            utilisateur=adherents[idx], livre=livres[titre],
            date_emprunt=jour(depuis),
            date_retour_prevue=jour(depuis) + timedelta(days=14),
            date_retour_effective=jour(retour) if retour is not None else None,
        ))
    db.session.flush()

    # Stock disponible = total - emprunts en cours (cohérence garantie)
    for livre in livres.values():
        en_cours = sum(
            1 for e in livre.emprunts if e.date_retour_effective is None
        )
        livre.exemplaires_disponibles = livre.exemplaires_total - en_cours
    db.session.commit()

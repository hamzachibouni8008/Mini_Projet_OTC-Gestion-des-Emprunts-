"""Modèles SQLAlchemy : correspondent au diagramme de classes et au modèle de données."""
from datetime import date

from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


class Role:
    ADHERENT = "ADHERENT"
    BIBLIOTHECAIRE = "BIBLIOTHECAIRE"


class Utilisateur(db.Model):
    __tablename__ = "utilisateur"
    __table_args__ = (
        db.CheckConstraint("role IN ('ADHERENT','BIBLIOTHECAIRE')", name="ck_utilisateur_role"),
    )

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(80), nullable=False)
    prenom = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    mot_de_passe_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=Role.ADHERENT)
    actif = db.Column(db.Boolean, nullable=False, default=True)
    date_inscription = db.Column(db.Date, nullable=False, default=date.today)

    emprunts = db.relationship("Emprunt", back_populates="utilisateur", lazy="dynamic")

    @property
    def is_active(self):
        return self.actif

    def definir_mot_de_passe(self, mot_de_passe: str) -> None:
        # Le mot de passe n'est jamais stocké en clair, uniquement son hachage salé.
        self.mot_de_passe_hash = generate_password_hash(mot_de_passe)

    def verifier_mot_de_passe(self, mot_de_passe: str) -> bool:
        return check_password_hash(self.mot_de_passe_hash, mot_de_passe)

    def est_bibliothecaire(self) -> bool:
        return self.role == Role.BIBLIOTHECAIRE

    @property
    def nom_complet(self) -> str:
        return f"{self.prenom} {self.nom}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nom": self.nom,
            "prenom": self.prenom,
            "nom_complet": self.nom_complet,
            "email": self.email,
            "role": self.role,
            "actif": self.actif,
            "date_inscription": self.date_inscription.isoformat() if self.date_inscription else None,
        }


class Categorie(db.Model):
    __tablename__ = "categorie"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(80), nullable=False, unique=True)

    livres = db.relationship("Livre", back_populates="categorie", lazy="dynamic")

    def to_dict(self, nb_livres: int | None = None) -> dict:
        data = {"id": self.id, "nom": self.nom}
        if nb_livres is not None:
            data["nb_livres"] = nb_livres
        return data


class Livre(db.Model):
    __tablename__ = "livre"
    __table_args__ = (
        db.CheckConstraint("exemplaires_total >= 0", name="ck_livre_total_positif"),
        db.CheckConstraint("exemplaires_disponibles >= 0", name="ck_livre_dispo_positif"),
        db.CheckConstraint(
            "exemplaires_disponibles <= exemplaires_total", name="ck_livre_dispo_max"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(200), nullable=False, index=True)
    auteur = db.Column(db.String(120), nullable=False)
    isbn = db.Column(db.String(20), unique=True)
    resume = db.Column(db.Text)
    annee_publication = db.Column(db.Integer)
    exemplaires_total = db.Column(db.Integer, nullable=False, default=1)
    exemplaires_disponibles = db.Column(db.Integer, nullable=False, default=1)
    categorie_id = db.Column(db.Integer, db.ForeignKey("categorie.id"))

    categorie = db.relationship("Categorie", back_populates="livres")
    emprunts = db.relationship("Emprunt", back_populates="livre", lazy="dynamic")

    def est_disponible(self) -> bool:
        return self.exemplaires_disponibles > 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "titre": self.titre,
            "auteur": self.auteur,
            "isbn": self.isbn,
            "resume": self.resume,
            "annee_publication": self.annee_publication,
            "exemplaires_total": self.exemplaires_total,
            "exemplaires_disponibles": self.exemplaires_disponibles,
            "disponible": self.est_disponible(),
            "categorie_id": self.categorie_id,
            "categorie_nom": self.categorie.nom if self.categorie else None,
        }


class Emprunt(db.Model):
    """Un emprunt est « en cours » tant que date_retour_effective est NULL.
    Il est « en retard » s'il est en cours et que la date prévue est dépassée
    (l'état n'est pas stocké : il est calculé, donc toujours cohérent)."""

    __tablename__ = "emprunt"

    id = db.Column(db.Integer, primary_key=True)
    utilisateur_id = db.Column(db.Integer, db.ForeignKey("utilisateur.id"), nullable=False, index=True)
    livre_id = db.Column(db.Integer, db.ForeignKey("livre.id"), nullable=False, index=True)
    date_emprunt = db.Column(db.Date, nullable=False, default=date.today)
    date_retour_prevue = db.Column(db.Date, nullable=False)
    date_retour_effective = db.Column(db.Date)
    prolonge = db.Column(db.Boolean, nullable=False, default=False)

    utilisateur = db.relationship("Utilisateur", back_populates="emprunts")
    livre = db.relationship("Livre", back_populates="emprunts")

    def est_en_cours(self) -> bool:
        return self.date_retour_effective is None

    def est_en_retard(self, aujourdhui: date | None = None) -> bool:
        aujourdhui = aujourdhui or date.today()
        return self.est_en_cours() and self.date_retour_prevue < aujourdhui

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "utilisateur_id": self.utilisateur_id,
            "utilisateur_nom": self.utilisateur.nom_complet if self.utilisateur else None,
            "livre_id": self.livre_id,
            "livre_titre": self.livre.titre if self.livre else None,
            "date_emprunt": self.date_emprunt.isoformat() if self.date_emprunt else None,
            "date_retour_prevue": (
                self.date_retour_prevue.isoformat() if self.date_retour_prevue else None
            ),
            "date_retour_effective": (
                self.date_retour_effective.isoformat() if self.date_retour_effective else None
            ),
            "prolonge": self.prolonge,
            "en_cours": self.est_en_cours(),
            "en_retard": self.est_en_retard(),
        }

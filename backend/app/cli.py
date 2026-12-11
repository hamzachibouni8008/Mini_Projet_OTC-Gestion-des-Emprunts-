"""Commandes : `flask --app wsgi init-db` et `flask --app wsgi seed`."""
import secrets

import click

from .extensions import db


def enregistrer_commandes(app):
    @app.cli.command("init-db")
    def init_db():
        """Crée les tables (sans effacer l'existant)."""
        db.create_all()
        click.echo("Tables créées.")

    @app.cli.command("seed")
    @click.option("--password", default=None, help="Mot de passe des comptes de démonstration.")
    def seed(password):
        """Insère des données de démonstration fictives dans une base vide."""
        from .seed import BIBLIOTHECAIRE, peupler

        db.create_all()
        genere = password is None
        password = password or secrets.token_urlsafe(9)
        try:
            peupler(password)
        except RuntimeError as erreur:
            raise click.ClickException(str(erreur))
        click.echo("Données de démonstration insérées.")
        click.echo(f"Bibliothécaire : {BIBLIOTHECAIRE[2]}")
        click.echo("Adhérents      : voir app/seed.py (ex. amel.trabelsi@example.com)")
        click.echo(f"Mot de passe   : {password}" + ("  (généré, notez-le)" if genere else ""))

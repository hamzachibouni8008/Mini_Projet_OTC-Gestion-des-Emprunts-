# Gestion des emprunts d'une bibliothèque universitaire

Le dossier `code/` est structuré en **deux projets indépendants** :

- [`backend/`](backend/README.md) : API REST JSON en Python / Flask + SQLite.
- [`frontend/`](frontend/README.md) : Pages web natives (HTML, CSS, JavaScript + jQuery AJAX, Bootstrap) qui consomment l'API Flask.
- `conception/` : Diagrammes et maquettes de conception.

## Démarrage rapide

1. **Lancer l'API Flask (`backend/`)** :
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   flask --app wsgi seed --password "UnMotDePasseDeDemo"
   flask --app wsgi run   # http://127.0.0.1:5000
   ```

2. **Servir les pages web (`frontend/`)** :
   Copiez `frontend/env.example.js` vers `frontend/env.js` si besoin, puis servez le dossier `frontend/` avec n'importe quel serveur statique (Apache, Nginx, Live Server, etc.) sur `http://127.0.0.1:5173`.

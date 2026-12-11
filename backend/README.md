# Backend — API Flask (Bibliothèque universitaire)

API REST JSON (Flask + SQLAlchemy + SQLite) implémentant les règles de gestion (F1 à F17).
Authentification par jeton signé (`Authorization: Bearer <token>`), CORS configurable via `.env`.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env               # Windows : copy .env.example .env
```

Variables principales dans `.env` :
- `SECRET_KEY` : clé secrète pour signer les jetons (obligatoire en production).
- `APP_ENV` : `development` ou `production`.
- `CORS_ORIGINS` : origines autorisées pour le frontend (ex. `http://localhost:5173,http://127.0.0.1:5173`).
- `TOKEN_EXPIRATION` : durée de validité des jetons en secondes (`86400` par défaut).
- `LOAN_DAYS`, `MAX_LOANS`, `EXTENSION_DAYS` : règles d'emprunt.

## Lancer et tester

```bash
flask --app wsgi seed --password "UnMotDePasseDeDemo"
flask --app wsgi run               # http://127.0.0.1:5000
python -m pytest                   # suite de tests
```

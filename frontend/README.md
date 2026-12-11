# Frontend — Pages web natives (Bibliothèque universitaire)

Projet web indépendant composé uniquement de pages **HTML, CSS, JavaScript natif et jQuery AJAX** (`$.ajax`), sans serveur dédié ni framework.

## Configuration (`env.js`, équivalent `.env`)

Copiez `env.example.js` vers `env.js` et adaptez les valeurs :
```bash
cp env.example.js env.js
```

Variables dans `env.js` (`window.__ENV__`) :
- `API_BASE_URL` : URL de base de l'API Flask (par défaut `http://127.0.0.1:5000`).
- `APP_NAME` : titre de l'application affiché dans les pages.

## Utilisation

Ouvrez ou servez le dossier `frontend/` avec n'importe quel serveur HTTP statique (Apache, Nginx, Live Server, `python3 -m http.server 5173`, etc.).

## Structure

- `*.html` : pages natives (catalogue, fiche livre, connexion, inscription, espace adhérent, espace bibliothécaire).
- `env.example.js` / `env.js` : configuration d'environnement côté client.
- `css/styles.css` : styles complémentaires.
- `js/config.js`, `js/api.js`, `js/app.js` : configuration, client `$.ajax` avec jeton Bearer, barre de navigation et utilitaires.
- `js/pages/*.js` : logique jQuery de chaque page.
- `vendor/` : Bootstrap 5 et jQuery 3.7.1 en local (aucune dépendance CDN).

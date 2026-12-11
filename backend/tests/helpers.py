"""Fonctions utilitaires pour les tests d'intégration de l'API JSON."""

MDP = "motdepasse1"


def se_connecter(client, email, mot_de_passe=MDP):
    return client.post("/api/auth/connexion", json={"email": email, "mot_de_passe": mot_de_passe})


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


class AuthTestClient:
    """Enveloppe autour du client de test Flask injectant automatiquement le jeton Bearer."""

    def __init__(self, client, token: str):
        self._client = client
        self._headers = auth_headers(token)

    def _fusionner_headers(self, kwargs):
        headers = dict(self._headers)
        if kwargs.get("headers"):
            headers.update(kwargs["headers"])
        kwargs["headers"] = headers
        return kwargs

    def get(self, url, **kwargs):
        return self._client.get(url, **self._fusionner_headers(kwargs))

    def post(self, url, **kwargs):
        return self._client.post(url, **self._fusionner_headers(kwargs))

    def put(self, url, **kwargs):
        return self._client.put(url, **self._fusionner_headers(kwargs))

    def delete(self, url, **kwargs):
        return self._client.delete(url, **self._fusionner_headers(kwargs))

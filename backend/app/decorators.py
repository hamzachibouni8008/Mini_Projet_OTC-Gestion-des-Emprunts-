"""Contrôle d'accès par authentification et rôle pour l'API JSON."""
from functools import wraps

from flask import g, jsonify


def login_required(vue):
    """Exige un utilisateur authentifié (sinon 401 JSON)."""

    @wraps(vue)
    def enveloppe(*args, **kwargs):
        if getattr(g, "current_user", None) is None:
            return jsonify({"error": "Authentification requise."}), 401
        return vue(*args, **kwargs)

    return enveloppe


def role_required(*roles):
    """Exige un utilisateur authentifié ayant l'un des rôles donnés (401 ou 403 JSON)."""

    def decorateur(vue):
        @wraps(vue)
        def enveloppe(*args, **kwargs):
            utilisateur = getattr(g, "current_user", None)
            if utilisateur is None:
                return jsonify({"error": "Authentification requise."}), 401
            if utilisateur.role not in roles:
                return jsonify({"error": "Accès refusé : droits insuffisants."}), 403
            return vue(*args, **kwargs)

        return enveloppe

    return decorateur

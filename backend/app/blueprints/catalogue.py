"""Consultation publique du catalogue (F1, F2, F3)."""
from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import func, or_

from ..extensions import db
from ..models import Categorie, Livre

bp = Blueprint("catalogue", __name__, url_prefix="/api")


@bp.get("/catalogue")
def index():
    terme = request.args.get("q", "").strip()[:100]
    categorie_id = request.args.get("categorie", type=int)
    page = max(1, request.args.get("page", 1, type=int))

    requete = Livre.query
    if terme:
        motif = f"%{terme}%"
        requete = requete.filter(or_(Livre.titre.ilike(motif), Livre.auteur.ilike(motif)))
    if categorie_id:
        requete = requete.filter(Livre.categorie_id == categorie_id)

    pagination = requete.order_by(Livre.titre).paginate(
        page=page, per_page=current_app.config["BOOKS_PER_PAGE"], error_out=False
    )
    return jsonify(
        {
            "items": [livre.to_dict() for livre in pagination.items],
            "page": pagination.page,
            "pages": pagination.pages,
            "total": pagination.total,
            "per_page": pagination.per_page,
            "has_prev": pagination.has_prev,
            "has_next": pagination.has_next,
        }
    )


@bp.get("/categories")
def categories():
    liste = (
        db.session.query(Categorie, func.count(Livre.id))
        .outerjoin(Livre)
        .group_by(Categorie.id)
        .order_by(Categorie.nom)
        .all()
    )
    return jsonify({"categories": [c.to_dict(nb_livres=nb) for c, nb in liste]})


@bp.get("/livres/<int:livre_id>")
def fiche(livre_id):
    livre = db.get_or_404(Livre, livre_id)
    return jsonify({"livre": livre.to_dict()})

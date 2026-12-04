from flask import Blueprint, g, jsonify, request

import models
import openlibrary
from routes.auth import api_login_required

bp = Blueprint("api", __name__, url_prefix="/api")

BOOK_FIELDS = ("title", "author", "isbn", "genre", "pages", "year", "cover_url")


def not_found():
    return jsonify({"error": "Livre introuvable."}), 404


@bp.route("/books", methods=["GET"])
@api_login_required
def list_books():
    q = request.args.get("q", "").strip()
    status = request.args.get("status")
    books = models.list_books(g.user["id"], q or None, status)
    return jsonify([models.row_to_dict(b) for b in books]), 200


@bp.route("/books/<int:book_id>", methods=["GET"])
@api_login_required
def get_book(book_id):
    book = models.get_book(g.user["id"], book_id)
    if book is None:
        return not_found()
    data = models.row_to_dict(book)
    review = models.get_user_review(g.user["id"], book_id)
    data["my_review"] = dict(review) if review else None
    return jsonify(data), 200


@bp.route("/books", methods=["POST"])
@api_login_required
def create_book():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "Le corps de la requête doit être un objet JSON."}), 400

    data, errors = models.validate_book(body)
    if errors:
        return jsonify({"error": "Données invalides.", "details": errors}), 400

    book_id, error = models.add_book(g.user["id"], data)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(models.row_to_dict(models.get_book(g.user["id"], book_id))), 201


@bp.route("/books/<int:book_id>", methods=["PUT"])
@api_login_required
def update_book(book_id):
    book = models.get_book(g.user["id"], book_id)
    if book is None:
        return not_found()

    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not body:
        return jsonify({"error": "Le corps de la requête doit être un objet JSON non vide."}), 400

    if any(f in body for f in BOOK_FIELDS):
        if book["added_by"] != g.user["id"]:
            return jsonify({"error": "Seul l'utilisateur qui a ajouté ce livre peut le modifier."}), 403
        merged = {f: body.get(f, book[f]) for f in BOOK_FIELDS}
        data, errors = models.validate_book(merged)
        if errors:
            return jsonify({"error": "Données invalides.", "details": errors}), 400
        error = models.update_book(book_id, data)
        if error:
            return jsonify({"error": error}), 400

    
    if "status" in body:
        if body["status"] not in models.STATUSES:
            return jsonify({"error": "Statut invalide.", "allowed": list(models.STATUSES)}), 400
        models.set_status(g.user["id"], book_id, body["status"])

   
    if "current_page" in body:
        book = models.get_book(g.user["id"], book_id)
        error = models.set_current_page(g.user["id"], book, body["current_page"])
        if error:
            return jsonify({"error": error}), 400

    return jsonify(models.row_to_dict(models.get_book(g.user["id"], book_id))), 200


@bp.route("/books/<int:book_id>", methods=["DELETE"])
@api_login_required
def delete_book(book_id):
    if models.get_book(g.user["id"], book_id) is None:
        return not_found()
    models.remove_book(g.user["id"], book_id)
    return jsonify({"message": "Livre supprimé.", "id": book_id}), 200


@bp.route("/stats", methods=["GET"])
@api_login_required
def stats():
    return jsonify(models.get_stats(g.user["id"])), 200


@bp.route("/lookup", methods=["GET"])
@api_login_required
def lookup():
    """Suggestions pour remplir le formulaire d'ajout : d'abord le catalogue
    local, ensuite Open Library."""
    q = request.args.get("q", "").strip()
    if len(q) < 3 or len(q) > 100:
        return jsonify({"error": "La recherche doit contenir entre 3 et 100 caractères."}), 400

    catalogue = [dict(b) for b in models.search_catalogue(q)]

    online, online_error = [], None
    try:
        online = openlibrary.search(q)
    except openlibrary.OpenLibraryError as e:
        online_error = str(e)

    
    known_isbns = {b["isbn"] for b in catalogue if b["isbn"]}
    known_titles = {(b["title"].lower(), b["author"].lower()) for b in catalogue}
    online = [b for b in online
              if b["isbn"] not in known_isbns
              and (b["title"].lower(), b["author"].lower()) not in known_titles]

    return jsonify({"catalogue": catalogue, "openlibrary": online,
                    "openlibrary_error": online_error}), 200

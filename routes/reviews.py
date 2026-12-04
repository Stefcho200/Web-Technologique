from flask import Blueprint, abort, flash, g, redirect, request, url_for

import models
from routes.auth import login_required

bp = Blueprint("reviews", __name__)


@bp.route("/books/<int:book_id>/review", methods=["POST"])
@login_required
def create(book_id):
    if models.get_book(g.user["id"], book_id) is None:
        abort(404)

    comment = request.form.get("comment", "").strip()
    try:
        rating = int(request.form.get("rating", ""))
    except ValueError:
        rating = 0

    if rating < 1 or rating > 5:
        flash("La note doit être entre 1 et 5.", "error")
    elif not comment:
        flash("La critique ne peut pas être vide.", "error")
    elif len(comment) > 5000:
        flash("La critique est trop longue (5000 caractères maximum).", "error")
    else:
        error = models.add_review(g.user["id"], book_id, rating, comment)
        flash(error or "Critique enregistrée.", "error" if error else "info")

    return redirect(url_for("books.detail", book_id=book_id))

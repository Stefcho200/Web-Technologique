from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

import models
from routes.auth import login_required

bp = Blueprint("books", __name__, url_prefix="/books")


def get_book_or_404(book_id):
    book = models.get_book(g.user["id"], book_id)
    if book is None:
        abort(404)
    return book


@bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    books = models.list_books(g.user["id"], q or None, status or None)
    return render_template("books/index.html", books=books, q=q, status=status,
                           statuses=models.STATUSES)


@bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    form = {}
    if request.method == "POST":
        form = request.form
        data, errors = models.validate_book(form)
        if not errors:
            book_id, error = models.add_book(g.user["id"], data)
            if error:
                errors.append(error)
            else:
                flash("Livre ajouté.")
                return redirect(url_for("books.detail", book_id=book_id))
        for e in errors:
            flash(e, "error")
    return render_template("books/form.html", form=form, book=None)


@bp.route("/<int:book_id>")
@login_required
def detail(book_id):
    book = get_book_or_404(book_id)
    review = models.get_user_review(g.user["id"], book_id)
    return render_template("books/detail.html", book=book, review=review,
                           statuses=models.STATUSES)


@bp.route("/<int:book_id>/edit", methods=["GET", "POST"])
@login_required
def edit(book_id):
    book = get_book_or_404(book_id)
    if book["added_by"] != g.user["id"]:
        flash("Seul l'utilisateur qui a ajouté ce livre au catalogue peut le modifier.", "error")
        return redirect(url_for("books.detail", book_id=book_id))

    form = dict(book)
    if request.method == "POST":
        form = request.form
        data, errors = models.validate_book(form)
        if not errors:
            error = models.update_book(book_id, data)
            if error:
                errors.append(error)
            else:
                flash("Livre modifié.")
                return redirect(url_for("books.detail", book_id=book_id))
        for e in errors:
            flash(e, "error")
    return render_template("books/form.html", form=form, book=book)


@bp.route("/<int:book_id>/delete", methods=["POST"])
@login_required
def delete(book_id):
    get_book_or_404(book_id)
    models.remove_book(g.user["id"], book_id)
    flash("Livre retiré de votre bibliothèque.")
    return redirect(url_for("books.index"))


@bp.route("/<int:book_id>/status", methods=["POST"])
@login_required
def change_status(book_id):
    get_book_or_404(book_id)
    status = request.form.get("status")
    if status not in models.STATUSES:
        flash("Statut invalide.", "error")
    else:
        models.set_status(g.user["id"], book_id, status)
    return redirect(url_for("books.detail", book_id=book_id))


@bp.route("/<int:book_id>/progress", methods=["POST"])
@login_required
def progress(book_id):
   
    book = get_book_or_404(book_id)
    error = models.set_current_page(g.user["id"], book, request.form.get("current_page"))
    if error:
        flash(error, "error")
    return redirect(url_for("books.detail", book_id=book_id))


@bp.route("/<int:book_id>/take", methods=["POST"])
@login_required
def take(book_id):
    
    if models.get_catalogue_book(book_id) is None:
        abort(404)
    if models.add_existing_book(g.user["id"], book_id):
        flash("Livre ajouté à votre liste de lecture.")
    else:
        flash("Ce livre est déjà dans votre bibliothèque.", "error")
    return redirect(url_for("books.detail", book_id=book_id))

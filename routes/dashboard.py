from flask import Blueprint, g, redirect, render_template, url_for

import models
from routes.auth import login_required

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def home():
    if g.user is None:
        return redirect(url_for("auth.login"))
    return redirect(url_for("dashboard.index"))


@bp.route("/dashboard")
@login_required
def index():
    stats = models.get_stats(g.user["id"])
    reading = models.list_books(g.user["id"], status="En cours de lecture")
    return render_template("dashboard.html", stats=stats, reading=reading)


@bp.route("/recommendations")
@login_required
def recommendations():
    books = models.get_recommendations(g.user["id"])
    return render_template("recommendations.html", books=books)

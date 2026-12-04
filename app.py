import os

from flask import Flask, jsonify, render_template, request

import db
from routes import api, auth, books, dashboard, reviews


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "cle-de-developpement-a-changer")
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    app.teardown_appcontext(db.close_db)

    app.register_blueprint(auth.bp)
    app.register_blueprint(books.bp)
    app.register_blueprint(reviews.bp)
    app.register_blueprint(dashboard.bp)
    app.register_blueprint(api.bp)

    @app.errorhandler(404)
    def page_not_found(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Ressource introuvable."}), 404
        return render_template("404.html"), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Méthode non autorisée."}), 405
        return e

    return app


app = create_app()

if __name__ == "__main__":
    if not os.path.exists(db.DB_PATH):
        print("Base de donnees absente, lancez d'abord : python seed.py")
    app.run(host="127.0.0.1", port=5000, debug=True)

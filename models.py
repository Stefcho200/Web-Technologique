import sqlite3
from datetime import date

from db import get_db

STATUSES = ("Je veux lire", "En cours de lecture", "Lu")

# colonnes renvoyées pour un livre de la bibliothèque de l'utilisateur
BOOK_SELECT = """
    SELECT b.id, b.title, b.author, b.isbn, b.genre, b.pages, b.year, b.cover_url,
           b.added_by, ub.status, ub.current_page, ub.started_at, ub.finished_at, ub.added_at,
           (SELECT ROUND(AVG(r.rating), 1) FROM reviews r WHERE r.book_id = b.id) AS avg_rating,
           (SELECT COUNT(*) FROM reviews r WHERE r.book_id = b.id) AS review_count
    FROM user_books ub
    JOIN books b ON b.id = ub.book_id
    WHERE ub.user_id = ?
"""


def row_to_dict(row):
    d = dict(row)
    if d.get("pages"):
        d["progress"] = round(d.get("current_page", 0) * 100 / d["pages"])
    return d


def escape_like(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_books(user_id, q=None, status=None):
    sql = BOOK_SELECT
    params = [user_id]

    if status in STATUSES:
        sql += " AND ub.status = ?"
        params.append(status)

    if q:
        pattern = "%" + escape_like(q) + "%"
        sql += """ AND (b.title LIKE ? ESCAPE '\\' OR b.author LIKE ? ESCAPE '\\'
                        OR b.genre LIKE ? ESCAPE '\\')
                   ORDER BY CASE
                       WHEN LOWER(b.title) = LOWER(?) THEN 0
                       WHEN b.title LIKE ? ESCAPE '\\' THEN 1
                       WHEN b.author LIKE ? ESCAPE '\\' THEN 2
                       ELSE 3
                   END, b.title"""
        params += [pattern, pattern, pattern, q, pattern, pattern]
    else:
        sql += " ORDER BY ub.added_at DESC, b.title"

    return get_db().execute(sql, params).fetchall()


def get_book(user_id, book_id):
    return get_db().execute(BOOK_SELECT + " AND b.id = ?", (user_id, book_id)).fetchone()


def get_catalogue_book(book_id):
    return get_db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()


def search_catalogue(q, limit=5):
    """Suggestions pour le formulaire d'ajout : livres deja presents dans le
    catalogue commun, quel que soit l'utilisateur qui les a ajoutes."""
    pattern = "%" + escape_like(q) + "%"
    return get_db().execute(
        """SELECT id, title, author, isbn, genre, pages, year, cover_url
           FROM books
           WHERE title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\'
           ORDER BY CASE
               WHEN LOWER(title) = LOWER(?) THEN 0
               WHEN title LIKE ? ESCAPE '\\' THEN 1
               ELSE 2
           END, title
           LIMIT ?""",
        (pattern, pattern, q, pattern, limit),
    ).fetchall()


def validate_book(data):
    """Vérifie les champs d'un livre. Renvoie (données propres, liste d'erreurs)."""
    errors = []
    clean = {}

    for field, label, max_len in (("title", "Le titre", 200), ("author", "L'auteur", 80), ("genre", "Le genre", 50)):
        value = str(data.get(field) or "").strip()
        if not value:
            errors.append(f"{label} est obligatoire.")
        elif len(value) > max_len:
            errors.append(f"{label} est trop long ({max_len} caractères maximum).")
        clean[field] = value

    if any(c.isdigit() for c in clean["author"]):
        errors.append("L'auteur ne peut pas contenir de chiffres.")

    try:
        clean["pages"] = int(data.get("pages"))
        if clean["pages"] <= 0:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("Le nombre de pages doit être un entier positif.")

    year = str(data.get("year") or "").strip()
    if year:
        try:
            clean["year"] = int(year)
            if clean["year"] > date.today().year:
                errors.append("L'année ne peut pas être dans le futur.")
        except ValueError:
            errors.append("L'année doit être un nombre.")
    else:
        clean["year"] = None

    isbn = str(data.get("isbn") or "").replace("-", "").replace(" ", "").upper()
    if isbn:
        if len(isbn) not in (10, 13) or not isbn[:-1].isdigit() or not (isbn[-1].isdigit() or isbn[-1] == "X"):
            errors.append("L'ISBN doit contenir 10 ou 13 chiffres.")
    clean["isbn"] = isbn or None

    cover = str(data.get("cover_url") or "").strip()
    if cover and not (cover.startswith("http://") or cover.startswith("https://")):
        errors.append("L'URL de couverture doit commencer par http:// ou https://.")
    clean["cover_url"] = cover or None

    return clean, errors


def add_book(user_id, data):
    """Ajoute un livre à la bibliothèque. Si l'ISBN existe déjà dans le catalogue,
    on réutilise ce livre au lieu d'en créer un doublon. Renvoie (book_id, erreur)."""
    db = get_db()
    existing = None
    if data["isbn"]:
        existing = db.execute("SELECT id FROM books WHERE isbn = ?", (data["isbn"],)).fetchone()

    if existing:
        book_id = existing["id"]
    else:
        cur = db.execute(
            """INSERT INTO books (title, author, isbn, genre, pages, year, cover_url, added_by)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (data["title"], data["author"], data["isbn"], data["genre"],
             data["pages"], data["year"], data["cover_url"], user_id),
        )
        book_id = cur.lastrowid

    try:
        db.execute("INSERT INTO user_books (user_id, book_id) VALUES (?, ?)", (user_id, book_id))
    except sqlite3.IntegrityError:
        db.rollback()
        return None, "Ce livre est déjà dans votre bibliothèque."
    db.commit()
    return book_id, None


def add_existing_book(user_id, book_id):
    db = get_db()
    try:
        db.execute("INSERT INTO user_books (user_id, book_id) VALUES (?, ?)", (user_id, book_id))
        db.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def update_book(book_id, data):
    db = get_db()
    try:
        db.execute(
            """UPDATE books SET title = ?, author = ?, isbn = ?, genre = ?, pages = ?,
                                year = ?, cover_url = ?
               WHERE id = ?""",
            (data["title"], data["author"], data["isbn"], data["genre"],
             data["pages"], data["year"], data["cover_url"], book_id),
        )
        # la page actuelle ne doit pas dépasser le nouveau nombre de pages
        db.execute("UPDATE user_books SET current_page = ? WHERE book_id = ? AND current_page > ?",
                   (data["pages"], book_id, data["pages"]))
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return "Un autre livre du catalogue a déjà cet ISBN."
    return None


def remove_book(user_id, book_id):
    """Retire le livre de la bibliothèque de l'utilisateur. Le livre est supprimé
    du catalogue seulement si plus personne ne l'a."""
    db = get_db()
    db.execute("DELETE FROM user_books WHERE user_id = ? AND book_id = ?", (user_id, book_id))
    db.execute("DELETE FROM reviews WHERE user_id = ? AND book_id = ?", (user_id, book_id))
    db.execute("""DELETE FROM books WHERE id = ?
                  AND NOT EXISTS (SELECT 1 FROM user_books WHERE book_id = ?)""",
               (book_id, book_id))
    db.commit()


def set_status(user_id, book_id, status):
    db = get_db()
    if status == "Je veux lire":
        sql = """UPDATE user_books SET status = ?, current_page = 0,
                        started_at = NULL, finished_at = NULL
                 WHERE user_id = ? AND book_id = ? AND status != ?"""
    elif status == "En cours de lecture":
        sql = """UPDATE user_books SET status = ?,
                        started_at = COALESCE(started_at, datetime('now')), finished_at = NULL
                 WHERE user_id = ? AND book_id = ? AND status != ?"""
    else:
        sql = """UPDATE user_books SET status = ?,
                        current_page = (SELECT pages FROM books WHERE id = user_books.book_id),
                        started_at = COALESCE(started_at, datetime('now')),
                        finished_at = datetime('now')
                 WHERE user_id = ? AND book_id = ? AND status != ?"""
    db.execute(sql, (status, user_id, book_id, status))
    db.commit()


def set_current_page(user_id, book, page):
    """Renvoie un message d'erreur ou None."""
    if book["status"] != "En cours de lecture":
        return "La page actuelle se saisit seulement pour un livre en cours de lecture."
    try:
        page = int(page)
    except (TypeError, ValueError):
        return "La page doit être un nombre entier."
    if page < 0 or page > book["pages"]:
        return f"La page doit être entre 0 et {book['pages']}."
    db = get_db()
    db.execute("UPDATE user_books SET current_page = ? WHERE user_id = ? AND book_id = ?",
               (page, user_id, book["id"]))
    db.commit()
    return None


def get_user_review(user_id, book_id):
    return get_db().execute("SELECT * FROM reviews WHERE user_id = ? AND book_id = ?",
                            (user_id, book_id)).fetchone()


def add_review(user_id, book_id, rating, comment):
    """Enregistre une critique dans une transaction exclusive. Renvoie une erreur ou None."""
    db = get_db()
    db.execute("BEGIN EXCLUSIVE")
    try:
        row = db.execute("SELECT status FROM user_books WHERE user_id = ? AND book_id = ?",
                         (user_id, book_id)).fetchone()
        if row is None or row["status"] != "Lu":
            db.rollback()
            return "Vous pouvez noter un livre seulement après l'avoir lu."

        already = db.execute("SELECT 1 FROM reviews WHERE user_id = ? AND book_id = ?",
                             (user_id, book_id)).fetchone()
        if already:
            db.rollback()
            return "Vous avez déjà écrit une critique pour ce livre."

        db.execute("INSERT INTO reviews (user_id, book_id, rating, comment) VALUES (?, ?, ?, ?)",
                   (user_id, book_id, rating, comment))
        db.commit()
    except sqlite3.Error:
        db.rollback()
        raise
    return None


def get_stats(user_id):
    db = get_db()

    favourite = db.execute(
        """SELECT b.genre, COUNT(*) AS n
           FROM user_books ub JOIN books b ON b.id = ub.book_id
           WHERE ub.user_id = ? AND ub.status = 'Lu'
           GROUP BY b.genre
           ORDER BY n DESC, b.genre
           LIMIT 1""",
        (user_id,),
    ).fetchone()

    totals = db.execute(
        """SELECT COUNT(*) AS total,
                  COALESCE(SUM(CASE WHEN ub.status = 'Je veux lire' THEN 1 ELSE 0 END), 0) AS to_read,
                  COALESCE(SUM(CASE WHEN ub.status = 'En cours de lecture' THEN 1 ELSE 0 END), 0) AS reading,
                  COALESCE(SUM(CASE WHEN ub.status = 'Lu' THEN 1 ELSE 0 END), 0) AS read,
                  COALESCE(SUM(CASE WHEN ub.status = 'Lu' THEN b.pages
                                    WHEN ub.status = 'En cours de lecture' THEN ub.current_page
                                    ELSE 0 END), 0) AS pages_read
           FROM user_books ub JOIN books b ON b.id = ub.book_id
           WHERE ub.user_id = ?""",
        (user_id,),
    ).fetchone()

    top = db.execute(
        """SELECT b.id, b.title, b.author, b.cover_url,
                  ROUND(AVG(r.rating), 1) AS avg_rating, COUNT(r.id) AS review_count
           FROM reviews r JOIN books b ON b.id = r.book_id
           GROUP BY b.id
           ORDER BY AVG(r.rating) DESC, COUNT(r.id) DESC, b.title
           LIMIT 3"""
    ).fetchall()

    return {
        "favourite_genre": favourite["genre"] if favourite else None,
        "pages_read": totals["pages_read"],
        "books_total": totals["total"],
        "books_to_read": totals["to_read"],
        "books_reading": totals["reading"],
        "books_read": totals["read"],
        "top_rated": [dict(r) for r in top],
    }


def get_recommendations(user_id, limit=12):
    """Livres du catalogue dans les genres que l'utilisateur a lus,
    et qu'il n'a pas encore dans sa bibliothèque."""
    return get_db().execute(
        """SELECT b.id, b.title, b.author, b.genre, b.pages, b.year, b.cover_url,
                  ROUND(AVG(r.rating), 1) AS avg_rating, COUNT(r.id) AS review_count
           FROM books b
           LEFT JOIN reviews r ON r.book_id = b.id
           WHERE b.genre IN (SELECT b2.genre
                             FROM user_books ub2 JOIN books b2 ON b2.id = ub2.book_id
                             WHERE ub2.user_id = ? AND ub2.status = 'Lu')
             AND b.id NOT IN (SELECT book_id FROM user_books WHERE user_id = ?)
           GROUP BY b.id
           ORDER BY avg_rating IS NULL, avg_rating DESC, review_count DESC, b.title
           LIMIT ?""",
        (user_id, user_id, limit),
    ).fetchall()

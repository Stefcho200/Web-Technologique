"""Crée la base de données et la remplit avec des données de test.

Les livres viennent de books_data.json, récupéré depuis l'API Open Library
(https://openlibrary.org/developers/api). Relancer ce script efface la base.
"""
import json
import os
import random
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

import db

USERS = [
    ("test@example.com", "test1234"),
    ("marie@example.com", "marie1234"),
    ("lucas@example.com", "lucas1234"),
    ("anapetrova@example.com", "ana12345"),
]

COMMENTS = {
    5: [
        "Un chef-d'œuvre, je l'ai lu d'une traite.",
        "Excellent du début à la fin, je le relirai.",
        "Un des meilleurs livres que j'ai lus cette année.",
    ],
    4: [
        "Très bon livre, quelques longueurs au milieu mais la fin vaut le coup.",
        "Bien écrit et prenant, je le recommande.",
        "Les personnages sont réussis, l'histoire aussi.",
    ],
    3: [
        "Correct, mais je m'attendais à mieux vu sa réputation.",
        "Intéressant par moments, un peu lent ailleurs.",
    ],
    2: [
        "J'ai eu du mal à le finir, le style ne m'a pas plu.",
        "Trop long pour ce qu'il raconte.",
    ],
    1: [
        "Pas du tout accroché, dommage.",
    ],
}


def fmt(d):
    return d.strftime("%Y-%m-%d %H:%M:%S")


def main():
    random.seed(42)
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "books_data.json"), encoding="utf-8") as f:
        books = json.load(f)

    conn = db.connect()
    db.init_db(conn)

    user_ids = []
    for email, password in USERS:
        cur = conn.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)",
                           (email, generate_password_hash(password)))
        user_ids.append(cur.lastrowid)

    now = datetime.now()
    random.shuffle(books)

    for book in books:
        owners = random.sample(user_ids, random.randint(1, 3))
        added_at = now - timedelta(days=random.randint(60, 400))

        cur = conn.execute(
            """INSERT INTO books (title, author, isbn, genre, pages, year, cover_url, added_by, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (book["title"], book["author"], book["isbn"], book["genre"], book["pages"],
             book["year"], book["cover_url"], owners[0], fmt(added_at)),
        )
        book_id = cur.lastrowid

        for user_id in owners:
            status = random.choices(["Je veux lire", "En cours de lecture", "Lu"], [3, 2, 5])[0]
            current_page, started, finished = 0, None, None
            user_added = added_at + timedelta(days=random.randint(0, 30))

            if status == "En cours de lecture":
                started = user_added + timedelta(days=random.randint(1, 20))
                current_page = random.randint(1, book["pages"] - 1)
            elif status == "Lu":
                started = user_added + timedelta(days=random.randint(1, 20))
                finished = started + timedelta(days=random.randint(3, 25))
                current_page = book["pages"]

            conn.execute(
                """INSERT INTO user_books (user_id, book_id, status, current_page,
                                           started_at, finished_at, added_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user_id, book_id, status, current_page,
                 fmt(started) if started else None,
                 fmt(finished) if finished else None,
                 fmt(user_added)),
            )

            if status == "Lu" and random.random() < 0.8:
                rating = random.choices([5, 4, 3, 2, 1], [4, 5, 3, 1, 1])[0]
                conn.execute(
                    "INSERT INTO reviews (user_id, book_id, rating, comment, created_at) VALUES (?, ?, ?, ?, ?)",
                    (user_id, book_id, rating, random.choice(COMMENTS[rating]),
                     fmt(finished + timedelta(days=1))),
                )

    conn.commit()

    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("users", "books", "user_books", "reviews")}
    conn.close()

    print("Base creee :", db.DB_PATH)
    print(", ".join(f"{n} {t}" for t, n in counts.items()))
    print("Utilisateur de test : test@example.com / test1234")


if __name__ == "__main__":
    main()

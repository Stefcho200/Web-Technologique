DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS user_books;
DROP TABLE IF EXISTS books;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);


CREATE TABLE books (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL,
    author     TEXT    NOT NULL,
    isbn       TEXT    UNIQUE,
    genre      TEXT    NOT NULL,
    pages      INTEGER NOT NULL CHECK (pages > 0),
    year       INTEGER,
    cover_url  TEXT,
    added_by   INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);


CREATE TABLE user_books (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    book_id      INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    status       TEXT    NOT NULL DEFAULT 'Je veux lire'
                 CHECK (status IN ('Je veux lire', 'En cours de lecture', 'Lu')),
    current_page INTEGER NOT NULL DEFAULT 0 CHECK (current_page >= 0),
    started_at   TEXT,
    finished_at  TEXT,
    added_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, book_id)
);

CREATE TABLE reviews (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    book_id    INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    rating     INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment    TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, book_id)
);


CREATE INDEX idx_books_genre  ON books(genre);
CREATE INDEX idx_user_books_user_status ON user_books(user_id, status);
CREATE INDEX idx_user_books_book ON user_books(book_id);
CREATE INDEX idx_reviews_book ON reviews(book_id);

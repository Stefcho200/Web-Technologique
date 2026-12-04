# Système de gestion de bibliothèque personnelle

Projet de Technologies Web - Université technique de Sofia

Étudiant : Stefan Mladenov Iliev (211323001)
Enseignant : Nicol Hristova

Application web Flask + SQLite pour cataloguer ses livres, suivre sa progression de lecture, écrire des critiques et recevoir des recommandations.

## Démarrage

Python 3.10 ou plus récent.

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS

pip install -r requirements.txt
python seed.py
python app.py
```

L'application est ensuite disponible sur http://localhost:5000

`python seed.py` recrée la base `library.db` à chaque lancement (les données existantes sont effacées).

## Utilisateur de test

- Email : `test@example.com`
- Mot de passe : `test1234`

Autres comptes créés par le seed : `marie.dupont@example.com` / `marie1234`, `lucas.martin@example.com` / `lucas1234`, `ana.petrova@example.com` / `ana12345`.

## Données

Les 54 livres du seed sont des livres réels. Leurs informations (ISBN, nombre de pages, couverture) viennent de l'API Open Library et sont enregistrées dans `books_data.json`, donc `seed.py` n'a pas besoin d'internet. Les couvertures sont chargées depuis covers.openlibrary.org à l'affichage.

## Structure

```
app.py              création de l'application, enregistrement des blueprints
db.py               connexion SQLite
models.py           requêtes SQL partagées entre les pages et l'API
openlibrary.py      recherche de livres dans Open Library (urllib)
schema.sql          tables et index
seed.py             données de test
books_data.json     livres récupérés depuis Open Library
routes/
    auth.py         inscription, connexion, déconnexion
    books.py        catalogue et progression de lecture
    reviews.py      critiques et notes
    dashboard.py    tableau de bord et recommandations
    api.py          API REST JSON
templates/          pages Jinja2
static/             style.css et main.js
```

## API

| Méthode | URL | Description |
| --- | --- | --- |
| GET | /api/books | Livres de l'utilisateur connecté (paramètres optionnels `q` et `status`) |
| GET | /api/books/<id> | Détails d'un livre |
| POST | /api/books | Ajout d'un livre |
| PUT | /api/books/<id> | Modification (infos du livre, `status`, `current_page`) |
| DELETE | /api/books/<id> | Suppression |
| GET | /api/stats | Statistiques de l'utilisateur |
| GET | /api/lookup?q= | Suggestions pour le formulaire d'ajout (catalogue + Open Library) |

Le formulaire d'ajout a un champ de recherche : en tapant un titre ou un auteur, le serveur cherche dans le catalogue puis dans Open Library, et un clic sur un résultat remplit le formulaire. Sans internet, seuls les résultats du catalogue s'affichent et le formulaire reste utilisable à la main.

L'API utilise la même session que le site : il faut être connecté, sinon elle répond 401.

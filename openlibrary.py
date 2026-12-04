"""Recherche de livres dans Open Library (https://openlibrary.org/dev/docs/api/search).

Utilise seulement urllib (bibliotheque standard), pas de dependance en plus.
"""
import json
import urllib.parse
import urllib.request

SEARCH_URL = "https://openlibrary.org/search.json"
FIELDS = "title,author_name,first_publish_year,number_of_pages_median,cover_i,isbn"
TIMEOUT = 8


class OpenLibraryError(Exception):
    pass


def pick_isbn(isbns):
    # une oeuvre a plusieurs editions : on prend un ISBN-13 si possible
    for i in isbns or []:
        if len(i) == 13 and i.startswith(("978", "979")):
            return i
    for i in isbns or []:
        if len(i) == 10:
            return i
    return None


def search(query, limit=8):
    params = urllib.parse.urlencode({"q": query, "limit": limit, "fields": FIELDS})
    request = urllib.request.Request(
        SEARCH_URL + "?" + params,
        headers={"User-Agent": "bibliotheque-personnelle/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = json.load(response)
    except (OSError, ValueError) as e:  # OSError couvre URLError, timeout, pas de reseau
        raise OpenLibraryError("Open Library ne répond pas.") from e

    results = []
    for doc in data.get("docs", []):
        if not doc.get("title"):
            continue
        results.append({
            "title": doc["title"][:200],
            "author": (doc.get("author_name") or [""])[0][:200],
            "isbn": pick_isbn(doc.get("isbn")),
            "pages": doc.get("number_of_pages_median"),
            "year": doc.get("first_publish_year"),
            "cover_url": (f"https://covers.openlibrary.org/b/id/{int(doc['cover_i'])}-M.jpg"
                          if doc.get("cover_i") else None),
            "genre": None,
        })
    return results

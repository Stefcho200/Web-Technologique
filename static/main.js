// Petites interactions côté client. Les formulaires marchent aussi sans JavaScript.

function sendJson(method, url, body) {
    return fetch(url, {
        method: method,
        headers: { "Content-Type": "application/json" },
        body: body ? JSON.stringify(body) : undefined
    }).then(function (response) {
        return response.json().then(function (data) {
            if (!response.ok) {
                throw new Error(data.error || "Erreur " + response.status);
            }
            return data;
        });
    });
}

// Mise à jour de la page actuelle sans recharger la page
var progressForm = document.getElementById("progress-form");
if (progressForm) {
    progressForm.addEventListener("submit", function (event) {
        event.preventDefault();
        var bookId = progressForm.dataset.bookId;
        var input = document.getElementById("current_page");
        var message = document.getElementById("progress-message");

        sendJson("PUT", "/api/books/" + bookId, { current_page: input.value })
            .then(function (book) {
                document.getElementById("progress-bar").style.width = book.progress + "%";
                document.getElementById("progress-text").textContent = book.progress + " %";
                message.textContent = "Enregistré.";
            })
            .catch(function (error) {
                message.textContent = error.message;
            });
    });
}

// Suppression avec confirmation
var deleteForm = document.getElementById("delete-form");
if (deleteForm) {
    deleteForm.addEventListener("submit", function (event) {
        event.preventDefault();
        if (!confirm("Retirer ce livre de votre bibliothèque ? Votre critique sera aussi supprimée.")) {
            return;
        }
        sendJson("DELETE", "/api/books/" + deleteForm.dataset.bookId)
            .then(function () {
                window.location.href = "/books/";
            })
            .catch(function (error) {
                alert(error.message);
            });
    });
}

// Recherche d'un livre (catalogue + Open Library) pour remplir le formulaire d'ajout
var lookupInput = document.getElementById("lookup-input");
if (lookupInput) {
    var lookupStatus = document.getElementById("lookup-status");
    var lookupResults = document.getElementById("lookup-results");
    var lookupTimer = null;
    var lookupCounter = 0;

    lookupInput.addEventListener("input", function () {
        clearTimeout(lookupTimer);
        var q = lookupInput.value.trim();
        if (q.length < 3) {
            lookupResults.innerHTML = "";
            lookupStatus.textContent = "";
            return;
        }
        // on attend que l'utilisateur arrete de taper avant d'envoyer la requete
        lookupTimer = setTimeout(function () { runLookup(q); }, 400);
    });

    // Entree dans le champ de recherche ne doit pas envoyer le formulaire
    lookupInput.addEventListener("keydown", function (event) {
        if (event.key === "Enter") {
            event.preventDefault();
        }
    });

    function runLookup(q) {
        var requestId = ++lookupCounter;
        lookupStatus.textContent = "Recherche...";
        fetch("/api/lookup?q=" + encodeURIComponent(q))
            .then(function (response) {
                return response.json().then(function (data) {
                    if (!response.ok) {
                        throw new Error(data.error || "Erreur " + response.status);
                    }
                    return data;
                });
            })
            .then(function (data) {
                // une reponse plus ancienne peut arriver apres une plus recente
                if (requestId !== lookupCounter) {
                    return;
                }
                showResults(data);
            })
            .catch(function (error) {
                if (requestId === lookupCounter) {
                    lookupStatus.textContent = error.message;
                }
            });
    }

    function showResults(data) {
        lookupResults.innerHTML = "";
        data.catalogue.forEach(function (book) {
            addResult(book, "déjà dans le catalogue");
        });
        data.openlibrary.forEach(function (book) {
            addResult(book, "Open Library");
        });

        var count = data.catalogue.length + data.openlibrary.length;
        var text = count ? count + " résultat(s), cliquez sur un livre pour remplir le formulaire." : "Aucun résultat.";
        if (data.openlibrary_error) {
            text += " " + data.openlibrary_error;
        }
        lookupStatus.textContent = text;
    }

    function addResult(book, source) {
        var li = document.createElement("li");
        var button = document.createElement("button");
        button.type = "button";
        button.className = "link";
        button.textContent = book.title + " - " + (book.author || "auteur inconnu") +
            (book.year ? " (" + book.year + ")" : "");
        var small = document.createElement("span");
        small.className = "muted";
        small.textContent = " " + source;

        button.addEventListener("click", function () {
            fillForm(book);
            lookupResults.innerHTML = "";
            lookupStatus.textContent = "Formulaire rempli. Vérifiez les champs avant d'enregistrer.";
        });

        li.appendChild(button);
        li.appendChild(small);
        lookupResults.appendChild(li);
    }

    function fillForm(book) {
        ["title", "author", "isbn", "pages", "year", "cover_url"].forEach(function (field) {
            var value = book[field];
            document.getElementById(field).value = (value === null || value === undefined) ? "" : value;
        });
        // Open Library ne donne pas de genre fiable : on garde celui deja saisi
        if (book.genre) {
            document.getElementById("genre").value = book.genre;
        }
        if (!book.genre) {
            document.getElementById("genre").focus();
        }
        var cover = document.getElementById("cover_url");
        cover.dispatchEvent(new Event("change"));
    }
}

// Aperçu de la couverture dans le formulaire d'ajout / modification
var coverInput = document.getElementById("cover_url");
var coverPreview = document.getElementById("cover-preview");
if (coverInput && coverPreview) {
    coverInput.addEventListener("change", function () {
        var url = coverInput.value.trim();
        if (url.indexOf("http://") === 0 || url.indexOf("https://") === 0) {
            coverPreview.src = url;
            coverPreview.hidden = false;
        } else {
            coverPreview.hidden = true;
        }
    });
    coverPreview.addEventListener("error", function () {
        coverPreview.hidden = true;
    });
}

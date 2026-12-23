# CinéMatch : sécurisation – plan d'implémentation

**Goal :** réaliser la conception validée.
**Architecture :** `site.py` ne garde que l'interface ; trois modules testables sans Streamlit portent la logique.
**Tech Stack :** Streamlit, pandas, requests, sqlite3 et hashlib (bibliothèque standard), pytest.
**Spec :** `docs/superpowers/specs/2026-12-23-securisation-design.md`

## Global Constraints
- `streamlit run "Projet 2/Site/site.py"` reste la commande de lancement ; textes en français.
- Aucun secret ni base de données dans Git ; aucun appel réseau dans les tests.

## Review Focus
- TMDB en panne pendant l'affichage d'une fiche : la page s'affiche avec les données locales.
- Film sans affiche ou sans date dans une réponse TMDB : la carte s'affiche quand même.
- Titre, résumé, pseudo ou avis contenant du HTML ou du Markdown : affiché tel quel.
- Titre et année identiques pour deux films : les deux sont sélectionnables.
- Pseudos ne différant que par la casse : un seul compte.

## Tâches (test, puis code, puis commit)
- [x] **1. `catalogue.py`** – `Film(tconst, titre, annee, resume, affiche)`, `Catalogue.film/rechercher/suggestions/voisins`, `etiquettes(films)`. Tests : `tests/test_catalogue.py`.
- [x] **2. `comptes.py`** – `Comptes.inscrire/connecter/ajouter/retirer/lister/noter/avis`, `ErreurCompte`. Tests : `tests/test_comptes.py`.
- [x] **3. `tmdb.py`** – `TMDB(cle).film/bande_annonce/a_l_affiche/decouvrir`, `ErreurTMDB`, `url_affiche`. Tests : `tests/test_tmdb.py`.
- [x] **4. `site.py`** – interface réécrite sur ces modules, page « Mes films ». Tests de bout en bout : `tests/test_site.py`.
- [x] **5. Projet** – `requirements.txt`, `.gitignore`, `.streamlit/`, README.

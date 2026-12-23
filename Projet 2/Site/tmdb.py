"""Accès à l'API TMDB, sans jamais laisser la clé apparaître dans une erreur."""

import re

import requests

_API = "https://api.themoviedb.org/3"
_DELAI = 5  # secondes


class ErreurTMDB(Exception):
    """Erreur dont le message peut être montré à l'utilisateur."""


def url_affiche(chemin, taille="w300"):
    """URL d'une affiche, ou None si le chemin est absent ou suspect."""
    if not chemin or not re.fullmatch(r"/[\w-]+\.\w+", chemin, re.ASCII):
        return None
    return f"https://image.tmdb.org/t/p/{taille}{chemin}"


class TMDB:
    def __init__(self, cle):
        self._cle = cle

    def _get(self, chemin, **params):
        if not self._cle:
            raise ErreurTMDB("La clé TMDB_API_KEY n'est pas configurée (voir le README).")
        erreur, corps = None, None
        try:
            reponse = requests.get(
                f"{_API}{chemin}",
                params={"api_key": self._cle, "language": "fr", **params},
                timeout=_DELAI,
            )
            if reponse.status_code == 401:
                erreur = "TMDB refuse la clé configurée."
            elif not reponse.ok:
                erreur = f"TMDB a répondu par une erreur ({reponse.status_code})."
            else:
                corps = reponse.json()
        except requests.exceptions.RequestException:
            erreur = "TMDB est injoignable pour le moment."
        if erreur is None and not isinstance(corps, dict):
            erreur = "TMDB a envoyé une réponse illisible."
        if erreur:
            # Levée hors du « except » : l'exception de requests contient l'URL, donc la clé.
            raise ErreurTMDB(erreur)
        return corps

    def film(self, tconst):
        """Fiche TMDB d'un film à partir de son identifiant IMDb, ou None."""
        if not re.fullmatch(r"tt\d+", tconst, re.ASCII):
            raise ValueError("Identifiant IMDb invalide")
        corps = self._get(f"/find/{tconst}", external_source="imdb_id")
        return next(iter(corps.get("movie_results") or []), None)

    def bande_annonce(self, id_tmdb):
        """URL YouTube de la bande-annonce, ou None."""
        for video in self._get(f"/movie/{int(id_tmdb)}/videos").get("results") or []:
            cle = video.get("key") or ""
            if (
                video.get("type") == "Trailer"
                and video.get("site") == "YouTube"
                and re.fullmatch(r"[\w-]{11}", cle, re.ASCII)
            ):
                return f"https://www.youtube.com/watch?v={cle}"
        return None

    def a_l_affiche(self):
        return self._get("/movie/now_playing", page=1, region="FR").get("results") or []

    def decouvrir(self, genre, annee_min, annee_max, duree_max, note_min):
        return (
            self._get(
                "/discover/movie",
                **{
                    "with_genres": genre,
                    "primary_release_date.gte": f"{annee_min}-01-01",
                    "primary_release_date.lte": f"{annee_max}-12-31",
                    "with_runtime.lte": duree_max,
                    "vote_average.gte": note_min,
                },
            ).get("results")
            or []
        )

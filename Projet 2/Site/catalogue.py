"""Catalogue local des films : recherche et recommandations précalculées."""

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from difflib import get_close_matches

import pandas as pd


@dataclass(frozen=True)
class Film:
    tconst: str
    titre: str
    annee: str
    resume: str
    affiche: str


def normaliser(texte):
    """Minuscules, sans accents ni ponctuation, espaces simples."""
    texte = unicodedata.normalize("NFKD", texte.casefold().replace("œ", "oe"))
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", " ", texte).strip()


class Catalogue:
    def __init__(self, df):
        self._films = [
            Film(*valeurs)
            for valeurs in zip(
                df["tconst"], df["titre_fr"], df["startYear"], df["overview"], df["poster_path"]
            )
        ]
        self._par_id = {film.tconst: film for film in self._films}
        self._voisins = dict(zip(df["tconst"], df["tconst_neighbors"]))
        self._titres = [normaliser(film.titre) for film in self._films]

    @classmethod
    def charger(cls, chemin):
        return cls(pd.read_parquet(chemin))

    def film(self, tconst):
        return self._par_id.get(tconst)

    def rechercher(self, texte, limite=20):
        """Films dont le titre contient tous les mots, les plus proches d'abord."""
        cherche = normaliser(texte)
        if not cherche:
            return []
        mots = cherche.split()
        trouves = []
        for film, titre in zip(self._films, self._titres):
            if titre == cherche:
                rang = 0
            elif titre.startswith(cherche):
                rang = 1
            elif cherche in titre:
                rang = 2
            elif all(mot in titre for mot in mots):
                rang = 3
            else:
                continue
            trouves.append((rang, len(titre), film))
        trouves.sort(key=lambda t: t[:2])
        return [film for _, _, film in trouves[:limite]]

    def suggestions(self, texte, limite=5):
        """Films au titre ressemblant, pour les fautes de frappe."""
        proches = get_close_matches(normaliser(texte), self._titres, n=limite, cutoff=0.7)
        gardes = set(proches)
        films = [f for f, titre in zip(self._films, self._titres) if titre in gardes]
        films.sort(key=lambda f: proches.index(normaliser(f.titre)))
        return films[:limite]

    def voisins(self, tconst):
        """Films recommandés ; ceux qui manquent dans la base sont ignorés."""
        ids = self._voisins.get(tconst, ())
        return [self._par_id[i] for i in ids if i in self._par_id]


def etiquettes(films):
    """Associe à chaque identifiant un libellé « Titre (année) » unique."""
    libelles = {f.tconst: f"{f.titre} ({f.annee})" for f in films}
    occurrences = Counter(libelles.values())
    return {
        tconst: libelle if occurrences[libelle] == 1 else f"{libelle} – {tconst}"
        for tconst, libelle in libelles.items()
    }

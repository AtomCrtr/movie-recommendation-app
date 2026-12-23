import pytest
from catalogue import Catalogue, etiquettes


@pytest.fixture
def catalogue(films):
    return Catalogue(films)


def ids(films):
    return [f.tconst for f in films]


def test_homonymes_tous_trouves(catalogue):
    assert ids(catalogue.rechercher("l'enfer")) == ["tt1", "tt2"]


@pytest.mark.parametrize("texte", ["amelie", "  FORET amelie ", "Amélie et la Forêt", "L’Enfer"])
def test_recherche_souple(catalogue, texte):
    assert catalogue.rechercher(texte)


@pytest.mark.parametrize("texte", ["", "   ", "'", "(", "zzz"])
def test_recherche_sans_resultat(catalogue, texte):
    assert catalogue.rechercher(texte) == []


def test_titre_exact_en_premier_et_limite(films):
    from conftest import ligne
    import pandas as pd

    df = pd.DataFrame([ligne(f"tt{i}", f"Le Bal {i}") for i in range(30)] + [ligne("tt99", "Bal")])
    trouves = Catalogue(df).rechercher("bal", limite=20)
    assert trouves[0].tconst == "tt99" and len(trouves) == 20


def test_suggestions(catalogue):
    assert "tt3" in ids(catalogue.suggestions("amelie et la foret2"))
    assert catalogue.suggestions("") == []


def test_voisins_absents_ignores(catalogue):
    assert ids(catalogue.voisins("tt1")) == ["tt2", "tt5"]
    assert catalogue.voisins("tt3") == []
    assert catalogue.voisins("inconnu") == []


def test_film_inconnu(catalogue):
    assert catalogue.film("tt12345") is None
    assert catalogue.film("tt3").titre == "Amélie et la Forêt"


def test_etiquettes_uniques(catalogue):
    e = etiquettes(catalogue.rechercher("double") + catalogue.rechercher("enfer"))
    assert e["tt1"] == "L'Enfer (1911)"
    assert e["tt4"] != e["tt5"]


def test_vraies_donnees():
    from conftest import SITE

    c = Catalogue.charger(SITE / "df_complet_060125.parquet")
    film = c.rechercher("Le diamant noir")[0]  # un voisin absent : plantait avant
    assert 0 < len(c.voisins(film.tconst)) < 5
    assert len([f for f in c.rechercher("l'enfer") if f.titre.lower() == "l'enfer"]) == 4

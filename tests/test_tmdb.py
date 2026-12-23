import pytest
import requests
import tmdb
from tmdb import TMDB, ErreurTMDB, url_affiche

CLE = "cle-ultra-secrete"


class Reponse:
    def __init__(self, corps, statut=200):
        self.corps, self.status_code = corps, statut
        self.ok = statut < 400

    def json(self):
        if self.corps is None:
            raise requests.exceptions.JSONDecodeError("x", "", 0)
        return self.corps


@pytest.fixture
def reseau(monkeypatch):
    etat = {"rep": Reponse({}), "appels": []}

    def get(url, **kw):
        etat["appels"].append((url, kw))
        if isinstance(etat["rep"], Exception):
            raise etat["rep"]
        return etat["rep"]

    monkeypatch.setattr(tmdb.requests, "get", get)
    return etat


@pytest.mark.parametrize("rep", [
    requests.exceptions.ConnectionError(f"/3/x?api_key={CLE}"),
    requests.exceptions.Timeout(f"/3/x?api_key={CLE}"),
    Reponse({}, 401), Reponse({}, 500), Reponse(None), Reponse([]),
])
def test_erreurs_sans_cle(reseau, rep):
    reseau["rep"] = rep
    with pytest.raises(ErreurTMDB) as e:
        TMDB(CLE).a_l_affiche()
    # Ni dans le message, ni dans l'exception d'origine (affichée dans les traces).
    assert CLE not in str(e.value)
    assert e.value.__cause__ is None and e.value.__context__ is None


def test_cle_absente(reseau):
    with pytest.raises(ErreurTMDB, match="TMDB_API_KEY"):
        TMDB("").a_l_affiche()
    assert reseau["appels"] == []


def test_delai_maximal(reseau):
    TMDB(CLE).a_l_affiche()
    assert reseau["appels"][0][1]["timeout"]


def test_film(reseau):
    reseau["rep"] = Reponse({"movie_results": [{"id": 7, "overview": "Résumé"}]})
    assert TMDB(CLE).film("tt1")["id"] == 7
    reseau["rep"] = Reponse({"movie_results": []})
    assert TMDB(CLE).film("tt1") is None


def test_identifiant_invalide(reseau):
    with pytest.raises(ValueError):
        TMDB(CLE).film("../movie/1")


def test_bande_annonce(reseau):
    reseau["rep"] = Reponse({"results": [
        {"type": "Clip", "site": "YouTube", "key": "aaaaaaaaaaa"},
        {"type": "Trailer", "site": "Vimeo", "key": "123"},
        {"type": "Trailer", "site": "YouTube", "key": "x&y"},
        {"type": "Trailer", "site": "YouTube", "key": "abc-DEF_123"},
    ]})
    assert TMDB(CLE).bande_annonce(7) == "https://www.youtube.com/watch?v=abc-DEF_123"
    reseau["rep"] = Reponse({"results": []})
    assert TMDB(CLE).bande_annonce(7) is None


def test_decouvrir_filtre_cote_tmdb(reseau):
    TMDB(CLE).decouvrir(28, 1990, 2020, 120, 7)
    p = reseau["appels"][0][1]["params"]
    assert (p["with_genres"], p["vote_average.gte"], p["with_runtime.lte"]) == (28, 7, 120)
    assert p["primary_release_date.gte"] == "1990-01-01"
    assert p["primary_release_date.lte"] == "2020-12-31"


def test_url_affiche():
    assert url_affiche("/a-B_1.jpg") == "https://image.tmdb.org/t/p/w300/a-B_1.jpg"
    for mauvais in (None, "", "/a.jpg' onerror='x", "//evil.com/a.jpg", "/../a.jpg"):
        assert url_affiche(mauvais) is None

"""Tests de bout en bout : la vraie page, avec un faux TMDB."""

import re

import pytest
import requests
import streamlit as st
import tmdb
from conftest import SITE
from streamlit.testing.v1 import AppTest

CLE = "cle-ultra-secrete"
MDP = "motdepasse1"
PIEGE = "<img src=x onerror=alert(1)> ![x](http://mechant.example/p.png)"


class Reponse:
    ok, status_code = True, 200

    def __init__(self, corps):
        self.corps = corps

    def json(self):
        return self.corps


@pytest.fixture
def reseau(monkeypatch, tmp_path):
    monkeypatch.setenv("TMDB_API_KEY", CLE)
    monkeypatch.setenv("CINEMATCH_DB", str(tmp_path / "c.db"))
    st.cache_data.clear()
    st.cache_resource.clear()
    etat = {"panne": False, "connu": True, "films": []}

    def get(url, **kw):
        if etat["panne"]:
            raise requests.exceptions.ConnectionError(f"{url}?api_key={CLE}")
        if "/find/" in url:
            tconst = url.rsplit("/", 1)[1]
            fiche = {"id": 1, "overview": f"Fiche {tconst}"}
            return Reponse({"movie_results": [fiche] if etat["connu"] else []})
        if "/videos" in url:
            return Reponse({"results": []})
        return Reponse({"results": etat["films"]})

    monkeypatch.setattr(tmdb.requests, "get", get)
    return etat


@pytest.fixture(autouse=True)
def cookies(monkeypatch):
    """Cookies envoyés par le navigateur à l'ouverture de la page."""
    envoyes = {}
    monkeypatch.setattr(type(st.context), "cookies", property(lambda _: envoyes))
    return envoyes


def ouvrir():
    return AppTest.from_file(str(SITE / "site.py"), default_timeout=60).run()


def bouton(at, texte):
    return next(b for b in at.button if b.label == texte)


def connecter(at, nom="bob", mdp=MDP):
    at.text_input(key="login_username").set_value(nom)
    at.text_input(key="login_password").set_value(mdp)
    return bouton(at, "Se connecter").click().run()


def nouveau(nom="bob"):
    at = ouvrir()
    at.sidebar.radio[0].set_value("Inscription").run()
    at.text_input(key="signup_username").set_value(nom)
    at.text_input(key="signup_password").set_value(MDP)
    bouton(at, "Créer un compte").click().run()
    at.sidebar.radio[0].set_value("Connexion").run()
    return connecter(at, nom)


def aller(at, page):
    return at.sidebar.selectbox[0].set_value(page).run()


def chercher(at, titre):
    return at.main.text_input[0].set_value(titre).run()


def html(at):
    return [e.proto.body for e in at.get("html")]


def tout(at):
    elements = [*at.markdown, *at.error, *at.info, *at.warning, *at.text, *at.title]
    return " ".join([e.value for e in elements] + html(at))


def test_rien_sans_connexion(reseau):
    at = ouvrir()
    assert not at.exception and not at.main.text_input
    aller(at, "Mes films")
    assert not at.exception and not at.main.tabs


def test_compte_conserve_dans_une_autre_session(reseau):
    nouveau()
    at = connecter(ouvrir())
    assert "Bonjour, bob" in tout(at)
    assert at.session_state["utilisateur"].nom == "bob"


def test_deconnexion(reseau):
    at = nouveau()
    bouton(at, "Se déconnecter").click().run()
    assert "utilisateur" not in at.session_state and not at.main.text_input


def test_chaque_recommandation_a_son_resume(reseau):
    at = chercher(nouveau(), "L'Enfer")
    assert not at.exception
    cartes = html(at)
    assert len(cartes) == 5 and len({c[c.index("Fiche tt"):][:15] for c in cartes}) == 5


def test_voisin_absent(reseau):
    at = chercher(nouveau(), "Le diamant noir")
    assert not at.exception and html(at)


@pytest.mark.parametrize("champ,valeur", [("connu", False), ("panne", True)])
def test_fiche_sans_tmdb(reseau, champ, valeur):
    reseau[champ] = valeur
    at = chercher(nouveau(), "L'Enfer")
    assert not at.exception
    assert "Dante" in tout(at) and CLE not in tout(at)
    for page in ("À l'affiche", "Quizz de Recommandation"):
        aller(at, page)
        if page.startswith("Quizz"):
            bouton(at, "Trouver des films").click().run()
        assert not at.exception and CLE not in tout(at)


def test_sans_cle(reseau, monkeypatch):
    monkeypatch.delenv("TMDB_API_KEY")
    at = aller(nouveau(), "À l'affiche")
    assert not at.exception and "TMDB_API_KEY" in at.error[0].value


def test_choix_entre_homonymes(reseau):
    at = chercher(nouveau(), "L'Enfer")
    choix = at.main.selectbox[0]
    assert "L'enfer (1994)" in choix.options
    choix.set_value("tt0109731").run()
    assert not at.exception and "1994" in tout(at)


@pytest.mark.parametrize("texte", ["intouchabels", "zzzzqqqq", "(", PIEGE])
def test_recherche_ratee(reseau, texte):
    assert not chercher(nouveau(), texte).exception


def test_favoris_et_page_mes_films(reseau):
    at = chercher(nouveau(), "L'Enfer")
    bouton(at, "🌟 Ajouter aux Favoris").click().run()
    assert bouton(at, "Retirer des Favoris")
    at = aller(connecter(ouvrir()), "Mes films")
    assert len(html(at)) == 1 and "L&#x27;Enfer" in html(at)[0]
    bouton(at, "Retirer").click().run()
    assert not at.exception and html(at) == []


def test_avis_partage_et_inoffensif(reseau):
    at = chercher(nouveau("eve"), "L'Enfer")
    at.main.text_area[0].set_value(PIEGE)
    bouton(at, "Soumettre votre avis").click().run()
    at = chercher(nouveau("bob"), "L'Enfer")
    assert [t.value for t in at.text] == [PIEGE]  # st.text : ni HTML ni Markdown
    assert not any("mechant" in m.value for m in at.markdown)


def test_reponses_tmdb_incompletes_ou_piegees(reseau):
    reseau["films"] = [
        {"title": PIEGE, "overview": PIEGE, "poster_path": "/a.jpg' onerror='x"},
        {"title": None, "overview": None, "poster_path": None, "release_date": None, "vote_average": None},
    ]
    at = aller(nouveau(), "À l'affiche")
    assert not at.exception and len(html(at)) == 2
    assert "<img" not in "".join(html(at))
    aller(at, "Quizz de Recommandation")
    bouton(at, "Trouver des films").click().run()
    assert not at.exception
    assert not any("![x](" in m.value for m in at.markdown)


def supprimer(at, mdp):
    at.text_input(key="suppression_password").set_value(mdp)
    return bouton(at, "Supprimer définitivement").click().run()


def test_suppression_de_compte(reseau):
    at = supprimer(nouveau(), "mauvais-mdp")
    assert at.error and "utilisateur" in at.session_state
    supprimer(at, MDP)
    assert not at.exception and "utilisateur" not in at.session_state
    assert "supprimé" in at.success[0].value and not at.main.text_input
    assert connecter(ouvrir()).error


def test_compte_supprime_depuis_un_autre_onglet(reseau):
    onglet = chercher(nouveau(), "L'Enfer")
    supprimer(connecter(ouvrir()), MDP)
    bouton(onglet, "🌟 Ajouter aux Favoris").click().run()
    assert not onglet.exception and "utilisateur" not in onglet.session_state


def jeton_pose(at):
    return re.search(r"cinematch_session=([\w-]*);", " ".join(html(at))).group(1)


def rester_connecte():
    at = nouveau()
    bouton(at, "Se déconnecter").click().run()
    at.checkbox(key="login_rester").check()
    return connecter(at)


def test_pas_de_cookie_sans_accord(reseau, cookies):
    assert html(nouveau()) == []


def test_rester_connecte_apres_rechargement(reseau, cookies):
    cookies["cinematch_session"] = jeton_pose(rester_connecte())
    at = ouvrir()
    assert not at.exception and at.session_state["utilisateur"].nom == "bob"

    bouton(at, "Se déconnecter").click().run()
    assert "utilisateur" not in at.session_state
    assert jeton_pose(at) == "" and "Max-Age=0" in html(at)[0]
    assert "utilisateur" not in ouvrir().session_state  # même si l'ancien cookie revient


def test_suppression_efface_le_cookie(reseau, cookies):
    at = supprimer(rester_connecte(), MDP)
    assert jeton_pose(at) == ""


def test_cookie_falsifie(reseau, cookies):
    cookies["cinematch_session"] = "'; alert(1); '"
    at = ouvrir()
    assert not at.exception and "utilisateur" not in at.session_state and html(at) == []


def invite():
    return bouton(ouvrir(), "🍿 Essayer sans compte").click().run()


def test_invite_recherche_et_recommandations(reseau):
    at = chercher(invite(), "L'Enfer")
    assert not at.exception and len(html(at)) == 5
    assert "utilisateur" not in at.session_state


def test_invite_sans_favoris_ni_avis(reseau):
    at = chercher(nouveau("eve"), "L'Enfer")
    at.main.text_area[0].set_value("avis-pour-les-membres")
    bouton(at, "Soumettre votre avis").click().run()

    at = chercher(invite(), "L'Enfer")
    assert "avis-pour-les-membres" not in tout(at) and not at.main.text_area
    assert not any("Ajouter" in b.label or "avis" in b.label for b in at.button)
    aller(at, "Mes films")
    assert not at.exception and "compte" in at.main.info[0].value and html(at) == []


def test_invite_affiche_et_quiz(reseau):
    reseau["films"] = [{"title": "Film du jour", "release_date": "2026-12-01"}]
    at = aller(invite(), "À l'affiche")
    assert not at.exception and "Film du jour" in tout(at)
    aller(at, "Quizz de Recommandation")
    bouton(at, "Trouver des films").click().run()
    assert not at.exception and "Film du jour" in tout(at)


def test_invite_peut_se_connecter_puis_se_deconnecter(reseau):
    nouveau()
    at = connecter(chercher(invite(), "L'Enfer"))
    assert at.session_state["utilisateur"].nom == "bob"
    assert at.main.text_input[0].value == "L'Enfer" and bouton(at, "🌟 Ajouter aux Favoris")
    bouton(at, "Se déconnecter").click().run()
    assert not at.main.text_input and bouton(at, "🍿 Essayer sans compte")

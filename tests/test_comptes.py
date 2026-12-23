import sqlite3

import pytest
from comptes import ECHECS_MAX, Comptes, ErreurCompte

MDP = "motdepasse1"


@pytest.fixture
def horloge():
    return [1000.0]


@pytest.fixture
def comptes(tmp_path, horloge):
    return Comptes(tmp_path / "d" / "c.db", maintenant=lambda: horloge[0])


def test_inscription_persiste(comptes, tmp_path):
    u = comptes.inscrire("Zoé", MDP)
    assert Comptes(tmp_path / "d" / "c.db").connecter("Zoé", MDP) == u


@pytest.mark.parametrize("nom,mdp", [
    ("", MDP), ("ab", MDP), ("a" * 31, MDP), ("a\nbc", MDP), ("<b>x</b>", MDP),
    ("bob", ""), ("bob", "court12"), ("bob", "x" * 129), ("bob", " " * 10),
])
def test_inscription_refusee(comptes, nom, mdp):
    with pytest.raises(ErreurCompte):
        comptes.inscrire(nom, mdp)


def test_pseudo_unique_sans_casse(comptes):
    comptes.inscrire("Émile", MDP)
    with pytest.raises(ErreurCompte):
        comptes.inscrire(" émile ", MDP)
    assert comptes.connecter("ÉMILE", MDP).nom == "Émile"


def test_mot_de_passe_ni_en_clair_ni_identique(comptes, tmp_path):
    comptes.inscrire("bob", MDP)
    comptes.inscrire("eve", MDP)
    with sqlite3.connect(tmp_path / "d" / "c.db") as c:
        empreintes = [r[0] for r in c.execute("SELECT empreinte FROM utilisateurs")]
    assert len(set(empreintes)) == 2
    assert MDP.encode() not in (tmp_path / "d" / "c.db").read_bytes()


def test_base_lisible_par_le_seul_proprietaire(comptes, tmp_path):
    assert (tmp_path / "d" / "c.db").stat().st_mode & 0o077 == 0


def message(comptes, nom, mdp):
    with pytest.raises(ErreurCompte) as e:
        comptes.connecter(nom, mdp)
    return str(e.value)


def test_meme_message_compte_inconnu(comptes):
    comptes.inscrire("bob", MDP)
    for _ in range(ECHECS_MAX + 1):
        assert message(comptes, "bob", "mauvais-mdp") == message(comptes, "inconnu", "mauvais-mdp")


def test_blocage_temporaire(comptes, horloge):
    comptes.inscrire("bob", MDP)
    for _ in range(ECHECS_MAX):
        message(comptes, "BOB", "mauvais-mdp")
    assert "15 minutes" in message(comptes, "bob", MDP)
    horloge[0] += 14 * 60
    message(comptes, "bob", MDP)  # ne prolonge pas le blocage
    horloge[0] += 61
    assert comptes.connecter("bob", MDP).nom == "bob"


def test_succes_remet_le_compteur_a_zero(comptes):
    comptes.inscrire("bob", MDP)
    for _ in range(3):
        for _ in range(ECHECS_MAX - 1):
            message(comptes, "bob", "mauvais-mdp")
        comptes.connecter("bob", MDP)


def test_listes_separees(comptes):
    a, b = comptes.inscrire("bob", MDP), comptes.inscrire("eve", MDP)
    comptes.ajouter(a.id, "favori", "tt1")
    comptes.ajouter(a.id, "favori", "tt1")
    comptes.ajouter(a.id, "envie", "tt2")
    assert comptes.lister(a.id, "favori") == ["tt1"]
    assert comptes.lister(a.id, "envie") == ["tt2"]
    assert comptes.lister(b.id, "favori") == []
    comptes.retirer(b.id, "favori", "tt1")
    assert comptes.lister(a.id, "favori") == ["tt1"]
    comptes.retirer(a.id, "favori", "tt1")
    assert comptes.lister(a.id, "favori") == []


def test_avis_un_par_personne(comptes):
    a, b = comptes.inscrire("bob", MDP), comptes.inscrire("eve", MDP)
    comptes.noter(a.id, "tt1", 3, "bof")
    comptes.noter(a.id, "tt1", 8, " finalement bien ")
    comptes.noter(b.id, "tt1", 5, "")
    assert {(v.nom, v.note, v.texte) for v in comptes.avis("tt1")} == {
        ("bob", 8, "finalement bien"), ("eve", 5, "")}
    assert comptes.avis("tt2") == []


@pytest.mark.parametrize("note,texte", [(11, ""), (-1, ""), (5, "x" * 1001)])
def test_avis_invalide(comptes, note, texte):
    a = comptes.inscrire("bob", MDP)
    with pytest.raises(ErreurCompte):
        comptes.noter(a.id, "tt1", note, texte)


def test_suppression_efface_tout(comptes, tmp_path):
    a, b = comptes.inscrire("bob", MDP), comptes.inscrire("eve", MDP)
    for u in (a, b):
        comptes.ajouter(u.id, "favori", "tt1")
        comptes.noter(u.id, "tt1", 5, f"avis-secret-de-{u.nom}")
    comptes.supprimer(a, MDP)
    assert not comptes.existe(a) and comptes.existe(b)
    assert comptes.lister(a.id, "favori") == [] and comptes.lister(b.id, "favori") == ["tt1"]
    assert [v.nom for v in comptes.avis("tt1")] == ["eve"]
    assert b"avis-secret-de-bob" not in (tmp_path / "d" / "c.db").read_bytes()
    message(comptes, "bob", MDP)


def test_suppression_exige_le_mot_de_passe(comptes):
    a = comptes.inscrire("bob", MDP)
    for _ in range(ECHECS_MAX):
        with pytest.raises(ErreurCompte, match="^Mot de passe incorrect"):
            comptes.supprimer(a, "mauvais-mdp")
    with pytest.raises(ErreurCompte, match="15 minutes"):
        comptes.supprimer(a, MDP)
    assert comptes.existe(a)


def test_ancienne_session_sans_acces_au_nouveau_compte(comptes):
    ancien = comptes.inscrire("bob", MDP)
    comptes.supprimer(ancien, MDP)
    nouveau = comptes.inscrire("bob", "autre-mot-de-passe")
    assert nouveau.id != ancien.id and not comptes.existe(ancien)
    comptes.ajouter(ancien.id, "favori", "tt1")  # sans effet, sans erreur
    comptes.noter(ancien.id, "tt1", 5, "")
    assert comptes.lister(nouveau.id, "favori") == [] and comptes.avis("tt1") == []


def test_session_retrouvee_puis_fermee(comptes, tmp_path, horloge):
    a = comptes.inscrire("bob", MDP)
    jeton, autre = comptes.ouvrir_session(a), comptes.ouvrir_session(a)
    assert jeton != autre and len(jeton) >= 43
    relance = Comptes(tmp_path / "d" / "c.db", maintenant=lambda: horloge[0])
    assert relance.retrouver_session(jeton) == a
    assert jeton.encode() not in (tmp_path / "d" / "c.db").read_bytes()
    comptes.fermer_session(jeton)
    assert comptes.retrouver_session(jeton) is None
    assert comptes.retrouver_session(autre) == a


@pytest.mark.parametrize("jeton", ["", "inconnu", "é" * 10, "x" * 100_000])
def test_session_inconnue(comptes, jeton):
    assert comptes.retrouver_session(jeton) is None
    comptes.fermer_session(jeton)


def test_session_expire(comptes, horloge):
    jeton = comptes.ouvrir_session(comptes.inscrire("bob", MDP))
    horloge[0] += 30 * 86400 - 1
    assert comptes.retrouver_session(jeton)
    horloge[0] += 1
    assert comptes.retrouver_session(jeton) is None


def test_suppression_ferme_les_sessions(comptes):
    a = comptes.inscrire("bob", MDP)
    jeton = comptes.ouvrir_session(a)
    comptes.supprimer(a, MDP)
    assert comptes.retrouver_session(jeton) is None

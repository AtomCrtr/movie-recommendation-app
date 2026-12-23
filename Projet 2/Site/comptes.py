"""Comptes, favoris, liste d'envies et avis, conservés dans une base SQLite."""

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
import unicodedata
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

MDP_MIN, MDP_MAX = 8, 128
AVIS_MAX = 1000
ECHECS_MAX = 5
BLOCAGE_SECONDES = 15 * 60
SESSION_SECONDES = 30 * 24 * 3600

_SCHEMA = """
CREATE TABLE IF NOT EXISTS utilisateurs (
    id INTEGER PRIMARY KEY,
    cle TEXT NOT NULL UNIQUE,
    nom TEXT NOT NULL,
    sel BLOB NOT NULL,
    empreinte BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS echecs (
    cle TEXT PRIMARY KEY,
    nombre INTEGER NOT NULL,
    expire REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    empreinte BLOB PRIMARY KEY,
    utilisateur INTEGER NOT NULL REFERENCES utilisateurs(id) ON DELETE CASCADE,
    expire REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS listes (
    utilisateur INTEGER NOT NULL REFERENCES utilisateurs(id) ON DELETE CASCADE,
    liste TEXT NOT NULL CHECK (liste IN ('favori', 'envie')),
    tconst TEXT NOT NULL,
    PRIMARY KEY (utilisateur, liste, tconst)
);
CREATE TABLE IF NOT EXISTS avis (
    utilisateur INTEGER NOT NULL REFERENCES utilisateurs(id) ON DELETE CASCADE,
    tconst TEXT NOT NULL,
    note INTEGER NOT NULL CHECK (note BETWEEN 0 AND 10),
    texte TEXT NOT NULL,
    PRIMARY KEY (utilisateur, tconst)
);
"""


class ErreurCompte(Exception):
    """Refus à afficher tel quel à l'utilisateur."""


@dataclass(frozen=True)
class Utilisateur:
    id: int
    nom: str


@dataclass(frozen=True)
class Avis:
    nom: str
    note: int
    texte: str


def _nom_propre(nom):
    return unicodedata.normalize("NFKC", nom).strip()


def _empreinte(mot_de_passe, sel):
    # Tronqué à la longueur maximale : un texte géant ne doit rien coûter de plus.
    texte = unicodedata.normalize("NFKC", mot_de_passe[: MDP_MAX + 1])
    return hashlib.scrypt(texte.encode("utf-8", "replace"), salt=sel, n=2**14, r=8, p=5)


def _empreinte_jeton(jeton):
    # Un hachage simple suffit : le jeton est aléatoire, donc impossible à deviner.
    return hashlib.sha256(jeton.encode("utf-8", "replace")).digest()


class Comptes:
    def __init__(self, chemin, maintenant=time.time):
        self._chemin = Path(chemin)
        self._maintenant = maintenant
        self._sel_factice = secrets.token_bytes(16)
        self._chemin.parent.mkdir(parents=True, exist_ok=True)
        # Créé avant SQLite pour que seul le propriétaire puisse le lire.
        os.close(os.open(self._chemin, os.O_CREAT | os.O_RDWR, 0o600))
        with self._base() as base:
            base.executescript(_SCHEMA)

    @contextmanager
    def _base(self):
        base = sqlite3.connect(self._chemin, timeout=10)
        try:
            base.execute("PRAGMA foreign_keys = ON")
            # Les données supprimées sont aussi effacées du fichier.
            base.execute("PRAGMA secure_delete = ON")
            with base:
                yield base
        finally:
            base.close()

    # --- Connexion ---

    def inscrire(self, nom, mot_de_passe):
        nom = _nom_propre(nom)
        if not re.fullmatch(r"[\w .-]{3,30}", nom):
            raise ErreurCompte(
                "Le nom d'utilisateur doit contenir 3 à 30 caractères : "
                "lettres, chiffres, espaces, points ou tirets."
            )
        if not MDP_MIN <= len(mot_de_passe) <= MDP_MAX or not mot_de_passe.strip():
            raise ErreurCompte(
                f"Le mot de passe doit contenir de {MDP_MIN} à {MDP_MAX} caractères."
            )
        sel = secrets.token_bytes(16)
        empreinte = _empreinte(mot_de_passe, sel)
        # Aléatoire : SQLite réattribuerait sinon le numéro d'un compte supprimé, et une
        # session restée ouverte sur l'ancien compte accéderait au nouveau.
        ident = secrets.randbits(62)
        try:
            with self._base() as base:
                base.execute(
                    "INSERT INTO utilisateurs (id, cle, nom, sel, empreinte) VALUES (?, ?, ?, ?, ?)",
                    (ident, nom.casefold(), nom, sel, empreinte),
                )
                return Utilisateur(ident, nom)
        except sqlite3.IntegrityError:
            raise ErreurCompte("Ce nom d'utilisateur existe déjà.") from None

    def connecter(self, nom, mot_de_passe):
        return self._verifier(nom, mot_de_passe, "Nom d'utilisateur ou mot de passe incorrect.")

    def _verifier(self, nom, mot_de_passe, refus):
        cle = _nom_propre(nom[:200]).casefold()
        self._reserver_essai(cle)
        with self._base() as base:
            ligne = base.execute(
                "SELECT id, nom, sel, empreinte FROM utilisateurs WHERE cle = ?", (cle,)
            ).fetchone()
        # Même calcul si le compte n'existe pas, pour ne pas le révéler par la durée.
        ident, nom_affiche, sel, attendue = ligne or (None, "", self._sel_factice, b"")
        if not hmac.compare_digest(_empreinte(mot_de_passe, sel), attendue):
            raise ErreurCompte(refus)
        with self._base() as base:
            base.execute("DELETE FROM echecs WHERE cle = ?", (cle,))
        return Utilisateur(ident, nom_affiche)

    def existe(self, utilisateur):
        with self._base() as base:
            requete = "SELECT 1 FROM utilisateurs WHERE id = ?"
            return base.execute(requete, (utilisateur.id,)).fetchone() is not None

    def supprimer(self, utilisateur, mot_de_passe):
        """Efface le compte, ses listes et ses avis, après vérification du mot de passe."""
        verifie = self._verifier(utilisateur.nom, mot_de_passe, "Mot de passe incorrect.")
        if verifie.id != utilisateur.id:
            raise ErreurCompte("Ce compte n'existe plus.")
        with self._base() as base:
            # Les sessions, listes et avis suivent (ON DELETE CASCADE).
            base.execute("DELETE FROM utilisateurs WHERE id = ?", (utilisateur.id,))

    def _reserver_essai(self, cle):
        """Compte l'essai avant de vérifier le mot de passe.

        Ainsi, des essais simultanés ne peuvent pas dépasser la limite.
        """
        maintenant = self._maintenant()
        with self._base() as base:
            base.execute("BEGIN IMMEDIATE")
            base.execute("DELETE FROM echecs WHERE expire <= ?", (maintenant,))
            ligne = base.execute("SELECT nombre FROM echecs WHERE cle = ?", (cle,)).fetchone()
            if ligne and ligne[0] >= ECHECS_MAX:
                raise ErreurCompte("Trop de tentatives. Réessayez dans 15 minutes.")
            base.execute(
                "INSERT INTO echecs (cle, nombre, expire) VALUES (?, 1, ?) "
                "ON CONFLICT (cle) DO UPDATE SET nombre = nombre + 1, expire = excluded.expire",
                (cle, maintenant + BLOCAGE_SECONDES),
            )

    # --- Sessions « Rester connecté » ---

    def ouvrir_session(self, utilisateur):
        """Renvoie un jeton secret ; seule son empreinte est conservée."""
        jeton = secrets.token_urlsafe(32)
        maintenant = self._maintenant()
        with self._base() as base:
            base.execute("DELETE FROM sessions WHERE expire <= ?", (maintenant,))
            base.execute(
                "INSERT INTO sessions SELECT ?, id, ? FROM utilisateurs WHERE id = ?",
                (_empreinte_jeton(jeton), maintenant + SESSION_SECONDES, utilisateur.id),
            )
        return jeton

    def retrouver_session(self, jeton):
        """Utilisateur associé au jeton, ou None s'il est inconnu, expiré ou fermé."""
        with self._base() as base:
            ligne = base.execute(
                "SELECT u.id, u.nom FROM sessions s JOIN utilisateurs u ON u.id = s.utilisateur "
                "WHERE s.empreinte = ? AND s.expire > ?",
                (_empreinte_jeton(jeton), self._maintenant()),
            ).fetchone()
        return Utilisateur(*ligne) if ligne else None

    def fermer_session(self, jeton):
        with self._base() as base:
            base.execute("DELETE FROM sessions WHERE empreinte = ?", (_empreinte_jeton(jeton),))

    # --- Favoris (« favori ») et liste d'envies (« envie ») ---
    # « SELECT ... FROM utilisateurs » : sans effet si le compte vient d'être supprimé.

    def ajouter(self, utilisateur, liste, tconst):
        with self._base() as base:
            base.execute(
                "INSERT INTO listes SELECT id, ?, ? FROM utilisateurs WHERE id = ? "
                "ON CONFLICT DO NOTHING",
                (liste, tconst, utilisateur),
            )

    def retirer(self, utilisateur, liste, tconst):
        with self._base() as base:
            base.execute(
                "DELETE FROM listes WHERE utilisateur = ? AND liste = ? AND tconst = ?",
                (utilisateur, liste, tconst),
            )

    def lister(self, utilisateur, liste):
        with self._base() as base:
            lignes = base.execute(
                "SELECT tconst FROM listes WHERE utilisateur = ? AND liste = ? ORDER BY rowid",
                (utilisateur, liste),
            )
            return [ligne[0] for ligne in lignes]

    # --- Avis ---

    def noter(self, utilisateur, tconst, note, texte):
        """Enregistre l'avis, ou remplace celui que la personne avait déjà donné."""
        texte = texte.strip()
        if not 0 <= note <= 10:
            raise ErreurCompte("La note doit être comprise entre 0 et 10.")
        if len(texte) > AVIS_MAX:
            raise ErreurCompte(f"Votre avis ne peut pas dépasser {AVIS_MAX} caractères.")
        with self._base() as base:
            base.execute(
                "INSERT INTO avis SELECT id, ?, ?, ? FROM utilisateurs WHERE id = ? "
                "ON CONFLICT (utilisateur, tconst) "
                "DO UPDATE SET note = excluded.note, texte = excluded.texte",
                (tconst, note, texte, utilisateur),
            )

    def avis(self, tconst):
        with self._base() as base:
            lignes = base.execute(
                "SELECT u.nom, a.note, a.texte FROM avis a "
                "JOIN utilisateurs u ON u.id = a.utilisateur "
                "WHERE a.tconst = ? ORDER BY a.rowid DESC",
                (tconst,),
            )
            return [Avis(*ligne) for ligne in lignes]

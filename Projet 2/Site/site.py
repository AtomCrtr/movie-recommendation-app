"""CinéMatch : interface Streamlit."""

import html
import os
import re
from datetime import date
from pathlib import Path

import streamlit as st

from catalogue import Catalogue, etiquettes
from comptes import AVIS_MAX, MDP_MAX, MDP_MIN, SESSION_SECONDES, Comptes, ErreurCompte
from tmdb import TMDB, ErreurTMDB, url_affiche

DOSSIER = Path(__file__).resolve().parent
JOUR, HEURE = 24 * 3600, 3600
COOKIE = "cinematch_session"
GENRES = {
    "Action": 28,
    "Comédie": 35,
    "Drame": 18,
    "Horreur": 27,
    "Science-Fiction": 878,
}

# Configuration globale de Streamlit
st.set_page_config(
    page_title="CinéMatch23",
    page_icon="🎥",
    layout="centered",
    initial_sidebar_state="auto",  # Ouverte sur ordinateur, repliée sur téléphone.
)

# CSS pour l'esthétique globale et animations du carrousel
st.markdown(
    """
    <style>
    body { font-family: 'Arial', sans-serif; background-color: #f5f5f5; }
    h1 { color: #FF5733; text-align: center; }
    @media (max-width: 640px) { h1 { font-size: 1.9rem !important; } }
    [data-testid="stSidebar"] { background-color: #FFD700; border-radius: 10px; padding: 20px; }
    [data-testid="stSidebar"] h1 { color: black !important; }
    .poster { text-align: center; margin: 20px auto; }
    .poster img {
        border-radius: 15px;
        max-width: 400px;
        max-height: 500px;
        transition: transform 0.3s ease, opacity 0.3s ease;
    }
    .poster img:hover { transform: scale(1.1); opacity: 0.85; }
    .stButton > button, [data-testid="stFormSubmitButton"] button {
        background-color: #FF5733;
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        font-size: 16px;
        cursor: pointer;
        transition: background-color 0.3s ease;
    }
    .stButton > button:hover, [data-testid="stFormSubmitButton"] button:hover { background-color: #C70039; }
    .carousel {
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 20px;
    }
    .carousel .poster {
        flex: 1 1 200px;
        text-align: center;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --- Données ---
@st.cache_resource(show_spinner="Chargement des films…")
def charger_catalogue():
    return Catalogue.charger(DOSSIER / "df_complet_060125.parquet")


@st.cache_resource
def ouvrir_comptes():
    return Comptes(os.environ.get("CINEMATCH_DB") or DOSSIER / "donnees" / "cinematch.db")


def client_tmdb():
    cle = os.environ.get("TMDB_API_KEY")
    if not cle:
        try:
            cle = st.secrets["TMDB_API_KEY"]
        except (KeyError, FileNotFoundError):
            cle = ""
    return TMDB(cle)


@st.cache_data(ttl=JOUR, max_entries=5000, show_spinner=False)
def fiche_tmdb(tconst):
    return client_tmdb().film(tconst)


@st.cache_data(ttl=JOUR, max_entries=5000, show_spinner=False)
def bande_annonce(id_tmdb):
    return client_tmdb().bande_annonce(id_tmdb)


@st.cache_data(ttl=HEURE, show_spinner="Recherche des films à l'affiche…")
def films_a_l_affiche():
    return client_tmdb().a_l_affiche()


@st.cache_data(ttl=HEURE, max_entries=500, show_spinner="Recherche de films…")
def films_du_quiz(genre, annee_min, annee_max, duree_max, note_min):
    return client_tmdb().decouvrir(genre, annee_min, annee_max, duree_max, note_min)


def recuperer_fiches(films):
    """Fiches TMDB disponibles ; s'arrête à la première panne pour ne pas faire attendre."""
    fiches = {}
    try:
        for film in films:
            fiches[film.tconst] = fiche_tmdb(film.tconst)
    except ErreurTMDB as erreur:
        st.info(f"{erreur} Certains résumés peuvent s'afficher en anglais.")
    return fiches


# --- Affichage ---
def echapper(texte):
    """Rend un texte externe inoffensif dans du Markdown."""
    return re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", " ".join(str(texte).split()))


def carte(titre, annee, affiche, **details):
    """Carte d'un film ; le texte passe sous l'affiche sur téléphone.

    Tous les textes sont échappés, car ils viennent de l'extérieur.
    """
    url = url_affiche(affiche)
    image = (
        f"<img src='{url}' alt='Affiche' style='border-radius: 10px; max-width: 200px; height: auto;'>"
        if url
        else "Pas d'affiche"
    )
    lignes = "".join(
        f"<p style='margin: 5px 0;'><b>{html.escape(nom)} :</b> {html.escape(str(valeur))}</p>"
        for nom, valeur in details.items()
    )
    st.html(
        f"""
        <div style='display: flex; flex-wrap: wrap; align-items: center; background-color: #f0f0f0; color: #31333F; border-radius: 10px; padding: 15px; margin-bottom: 20px;'>
            <div style='flex: 1; min-width: 200px; text-align: center;'>{image}</div>
            <div style='flex: 2; min-width: 240px; padding-left: 20px;'>
                <h2 style='color: #FF5733; margin-bottom: 10px;'>{html.escape(titre)} ({html.escape(annee)})</h2>
                {lignes}
            </div>
        </div>
        """
    )


def annee_sortie(film):
    return (film.get("release_date") or "")[:4] or "N/A"


# --- Connexion ---
def retrouver_utilisateur():
    """Utilisateur de cette session, ou celui du cookie « Rester connecté »."""
    utilisateur = st.session_state.get("utilisateur")
    if utilisateur:
        if comptes.existe(utilisateur):
            return utilisateur
        oublier_utilisateur()  # Compte supprimé depuis un autre onglet.
        return None
    jeton = st.context.cookies.get(COOKIE)
    utilisateur = comptes.retrouver_session(jeton) if jeton else None
    if utilisateur:
        st.session_state["utilisateur"] = utilisateur
    return utilisateur


def oublier_utilisateur():
    """Déconnecte et annule le jeton, pour que l'ancien cookie ne serve plus à rien."""
    for jeton in (st.session_state.get("cookie"), st.context.cookies.get(COOKIE)):
        if jeton:
            comptes.fermer_session(jeton)
    st.session_state.clear()
    st.session_state["cookie"] = ""


def synchroniser_cookie():
    """Pose le cookie après une connexion durable, l'efface après une déconnexion.

    Streamlit ne sait pas poser de cookie : il faut passer par JavaScript. La valeur
    vient toujours de comptes.ouvrir_session, jamais du navigateur.
    """
    jeton = st.session_state.get("cookie")
    if jeton is None:
        return
    duree = SESSION_SECONDES if jeton else 0
    st.html(
        f"<script>document.cookie = '{COOKIE}={jeton}; Max-Age={duree}; Path=/; SameSite=Strict'"
        " + (location.protocol === 'https:' ? '; Secure' : '');</script>",
        unsafe_allow_javascript=True,
    )


def formulaire_inscription():
    with st.form("inscription"):
        nom = st.text_input("Nom d'utilisateur", key="signup_username", max_chars=30)
        mot_de_passe = st.text_input(
            "Mot de passe",
            type="password",
            key="signup_password",
            max_chars=MDP_MAX,
            help=f"{MDP_MIN} caractères minimum",
        )
        if st.form_submit_button("Créer un compte"):
            try:
                comptes.inscrire(nom, mot_de_passe)
                st.success("Compte créé avec succès ! Connectez-vous maintenant.")
            except ErreurCompte as erreur:
                st.error(erreur)


def formulaire_connexion():
    with st.form("connexion"):
        nom = st.text_input("Nom d'utilisateur", key="login_username", max_chars=30)
        mot_de_passe = st.text_input(
            "Mot de passe", type="password", key="login_password", max_chars=MDP_MAX
        )
        rester = st.checkbox(
            "Rester connecté 30 jours",
            key="login_rester",
            help="À éviter sur un ordinateur partagé",
        )
        if st.form_submit_button("Se connecter"):
            try:
                utilisateur = comptes.connecter(nom, mot_de_passe)
            except ErreurCompte as erreur:
                st.error(erreur)
            else:
                st.session_state["utilisateur"] = utilisateur
                if rester:
                    st.session_state["cookie"] = comptes.ouvrir_session(utilisateur)
                st.rerun()


def formulaire_suppression(utilisateur):
    with st.expander("Supprimer mon compte"), st.form("suppression"):
        st.write(
            "Votre compte, vos favoris, votre liste d'envies et vos avis seront "
            "effacés **définitivement**."
        )
        mot_de_passe = st.text_input(
            "Confirmez avec votre mot de passe",
            type="password",
            key="suppression_password",
            max_chars=MDP_MAX,
        )
        if st.form_submit_button("Supprimer définitivement"):
            try:
                comptes.supprimer(utilisateur, mot_de_passe)
            except ErreurCompte as erreur:
                st.error(erreur)
            else:
                oublier_utilisateur()
                st.session_state["compte_supprime"] = True
                st.rerun()


def barre_laterale(utilisateur):
    """Affiche la barre latérale et renvoie la page choisie."""
    with st.sidebar:
        if utilisateur:
            st.title("Mon compte")
            st.write(f"Connecté en tant que : {echapper(utilisateur.nom)}")
            st.button("Se déconnecter", on_click=oublier_utilisateur)
            formulaire_suppression(utilisateur)
        else:
            if st.session_state.pop("compte_supprime", False):
                st.success("Votre compte et toutes ses données ont été supprimés.")
            st.title("Connexion / Inscription")
            if st.radio("Choisissez une option", ["Connexion", "Inscription"]) == "Connexion":
                formulaire_connexion()
            else:
                formulaire_inscription()

        st.title("À propos de CinéMatch")
        st.info(
            """
**CinéMatch** utilise des algorithmes de machine learning pour offrir des recommandations
personnalisées basées sur les données IMDb et TMDB. Découvrez des films qui correspondent à vos goûts !
"""
        )
        page_choisie = st.selectbox("Naviguer", list(PAGES))
        synchroniser_cookie()
        return page_choisie


# --- Page d'accueil ---
def choisir_film():
    texte = st.text_input("Entrez le nom d'un film :", max_chars=200)
    if not texte.strip():
        return None
    films = catalogue.rechercher(texte)
    if not films:
        films = catalogue.suggestions(texte)
        if not films:
            st.error(
                f"Le film « {echapper(texte)} » n'existe pas dans la base de données, "
                "et aucune suggestion n'est disponible."
            )
            return None
        st.warning(
            f"Le film « {echapper(texte)} » n'existe pas dans la base de données. "
            "Voici les titres les plus proches :"
        )
    libelles = etiquettes(films)
    choix = st.selectbox("Choisissez le film :", list(libelles), format_func=libelles.get)
    return catalogue.film(choix)


def afficher_fiche(film, fiches):
    st.header(echapper(film.titre))
    st.write(f"**Année de sortie du Film :** {film.annee}")
    affiche = url_affiche(film.affiche, "w600_and_h900_bestv2")
    if affiche:
        st.markdown(
            f"<div class='poster'><img src='{affiche}' alt='Affiche'></div>",
            unsafe_allow_html=True,
        )
    st.write(f"**Résumé** : {echapper(resume(film, fiches))}")

    fiche = fiches.get(film.tconst)
    if fiche:
        try:
            video = bande_annonce(fiche["id"])
        except ErreurTMDB:
            video = None  # La fiche reste utile sans bande-annonce.
        if video:
            st.video(video)


def resume(film, fiches):
    return (fiches.get(film.tconst) or {}).get("overview") or film.resume


def afficher_recommandations(voisins, fiches):
    if not voisins:
        st.info("Aucune recommandation disponible pour ce film.")
        return
    st.header(
        f"🎠 Nos {len(voisins)} recommandations :" if len(voisins) > 1 else "🎠 Notre recommandation :"
    )
    for voisin in voisins:
        carte(voisin.titre, voisin.annee, voisin.affiche, Résumé=resume(voisin, fiches))


def afficher_avis(film, utilisateur):
    st.markdown("📣 **Donnez votre avis**")
    with st.form(f"avis-{film.tconst}"):
        note = st.slider("Note (0-10)", 0, 10, 5, key=f"note-{film.tconst}")
        texte = st.text_area("Votre avis", max_chars=AVIS_MAX, key=f"texte-{film.tconst}")
        st.caption("Visible par les autres utilisateurs. Un nouvel envoi remplace votre avis précédent.")
        if st.form_submit_button("Soumettre votre avis"):
            try:
                comptes.noter(utilisateur.id, film.tconst, note, texte)
                st.success("Merci pour votre avis !")
            except ErreurCompte as erreur:
                st.error(erreur)

    avis = comptes.avis(film.tconst)
    if avis:
        st.markdown("### 📋 Avis des utilisateurs")
        for un_avis in avis:
            st.write(f"**{echapper(un_avis.nom)} :** {un_avis.note}/10")
            if un_avis.texte:
                st.text(un_avis.texte)
            st.markdown("---")


def bouton_liste(film, utilisateur, liste, ajouter, retirer):
    present = film.tconst in comptes.lister(utilisateur.id, liste)
    st.button(
        retirer if present else ajouter,
        key=f"{liste}-{film.tconst}",
        on_click=comptes.retirer if present else comptes.ajouter,
        args=(utilisateur.id, liste, film.tconst),
    )


def page_accueil(utilisateur):
    st.markdown(
        "<h1>🎥 La magie du cinéma, version Creuse !</h1>", unsafe_allow_html=True
    )
    st.markdown(
        """
        Bienvenue sur **CinéMatch**, votre guide personnalisé pour découvrir des films qui vous ressemblent !
        En tant qu'habitant de la Creuse, plongez dans une sélection de films soigneusement adaptés à vos goûts et à votre région.
        """
    )
    film = choisir_film()
    if not film:
        return
    voisins = catalogue.voisins(film.tconst)
    with st.spinner("Chargement de la fiche…"):
        fiches = recuperer_fiches([film, *voisins])
    afficher_fiche(film, fiches)
    afficher_recommandations(voisins, fiches)
    if not utilisateur:
        st.info(
            "Connectez-vous ou créez un compte depuis le menu de gauche "
            "pour enregistrer ce film et partager votre avis."
        )
        return
    afficher_avis(film, utilisateur)
    st.subheader("🎆 **Actions**")
    bouton_liste(film, utilisateur, "favori", "🌟 Ajouter aux Favoris", "Retirer des Favoris")
    bouton_liste(
        film, utilisateur, "envie", "🌈 Ajouter à la Liste d'envies", "Retirer de la Liste d'envies"
    )


# --- Page des favoris et envies ---
def page_mes_films(utilisateur):
    st.title("🌟 Mes films")
    if not utilisateur:
        st.info(
            "Connectez-vous ou créez un compte depuis le menu de gauche "
            "pour garder vos favoris et votre liste d'envies."
        )
        return
    onglets = st.tabs(["Favoris", "Liste d'envies"])
    for onglet, liste in zip(onglets, ["favori", "envie"]):
        with onglet:
            films = [catalogue.film(t) for t in comptes.lister(utilisateur.id, liste)]
            films = [film for film in films if film]
            if not films:
                st.info("Aucun film pour le moment. Ajoutez-en depuis la page Accueil.")
            for film in films:
                carte(film.titre, film.annee, film.affiche)
                bouton_liste(film, utilisateur, liste, "Ajouter", "Retirer")


# --- Page des films à l'affiche ---
def page_a_l_affiche(utilisateur):
    st.title("🎫 Films à l'affiche")
    st.caption(
        "Sorties en salle dans toute la France. Pour savoir ce qui passe près de chez vous, "
        "consultez les horaires des cinémas de la Creuse en bas de page."
    )
    try:
        films = films_a_l_affiche()
        if not films:
            st.warning("Aucun film à l'affiche pour le moment.")
        for film in films:
            carte(
                film.get("title") or "Sans titre",
                annee_sortie(film),
                film.get("poster_path"),
                Note=f"{film.get('vote_average') or 0:.1f} / 10",
                Résumé=film.get("overview") or "Non disponible",
            )
    except ErreurTMDB as erreur:
        st.error(erreur)

    st.markdown(
        """
        <div style='text-align: center; margin-top: 20px;'>
            <a href='https://www.allocine.fr/salle/cinema/departement-83144/' target='_blank' rel='noopener noreferrer' style='text-decoration: none;'>
                <button style='background-color: #FF5733; color: white; border: none; padding: 10px 20px; font-size: 16px; border-radius: 5px;'>
                    Consulter les horaires dans les cinémas de la Creuse
                </button>
            </a>
        </div>
        """,
        unsafe_allow_html=True,
    )


# --- Page du quiz ---
def page_quiz(utilisateur):
    st.title("🎯 Quizz de Recommandation")
    genre = st.selectbox("Quel genre de film préférez-vous ?", list(GENRES))
    annee_min, annee_max = st.slider(
        "Choisissez une plage d'années pour les films (Année de sortie) :",
        1950,
        date.today().year,
        (1990, 2020),
    )
    duree = st.radio(
        "Quelle durée maximale cherchez-vous ? (en minutes)", [90, 120, 180], index=1
    )
    note_min = st.slider("Note moyenne minimum", 0, 10, 7)

    if st.button("Trouver des films"):
        try:
            films = films_du_quiz(GENRES[genre], annee_min, annee_max, duree, note_min)[:10]
        except ErreurTMDB as erreur:
            st.error(erreur)
            return
        if not films:
            st.write("Aucun film trouvé correspondant à vos critères.")
            return
        st.write("🔍 Films correspondant à vos critères :")
        for film in films:
            st.markdown(
                f"- **{echapper(film.get('title') or 'Sans titre')}** ({annee_sortie(film)})"
                f" - Note : {film.get('vote_average') or 0:.1f}/10"
            )


def essayer_sans_compte():
    st.session_state["invite"] = True


# Chaque page reçoit l'utilisateur connecté, ou None pour un visiteur sans compte.
PAGES = {
    "Accueil": page_accueil,
    "Mes films": page_mes_films,
    "À l'affiche": page_a_l_affiche,
    "Quizz de Recommandation": page_quiz,
}

# --- Déroulement ---
catalogue = charger_catalogue()
comptes = ouvrir_comptes()
utilisateur_connecte = retrouver_utilisateur()
page = barre_laterale(utilisateur_connecte)

if utilisateur_connecte:
    st.title(f"🎊 Bonjour, {echapper(utilisateur_connecte.nom)} !")
    PAGES[page](utilisateur_connecte)
elif st.session_state.get("invite"):
    PAGES[page](None)
else:
    st.title("Bienvenue chez CinéMatch🎬")
    st.title("Le site des creusois cinéphiles🌸")
    with st.container(horizontal=True, horizontal_alignment="center"):
        st.button("🍿 Essayer sans compte", on_click=essayer_sans_compte)
    st.image(
        "https://png.pngtree.com/background/20231101/original/pngtree-elderly-couple-enjoying-a-3d-movie-with-popcorn-while-lounging-on-picture-image_5840016.jpg"
    )
    st.warning(
        "Pour garder vos favoris et partager vos avis, connectez-vous ou créez un compte "
        "depuis le menu de gauche (sur téléphone, touchez » en haut de l'écran)."
    )

# Footer
st.markdown(
    """
<div class="footer">
    🖋️ Projet développé par l'équipe "Les Gadjos" <br>
</div>
""",
    unsafe_allow_html=True,
)

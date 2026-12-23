# CinéMatch : sécurisation et améliorations – conception

**Statut :** validé le 23/12/2026 (option « vrais comptes »).

## But
Rendre l'application sûre, exécutable sur toute machine et sans plantage, en gardant Streamlit et l'apparence actuelle.

## Problèmes constatés
- Clé TMDB en clair dans un dépôt public, et affichée au visiteur quand TMDB est injoignable.
- Chemin du fichier de films valable seulement sous Windows ; `requirements.txt` absent.
- Comptes, favoris et avis perdus au rechargement ; mot de passe vide accepté ; SHA-256 sans sel.
- 4 449 films ont un voisin absent de la base (plantage) ; plantage si TMDB ne connaît pas le film.
- Les recommandations affichent le résumé du film cherché ; les films homonymes sont inaccessibles.

## Approches pour les comptes
1. **Vrais comptes dans SQLite – retenue.** Rien à installer. Limite : le fichier peut être effacé par un hébergeur à disque éphémère (Streamlit Cloud), il faudrait alors une base externe.
2. Pas de comptes : aucun mot de passe à protéger, mais les favoris ne sont pas conservés.

## Décisions
- **Clé TMDB :** variable d'environnement `TMDB_API_KEY`, sinon `.streamlit/secrets.toml` (ignoré par Git). Sans clé, l'app démarre et le dit.
- **Erreurs :** aucune URL ni trace technique à l'écran ; délai maximal sur chaque requête.
- **Mots de passe :** 8 à 128 caractères, scrypt (N=2^14, r=8, p=5), sel de 16 octets.
- **Blocage :** 15 minutes après 5 échecs, même réponse pour un compte inexistant.
- **Affichage :** textes venant de TMDB ou des utilisateurs toujours échappés.
- **Avis :** un par personne et par film (modifiable), visibles de tous les connectés.
- **Suppression de compte :** confirmée par mot de passe ; efface aussi listes et avis, et ferme les autres sessions.
- **« Rester connecté » :** facultatif, 30 jours ; jeton aléatoire dont seule l'empreinte est en base, annulé à la déconnexion. Cookie `SameSite=Strict`, `Secure` en HTTPS ; pas `HttpOnly`, car Streamlit oblige à le poser en JavaScript.
- **« Essayer sans compte » :** tout est accessible sauf les favoris, la liste d'envies et les avis, y compris leur lecture.
- **Recherche :** insensible aux accents et à la casse, choix par titre et année.
- **« Mes films » :** favoris et liste d'envies, avec retrait.
- **« À l'affiche » :** indique qu'il s'agit des sorties France.
- **Cache :** 24 h pour les films, 1 h pour l'affiche et le quiz.

## Hors périmètre
Récupération de mot de passe, réécriture de l'historique Git, refonte visuelle.

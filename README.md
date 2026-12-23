# 🎥 **CinéMatch - Movie Recommendation App**

## 🌟 **Description**
**CinéMatch** est un moteur de recommandation de films conçu pour un cinéma local de la Creuse. Ce projet utilise des bases de données, des algorithmes de machine learning et une interface interactive pour offrir des recommandations personnalisées et des insights pertinents pour les cinémas.

**💡 Objectifs :**
- Proposer des recommandations adaptées aux goûts des spectateurs.
- Optimiser la gestion des franchises et des films à l’affiche.

---

## 📊 **Plan de réalisation**

### Étape 1 : Étude de marché
- Analyse des tendances locales dans la Creuse :
  - Population cible : 45-75 ans.
  - Genres préférés : Films français, Arts et essais, Films US.
- Analyse des données nationales via INSEE, CNC, et Google.

### Étape 2 : Exploration et nettoyage des données
- **Sources :** IMDb et TMDB.
- Sélection et tri :
  - Conservation des films français uniquement.
  - Exclusion des doublons et films non pertinents (adultes, sans date de sortie, etc.).
- Génération d'une table unique pour l'analyse.

### Étape 3 : Machine learning et recommandations
- Nettoyage des textes (stopwords, stemmatisation).
- Vectorisation avec **TF-IDF**.
- Modèle de similarité avec **Nearest Neighbors (cosinus)** pour proposer des recommandations précises.

### Étape 4 : Interface et présentation
- Développement avec **Streamlit** :
  - Accueil : recherche d'un film, recommandations et avis.
  - Mes films : favoris et liste d'envies.
  - À l'affiche : films en salle en France (via TMDB), avec un lien vers les horaires de la Creuse.
  - Quiz interactif pour des suggestions sur mesure.
 
## 🔗 Captures d'écran
### Page d'accueil
![Capture d'écran 2025-01-13 211554](https://github.com/user-attachments/assets/dc6080c4-7ea8-4846-8083-8f3fde8971df)
![Capture d'écran 2025-01-13 211617](https://github.com/user-attachments/assets/2c7da423-b59e-4ce5-912a-06037c68f3b0)
![Capture d'écran 2025-01-13 211638](https://github.com/user-attachments/assets/78cbbcba-d3f7-4497-857c-43a6108104c6)
![Capture d'écran 2025-01-13 211659](https://github.com/user-attachments/assets/3d4b17ec-cce7-4166-9934-04c1e0ae3e6f)
![Capture d'écran 2025-01-13 211712](https://github.com/user-attachments/assets/4f30feb3-c21e-47c8-8ec2-4c34abc5cc30)

### Liste des films en Creuse
![Capture d'écran 2025-01-13 211807](https://github.com/user-attachments/assets/53970bb6-28a8-4437-a9fa-be68ebdaeaa5)
![Capture d'écran 2025-01-13 211821](https://github.com/user-attachments/assets/6e37264b-1cbf-4e60-b687-76cba41cb639)

### Quizz de recommandations
![Capture d'écran 2025-01-13 211851](https://github.com/user-attachments/assets/2fd62793-993a-4605-9ff3-0fd597e49cd6)

---

## 🛠️ **Technologies et outils**

### **Analyse de données :**
- **Python :** Pandas, DuckDB, Regex, NLTK.
- **Jupyter Notebook / Google Colab.**
- **Power BI :** Visualisation des KPI.

### **Développement web :**
- **Streamlit :** Création de l’application.

### **Collaboration :**
- **Slack, Trello** pour la gestion de projet.

---

## 🚀 **Fonctionnalités**

### 🎯 Recommandations personnalisées
- Suggestions basées sur le genre, la note et les années.
- Algorithmes de machine learning pour des résultats précis.

### 🕒 Films à l'affiche
- Affichage des films actuellement en salle en France (données TMDB).
- Lien vers les horaires des cinémas de la Creuse (Allociné).

### 📋 Quiz interactif
- Aide les spectateurs à trouver des films correspondant à leurs préférences.

### 👤 Comptes
- Bouton « Essayer sans compte » : recherche, recommandations, films à l'affiche et quiz sans inscription.
- Favoris, liste d'envies et avis conservés d'une visite à l'autre.
- Les avis sont visibles par tous les utilisateurs connectés.
- Option « Rester connecté 30 jours », annulée à la déconnexion. Sans elle, recharger la page déconnecte.
- Suppression du compte et de toutes ses données depuis la barre latérale, confirmée par mot de passe.

---

## 📈 **Améliorations prévues**
- Optimisation des algorithmes de machine learning.
- Notifications, récupération du mot de passe.
- Intégration de **Power BI** dans Streamlit pour des graphiques interactifs.

---

## 🖥️ **Lancement du projet**

### Prérequis
1. **Python 3.11+** installé.
2. Installer les dépendances, depuis le dépôt cloné (voir ci-dessous) :
   ```bash
   pip install -r requirements.txt
   ```

### Exécution
1. Clonez le dépôt GitHub :
   ```bash
   git clone https://github.com/AtomCrtr/movie-recommendation-app.git
   cd movie-recommendation-app
   ```
2. Configurez votre clé TMDB (« Clé d'API », à créer dans les [paramètres de votre compte](https://www.themoviedb.org/settings/api)) :
   ```bash
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   ```
   Puis remplacez la valeur dans `.streamlit/secrets.toml`. Ce fichier est ignoré par Git : **ne publiez jamais votre clé**.
   Vous pouvez aussi définir la variable d'environnement `TMDB_API_KEY`.
3. Lancez l'application depuis la racine du dépôt :
   ```bash
   streamlit run "Projet 2/Site/site.py"
   ```
4. Ouvrez le lien généré dans votre navigateur.

### Données des utilisateurs
Les comptes sont enregistrés dans `Projet 2/Site/donnees/cinematch.db` (ignoré par Git). La variable `CINEMATCH_DB` permet de choisir un autre emplacement.
⚠️ Certains hébergeurs, comme Streamlit Community Cloud, peuvent effacer ce fichier à chaque redémarrage : il faut alors une base externe.
En ligne, servez toujours l'application en **HTTPS**, sinon les mots de passe circulent en clair.

### Tests
```bash
pip install -r requirements-dev.txt
pytest
```

---

## 📋 **Livrables**
- **Google Slides :** [Présentation ici](https://docs.google.com/presentation/d/1K1pr7uvhdbb3xMq3mcDfZKsLTJVWkJJGXbcdvbNOBT8/edit?usp=sharing)
- **Dépôt Streamlit :** [Code source ici](Projet%202/Site/site.py).
- **Google Collab :** [Code ici](https://colab.research.google.com/drive/1duQXYu8l2x3VLOw4mfs9PNPvnlwJ3b_K?usp=sharing)

---

## 🤝 **Contributeurs**
- **Équipe CinéMatch (Gadjos).**

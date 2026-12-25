# Interface de relecture individuelle M4

1. Reprendre les 30 questions et leurs passages depuis le jeu candidat sans inclure les réponses proposées ni les prédictions. Permettre la lecture hors ligne sur ordinateur et mobile.
2. Séparer le brouillon de la décision explicite. Afficher le nombre de cas métier acceptés et les six catégories couvertes. Conserver localement le travail du relecteur et permettre sa reprise.
3. Exporter les décisions et limiter le jeu de référence aux cas acceptés après le seuil de 15 cas métier et la couverture des six catégories. Ne modifier ni les candidats ni les preuves archivées.
4. Tester la navigation, la conservation du travail, les exclusions, le format des exports et les contrôles du projet. Documenter les résultats et les limites dans le chapitre technique.

## Blocage au chargement du formulaire local

Le 25 décembre, deux connexions du navigateur ont été observées sur le port 18771. Le serveur séquentiel n’en avait accepté qu’une et le fichier de sauvegarde n’existait pas encore. Vérifier qu’une connexion inactive laisse passer la lecture du formulaire et sa sauvegarde sur une autre connexion. Conserver le port local, le contrôle d’origine et le versionnage SQLite. Tester sur une base temporaire.

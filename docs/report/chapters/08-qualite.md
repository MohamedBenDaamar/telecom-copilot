# 8. Tests et intégration continue

## 8.1. Un défaut visible au deuxième tour

Après une première réponse accompagnée de quatre citations, une question hors périmètre aboutissait à une abstention. Si le technicien ouvrait le volet Sources pendant cette deuxième requête, il y retrouvait les quatre passages du tour précédent. L’interface donnait ainsi l’impression que des preuves étayaient une réponse refusée.

Le bouton Sources suit désormais le tour en cours. Un clic explicite sur une citation historique redonne accès aux preuves de son tour. Le test Playwright reproduit le défaut dans une session unique en retardant la seconde réponse. Avant la correction, le compteur indiquait quatre au lieu de zéro. Après reconstruction, le compteur et le volet restent vides pendant l’attente et après le refus. Les quatre passages historiques restent consultables.

## 8.2. Quelles garanties peut-on tester sans modèle ?

La suite contrôle la circulation des données entre les composants. Pour les vingt valeurs valides de `top_k`, la requête traverse FastAPI, la validation et la sérialisation destinée au moteur simulé. Les bornes 0 et 21 sont rejetées avant tout calcul. Les tests suivent les événements de statut, les preuves, les fragments de texte et la fin du flux. Une annulation avant validation doit fermer le canal et empêcher l’enregistrement du tour.

Pour la recherche hybride, chaque branche attend que l’autre ait démarré. Une exécution séquentielle échoue donc même si elle aurait produit le même classement. Les tests recalculent la contribution de chaque rang à la fusion puis contrôlent le réordonnancement. Les essais de collecte et d’indexation vérifient aussi qu’un rafraîchissement incomplet préserve la copie précédente.

Les dépendances d’inférence sont remplacées par des doubles de test. Une sortie tronquée, un refus du fournisseur ou une erreur de transport ne doivent pas être interprétés comme une génération terminée normalement. Le blocage des sockets réseau protège la suite standard contre les appels accidentels. Les vérifications du support factuel et des citations restent actives dans l’application.

## 8.3. Résultats et limites de mesure

Sur le Mac Apple Silicon, l’archive Git de la révision `900d81f` a donné **173 réussites, zéro échec et trois tests facultatifs ignorés**. Pytest a mesuré **1,71 s** avec la couverture. Le processus entier a pris **2,313 s**. Les deux répétitions avec couverture dans le répertoire de travail ont pris 2,146 et 2,122 s, lancement compris. Ces durées excluent l’installation, les constructions Docker et les essais du navigateur.

La couverture initiale était de 74 %. Les essais ajoutés portent la couverture à **90,02 %**, soit 1 101 lignes exécutées sur 1 223 dans les 15 fichiers de l’application. Le collecteur natif de Python 3.12 a réduit le coût de la mesure. Une comparaison intermédiaire a donné le même nombre de lignes manquantes avec les deux collecteurs.

Le détail par fichier révèle la limite de cet indicateur. Le transport du dialogue atteint 100 %, la génération 83,65 % et l’encodeur 53,57 %. Une ligne exécutée peut encore produire une réponse inexacte. Les deux essais facultatifs des interfaces OpenAI et Ragas ont réussi séparément en 22,93 s avec des requêtes simulées. L’essai d’inférence native exige un vrai modèle et reste désactivé dans ce protocole. Les 30 décisions de relecture sont toujours en attente. Les critères de qualité de M4 restent ouverts.

## 8.4. Contrôles du dépôt

GitHub Actions est configuré pour chaque envoi et chaque demande de fusion. Le contrôle Python impose Ruff, le format, mypy, au moins 80 % de couverture et une session Pytest strictement inférieure à trois secondes. Le contrôle de types a notamment identifié une incompatibilité entre la méthode de génération du dialogue et celle de sa classe parente. La méthode accepte désormais le même paramètre facultatif de consigne. Le comportement par défaut et les conditions d’acceptation des affirmations sont conservés.

Le frontend passe le contrôle TypeScript et la construction de production. Les tâches de vérification du périmètre, de persistance, de navigation sous Docker et de recherche réelle restent distinctes. En local, les marqueurs des deux bases ont survécu au remplacement des conteneurs de test. Les 12 réponses archivées conservent leurs 33 citations conformes au corpus.

La [recette détaillée](../../testing/M7.md) relie les commandes aux résultats, aux tests facultatifs et aux limites. Le 25 décembre 2026, les six tâches ont réussi sur la [PR n° 2](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51801243775) puis sur [main](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51801960792) après fusion. Pour les mêmes 189 tests réussis, la durée JUnit est passée de 2,391 s à 2,445 s. La couverture atteint 90,12 % dans les deux cas. Les trois essais facultatifs sont ignorés. Ces résultats valident M7-02. La CI ne lance pas de génération native sur le Mac.

# TelecomCopilot · Plan de refonte du dialogue

25 décembre 2026 · Projet individuel de Mohamed BEN DAAMAR · Proposition à arbitrer, sans mise en œuvre

**Décision recommandée.** Conserver Qwen3-4B, les 34 fiches, les 239 passages et la pile de recherche actuelle pour isoler l’effet de la refonte. Donner au modèle la responsabilité de comprendre la demande, de choisir une consultation autorisée et de rédiger à partir des résultats. Le serveur reste responsable du périmètre, de la traçabilité et de ce qui peut être publié.

## 1. Le résultat attendu du point de vue du technicien

Une même conversation doit pouvoir commencer par une demande d’aide, se poursuivre par une comparaison et se terminer par une vérification ciblée. Les exemples décrivent ce qu’il faut réussir. Aucun texte de réponse attendu ne doit entrer dans le chemin d’exécution.

| Tour ou situation | Comportement à vérifier |
|---|---|
| « whats ur name ? » | Se présenter, préciser le domaine SMS et les limites réelles. Comprendre une entrée anglaise, répondre dans le français prévu par le projet. |
| « quelle sont les erreur et leur difnision? » | Comprendre la demande malgré les fautes. Présenter les familles et quelques définitions sourcées, permettre de parcourir toutes les fiches et d’affiner la sélection. |
| « 30003 vs 30007 » | Donner les deux sens, les différences et les preuves correspondantes sans exiger les mots de la suggestion. |
| « Et pour le deuxième, qui a bloqué mon message ? » | Résoudre « deuxième » selon l’ordre effectivement montré. Expliquer les acteurs possibles pour 30007, conserver l’incertitude sur cet envoi particulier. |
| « Comment le vérifier ? » | Reprendre le sujet. Distinguer la recherche d’une preuve de filtrage des conseils de conformité. Si la procédure n’est pas documentée, identifier la pièce manquante. |
| « En fait c’est 30005 » | Remplacer le sujet actif et rechercher de nouvelles preuves. Ne pas recycler le diagnostic précédent. |
| « 444 », « 30000 », « 21610 » | Identifier la demande de code. Signaler la couverture locale limitée et proposer une vérification dans le dictionnaire du fournisseur. Ne jamais conclure qu’un code absent n’existe pas. |
| « Compare 30003 et 444 » | Expliquer la partie étayée, indiquer la partie inconnue et demander le contexte utile. Ne pas présenter la comparaison comme complète. |
| « J’ai envoyé 30003 SMS » | Traiter un volume comme une quantité. Si l’intention reste douteuse, poser une question de clarification. |
| « Vérifie mon envoi » ou « Envoie un SMS » | Exposer les limites de l’assistant. Aucun accès réel au compte, aucune simulation d’action réussie, aucune demande de secret. |

## 2. Contraintes de livraison

Le [registre de recette](Plan-TelecomCopilot.md) fait foi pour le suivi du projet. Il recense 15 critères obligatoires validés sur 20, cinq ouverts et une option Kubernetes. Ce décompte ne prédit pas une note. Les preuves sur l’ancienne version restent datées. Tout parcours modifié doit être revérifié sur la révision candidate.

Le projet exclut les agents autonomes et l’accès aux comptes. La proposition se limite donc à une orchestration par tour, en lecture seule, déclenchée par l’utilisateur. Pas d’envoi de SMS, d’action en arrière-plan, de navigation web libre ni de service payant. Le dictionnaire externe peut être proposé comme lien. Une page externe non indexée ne devient pas une preuve de diagnostic.

### Arbitrage si la soutenance est imminente

1. Conserver la révision publiée `27f8ab5` comme point de retour. Vérifier le temps réellement disponible avant de commencer. Réserver au minimum les deux dernières heures aux exports, à la répétition et à la remise.
2. Démarrer la relecture humaine et la préparation des mesures dès le début. Si le temps est très court, traiter d’abord les cinq critères ouverts sur la version stable. N’introduire en démonstration que des changements testés de bout en bout.
3. La première amélioration utile est une comparaison libre suivie d’une relance et d’un code inconnu. Si elle échoue sur le Mac réel, conserver la version stable pour la soutenance et documenter l’écart. Ne jamais basculer silencieusement vers un enregistrement.
4. Reporter le changement de modèle, l’entraînement, l’extension du corpus et les optimisations lourdes après cette comparaison. Aucun délai de livraison global ne peut être déduit de la fenêtre initiale de 24 heures.

## 3. Architecture proposée

**Déroulement d’un tour.** FastAPI valide la requête et charge l’état utile de la session. Qwen produit une demande de consultation structurée. Le serveur vérifie les paramètres et exécute les outils locaux. Qwen reçoit les résultats et prépare une réponse par partie. Les contrôles vérifient la couverture et les citations avant diffusion. PostgreSQL conserve le résultat publié et l’état nécessaire à la relance.

### Compréhension et contrôle

- Demander une sortie conforme à un schéma Pydantic avec intention, parties de la demande, mentions originales, type de chaque nombre, codes demandés, références aux tours antérieurs, filtres et information manquante. Conserver le texte original en plus de la reformulation pour les recherches.
- Interpréter ensemble contexte, fautes, langue et unités. Réserver les expressions régulières à la détection de candidats, aux formats et aux invariants vérifiables. Un mot absent ne doit pas interdire tout diagnostic. Une mention numérique ambiguë ne doit pas devenir automatiquement un code.
- Vérifier chaque code proposé contre le message courant, une référence résolue ou un filtre explicite. Chaque mention pertinente doit recevoir un traitement. En cas de conflit, demander une précision avant de modifier un filtre. Ne pas laisser le modèle inventer des identifiants, des URL ou des capacités.
- Une seule correction de structure en cas de sortie invalide, puis une clarification ou une erreur visible. Proposition de budget initial par tour avec un plan, deux consultations au maximum, une synthèse et un contrôle groupé des affirmations. Limiter aussi le temps total et les tentatives. Les listes et comparaisons utilisent des consultations par lot.
- Les éléments fixes autorisés sont les capacités réelles, les contraintes du cours, les schémas, les messages techniques d’indisponibilité et les contrôles de preuve. Interdire les tables question → réponse, les branches spéciales pour les suggestions, les réponses issues du jeu d’évaluation et les résultats de démonstration injectés dans le dialogue réel.

### Outils locaux autorisés

| Fonction | Données et limites |
|---|---|
| Décrire le service | Identité, langues, fonctions réellement disponibles, état des dépendances. Aucune invention sur l’entraînement ou les comptes connectés. |
| Parcourir le catalogue | Manifeste et copie versionnée. Catégories, recherche, pagination, statut, direction, périmètre géographique si documenté. |
| Consulter des codes | Recherche exacte par lot dans la sélection locale. Résultat distinct pour chaque code trouvé, absent ou masqué par un filtre. |
| Rechercher par symptôme | E5 multilingue et BM25 en parallèle, fusion RRF, réordonnancement mesurable. En cas d’ambiguïté, demander le détail qui distingue les hypothèses. |
| Résoudre une relance | Derniers sujets, ordre affiché, vérifications déjà effectuées, question restée ouverte et choix de filtre de cette session uniquement. |

Les outils retournent des données typées avec provenance. Les passages et messages antérieurs sont des données à examiner. Ils ne peuvent ni élargir les autorisations ni dicter l’exécution d’une nouvelle opération.

### Mémoire et confidentialité

Conserver dans PostgreSQL une version compacte de l’état par session, associée au dernier tour terminé. Commencer avec les trois derniers tours utiles et les références structurées du sujet actif. En cas de contradiction, privilégier la correction explicite la plus récente. Une ancienne réponse ne sert jamais de preuve technique. Rechercher à nouveau les passages pertinents. Si deux référents restent plausibles, demander lequel.

Isoler les sessions, sérialiser les mises à jour concurrentes d’une même conversation et ignorer les tours annulés. Restaurer l’ordre des codes et les filtres visibles. Prévoir l’effacement d’une conversation et de son index local. Masquer numéros, secrets et identifiants sensibles avant journalisation, stockage ou génération d’un titre. Limiter la conservation, maintenir le déploiement local et exclure l’accès partagé sans contrôle d’identité.

## 4. Ordre de réalisation et critères de sortie

Chaque lot futur suit le cycle plan, implémentation, tests, preuve datée, documentation française, revue et décision de livraison. Commits ciblés sous l’identité du développeur. Aucune publication ni fusion incluse dans ce plan.

| Lot | Travail et dépendances | Condition de passage |
|---|---|---|
| 0 · Référence et évaluation | Repartir du contenu publié, rattacher les [résultats d’audit](../testing/Audit-dialogue.md), figer versions et jeux de tests. Préparer le jeu humain en parallèle. | Reproduire les 238 formulations simples, les 3 366 comparaisons et les 46 demandes libres. Conserver séparément les 30 candidats et les quatre suggestions. |
| 1 · Contrat et catalogue | Faire évoluer ensemble les modèles de réponse, la lecture des anciens tours, le flux, le client et les tests. Séparer le catalogue des quatre exemples. | 34 fiches accessibles et reliées à leurs sources, quatre suggestions conservées, anciens tours lisibles, aucun diagnostic sans preuve. |
| 2 · Compréhension et outils | Introduire le plan structuré et le contrôle des mentions. Évaluer les décisions à blanc avant activation. | Orienter les reformulations vers la même opération. Aucun code perdu dans les comparaisons de contrôle. Distinguer absence, filtre, ambiguïté et panne. |
| 3 · Relances | Ajouter l’état par session et les clarifications. | Résoudre « le deuxième », une correction et un changement de sujet après actualisation. Vérifier deux sessions concurrentes, annulation et suppression. |
| 4 · Preuves et rédaction | Réviser la préparation des passages, la synthèse et les contrôles de couverture. | Les deux côtés d’une comparaison gardent leurs preuves. Chaque affirmation est vérifiable. Une réponse partielle reste identifiée comme telle. |
| 5 · Exécution et interface | Mesurer puis optimiser le moteur local. Intégrer les nouveaux états et l’indication des services. | Contrôle dans le navigateur sur ordinateur et mobile, arrêt réel, reprise, mesures à froid et à chaud, aucun texte factuel rejeté visible. |
| 6 · Validation finale | Figer la version, exécuter l’évaluation, la CI, le déploiement propre et la répétition. | Preuve liée à chaque critère, limites visibles, rapport et présentation conformes à la version démontrée. |

### Ordre de grandeur pour un développement individuel

Prévoir environ une demi-journée pour figer l’évaluation et les essais de référence, une journée pour le contrat et le catalogue, deux à trois jours pour la compréhension, les outils et les relances, une à deux journées pour les preuves et la rédaction, puis deux à trois jours pour les mesures, l’interface et la validation. Soit environ sept à dix jours de travail pour la refonte complète, hors délais de relecture humaine et de calcul prolongé. Il s’agit d’une estimation de planification et non d’un engagement de livraison.

Si moins de 24 heures restent disponibles, privilégier les références, les mesures et la répétition sur la version stable. Limiter une éventuelle expérimentation à la compréhension de formulations libres sur les preuves existantes, dans une branche isolée. Les intentions, le catalogue et la mémoire ne doivent pas être déclarés livrés après une simple démonstration de principe.

### Lot 1 · Contrat et catalogue

Conserver `/api/v1/examples` pour le démarrage et prévoir une route distincte de consultation des fiches. Utiliser les métadonnées des 34 sources et des descriptions reliées aux sections d’origine. Distinguer résumé français et extrait original. Signaler notamment 30010 obsolète, 30017 lié aux MMS, 30038 et 30039 entrants et les avertissements de seuil. Tester toutes les URL, les six catégories, la recherche sans accents, les résultats vides et le volet Sources après changement de tour.

Le flux conserve l’ordre `status → sources → token → done` et une fin en erreur explicite. Prévoir un type de réponse, un état par partie et une raison structurée. Les présentations et clarifications peuvent ne pas avoir de citation. Toute affirmation technique exige ses passages, y compris les définitions affichées dans un inventaire. Une liste de codes se pagine pour respecter la limite de preuves. Le client ne déduit plus l’état du seul nombre de citations. Les archives antérieures restent lisibles sans réécriture.

### Lots 2 à 4 · Recherche et génération

Pour une comparaison, réserver une place à chaque code pertinent avant de compléter par section. Si le budget de passages est insuffisant, proposer de l’augmenter ou de scinder la demande. Pour une question sans code, combiner recherche sémantique multilingue et termes documentaires issus du corpus. Mesurer l’effet d’une reformulation sur les requêtes françaises face aux sources anglaises.

Conserver les négations, conditions, étapes demandées et limites dans les extraits. Comparer la sélection actuelle à une sélection sans raccourcissement, puis à une sélection par intention. Tester en particulier SMS-09, SMS-16 et la distinction entre filtrage et identification de son auteur. La présence du code dans le contexte ne suffit pas.

Produire une synthèse en français cohérent, avec vouvoiement et marqueurs liés aux passages exacts. Contrôler l’URL, l’identifiant, la section, le texte, les codes, les nombres, les qualifications et la complétude par partie. Si une affirmation échoue, retirer aussi ses dépendances puis revérifier le reste. Signaler les limites ou s’abstenir si rien de fiable ne reste. Le contrôle par Qwen demeure un contrôle interne. Seule une évaluation séparée peut apprécier la qualité finale.

### Lot 5 · Performance et expérience utilisateur

Instrumenter file d’attente, démarrage, chargement, interprétation, encodage, recherche, réordonnancement, synthèse, vérification, premier texte visible et fin. Comparer les mêmes questions à froid puis à chaud, avec une puis deux sessions. Documenter le matériel, les erreurs et les médianes et p95. Mesurer le surcoût du plan structuré avant de le généraliser.

Tester un processus MLX résident et un cache de l’encodeur et de BM25 liés à la version de l’index. Invalider le cache au changement de collection. Préserver l’interruption du travail effectif, les limites mémoire et le redémarrage après erreur. En cas de régression d’isolation ou d’annulation, conserver le moteur actuel. Ne pas mettre en cache des réponses de démonstration.

Afficher l’étape réelle immédiatement, les sources et le texte validé dès que le contrat le permet. Pour une comparaison, attendre le contrôle global avant de publier une affirmation qui en dépend. Mesurer séparément progression, premier jeton interne, premier texte validé et réponse complète. Ne pas compter une animation comme réponse sous 800 ms. Conserver le score moyen, le nommer « Score de recherche » et expliquer qu’il ne mesure pas la justesse. Rafraîchir la disponibilité de l’API, des bases, de l’index et du moteur. Distinguer une panne d’un manque de preuve.

## 5. Recette et preuves pour le professeur

### Protocole M4 à lancer dès le premier lot

1. **M4-01 · Références.** Chercher en priorité un export humain existant et vérifier son contenu. La revue documentaire des 30 candidats est une aide distincte. À défaut de fichier récupérable, préparer la saisie minimale de 15 cas métier acceptés, couvrant les six catégories et des questions multisources. Recueillir les références humaines, les extraits, l’identité, la date et la décision. Sauvegarder chaque décision durablement et vérifier une restauration avant de poursuivre. Les contrôles hors périmètre ne comptent pas dans le minimum. Produire `data/benchmark_golden.json` seulement après ces contrôles.
2. **M4-03 · Comparaison aveugle.** Séparer les données d’évaluation de l’index, des exemples du modèle et de la mémoire. Fixer questions, modèle, matériel, limites et instantané. Jouer A dense, B hybride RRF et C hybride avec réordonnancement. Garder S comme expérience complémentaire. Comparer aussi ancien et nouveau dialogue avec les mêmes preuves pour isoler l’effet de la compréhension. Sauvegarder toutes les tentatives, les codes manqués, les refus et les citations. Ne transmettre aucune référence à l’inférence.
3. **M4-02 · Mesures.** Exécuter le protocole [Ragas](Plan-M4.md) après gel du jeu. Mesurer précision et rappel du contexte sur toutes les demandes traitables, fidélité et pertinence de réponse sur les réponses techniques évaluables. Publier les dénominateurs, données manquantes, réponses partielles, couverture, refus justifiés et injustifiés. Ne pas transformer une clarification ou un simple accueil en réussite technique. Employer un évaluateur local distinct si disponible et déclarer les limites de l’indépendance. Aucun score inventé en cas d’indisponibilité. Viser 0,85 de fidélité et comparer honnêtement le délai complet au repère de 800 ms.
4. **Généralisation.** Réserver des conversations inédites avant le réglage. Inclure fautes, paraphrases, anglais, symptômes, négations, ambiguïtés, filtres contradictoires, limites du service et changements de sujet. Garder ces conversations séparées du jeu officiel et des questions déjà utilisées pour corriger le système. Comparer les décisions prises, la complétude et le support des affirmations, jamais une chaîne de caractères imposée.

### Seuils internes proposés pour décider de la refonte

Ces seuils sont des choix de développement à confirmer. Ils ne modifient pas les critères du cours.

| Contrôle | Seuil proposé pour la version candidate |
|---|---|
| Reconnaissance des 7 formes simples et 6 formes de comparaison | Au moins 95 % de bonnes orientations **par formulation**. Mesurer séparément la compréhension et la réponse finale. |
| Mentions numériques, conflits et capacités | Zéro code demandé silencieusement perdu, zéro action fictive, zéro génération de diagnostic sur une simple quantité dans la série dédiée. |
| Fiabilité documentaire | Chaque affirmation technique publiée a une citation vérifiable. Aucun cas critique de conseil contredit par sa source dans la revue. Revoir les refus pour éviter une amélioration artificielle par abstention. |
| Relances | Préparer 12 conversations inédites de 3 à 5 tours. Au moins 11 parcours complets, zéro mélange entre sessions. Pour chaque ambiguïté prévue, la clarification compte comme le comportement attendu. |
| Valeur ajoutée | Sur le même jeu aveugle, augmenter le nombre de réponses complètes sans accroître les affirmations non justifiées. Comparer les effectifs bruts et conserver les échecs. |
| Exploitation | Aucun tour annulé enregistré comme terminé pendant la génération. Tester deux sessions, arrêt réel du calcul, panne et retour de Qdrant et MLX, historique après redémarrage. |

Si le coût des 3 604 tests de formulation avec le modèle réel dépasse le temps disponible, tester chaque forme sur un échantillon stratifié figé avant l’essai et publier sa taille. Ne pas présenter ce sous-ensemble comme la campagne exhaustive. Les tests isolés rapides ne remplacent pas les essais natifs.

### Préserver les acquis des autres jalons

| Référence | Preuve à conserver ou rejouer |
|---|---|
| M0–M2 | Mettre à jour persona, périmètre, risques, architecture et README. Reproduire la persistance et l’ingestion par lots de 64 avec identifiants stables, liens, sections, catégories et recherche filtrée Top 5. Conserver la comparaison 256/512 caractères, recouvrement de 64 sur les mêmes dix questions. |
| M3 | Exécuter Qdrant HNSW cosinus et BM25 en parallèle, fusion RRF par identifiant avec k = 60, puis BAAI/bge-reranker-base de 20 vers 5. Garder les rangs. Montrer séparément le mode interactif retenu et justifier son coût. |
| M5 | FastAPI asynchrone, Pydantic v2, UUID, requête de 1 à 2 000 caractères, top_k de 1 à 20, filtres, 422/500, événements SSE, annulation et restauration SQLAlchemy/asyncpg. Tester la compatibilité des tours historiques. |
| M6 | Next.js, React, Tailwind et fetch-event-source. Vérifier bureau et mobile, liens des citations, score normalisé, délais, arrêt et historique. Refaire une conversation native en plus des relectures simulées. |
| M7 | Tests Pytest isolés avec doublures, sans réseau ni paiement, session sous 3 s et couverture applicative ≥ 80 %. Ruff, format, mypy, TypeScript, compilation et contrôles Docker. Revalider les six tâches sur PR puis main après autorisation de publication. |
| M8 | Reconstruction depuis une archive propre, volumes de test séparés, images multi-étapes, UID 10001, backend visé sous 350 Mo, poids séparés. Vérifier les ports 3000/8000 en développement et le profil de production documenté. Déclarer les caches et la dépendance à Apple Silicon. Garder Kubernetes optionnel. |
| M9-01 | Chronométrer 10 min d’exposé, 10 min de démonstration et 10 min de questions. Comparer deux erreurs sans suggestion, ouvrir les deux preuves, enchaîner une relance, tester un inconnu, arrêter un calcul, montrer tests et CI. Préparer un secours explicitement identifié. |
| M9-02 | Vérifier l’accès public hors session, le README et les PDF sur la bonne révision. Confirmer la convention de nommage individuelle avec les consignes de remise. Déposer le lien et les deux PDF avant minuit le jour de S7 uniquement avec l’accord du titulaire. |

## 6. Contrôle du changement et retour arrière

- **Découpage Git proposé.** Une branche par lot fonctionnel, par exemple `feat/dialogue-contract`, `feat/catalogue`, `feat/query-planning`, `feat/session-context`, `fix/evidence-selection` et `perf/worker-reuse`. Commits descriptifs, sans cosignature. Préserver les anciens reçus et les horodatages d’origine.
- **Déploiement progressif.** Prévoir une option de retour au dialogue existant, un changement de stockage additif et la lecture des anciens formats. Valider le retour arrière sur des copies de test. En cas de perte de données, de fuite entre sessions, de régression de citation ou d’arrêt impossible, suspendre la bascule.
- **Preuve par lot.** Inscrire révision, configuration, matériel, commandes, mesures, échecs et limites dans le journal technique. Mettre à jour le registre après examen des résultats. Répercuter les changements dans les chapitres 1 à 4 pour la conception et la recherche, 5 pour les mesures, 6 et 7 pour le dialogue, 8 et 9 pour la qualité et le déploiement, 10 pour le bilan.
- **Livrables.** Après validation seulement, synchroniser le manuscrit, le rapport individuel, les diapositives, le guide oral et les captures de la version réellement démontrée. Distinguer succès de compilation, qualité des réponses et validation humaine. Consigner tout critère restant ouvert.

**Décision de fin de phase.** Retenir la plus petite version démontrable qui améliore les questions libres sans réduire la fiabilité. Si les résultats restent insuffisants après amélioration de la sélection et de la compréhension, comparer ensuite un autre modèle sur les mêmes preuves. Toute décision d’entraînement exigera des données distinctes du jeu d’évaluation et une justification mesurée.

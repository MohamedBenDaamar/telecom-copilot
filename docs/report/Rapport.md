**twilioCopilot** · Projet fédérateur individuel · BI-AI-3

Mohamed BEN DAAMAR · Décembre 2026

# 1. Diagnostiquer un échec de livraison SMS

Un technicien de premier niveau reçoit deux tickets. Dans les deux cas, le destinataire indique que le SMS n’est jamais arrivé. Le premier ticket mentionne 30003, le second 30007. La plainte est la même, mais la première vérification change. Une réponse utile doit identifier cette différence, conserver l’incertitude du diagnostic et permettre de vérifier le conseil dans la documentation.

## Deux codes, deux décisions

| Code Twilio | Ce que le code indique | Premier contrôle documenté |
| --- | --- | --- |
| 30003 | Le téléphone du destinataire est indisponible sur le réseau de l’opérateur. | Vérifier que le téléphone est allumé et reçoit un signal suffisant. |
| 30007 | Twilio ou l’opérateur a filtré le message. Le code seul ne permet pas d’identifier lequel. | Vérifier la conformité de l’usage aux règles de messagerie applicables. |

Pour le second ticket, le contrôle de conformité aide à examiner les causes possibles. Il ne confirme pas à lui seul le sort d’un envoi précis. Cette distinction entre ce que l’on observe et ce que l’on recommande sert de fil conducteur à l’évaluation.

## Périmètre de la solution

twilioCopilot aide le support à consulter une sélection de fiches Twilio en anglais. L’interface et les exemples sont en anglais. Le moteur vise la langue de la question et utilise l’anglais si la détection échoue. Le système n’a accès ni au compte du client ni à ses journaux de livraison. Il n’envoie aucun message. Le technicien conserve la responsabilité du diagnostic et des actions sur le réseau.

J’ai cherché à déterminer dans quelles conditions le système retrouve les instructions utiles et les restitue avec une citation vérifiable. Pour y répondre, je distingue le classement des fiches, la sélection des extraits et le sens de la réponse finale.

> Twilio, fiches 30003 et 30007, sections Description et Possible solutions. Instantané du 24 décembre 2026, deployment/twilio.json.

# 2. Le moteur natif et les services Docker

L’application associe une interface web et une API asynchrone à un moteur d’inférence sur le Mac. Cette séparation permet à l’API de rester disponible pendant le calcul. Elle introduit aussi une dépendance matérielle qui conditionne la reproduction de la démonstration.

## Du navigateur au modèle

| Composant | Responsabilité | Emplacement |
| --- | --- | --- |
| Next.js 14 et React | Recueillir la question, afficher les étapes, les réponses et les sources. | Docker, port 3000 |
| FastAPI et Pydantic v2 | Valider les paramètres, gérer le flux et transmettre les interruptions. | Docker, port 8000 |
| Moteur de conversation | Encoder la demande, combiner les classements et contrôler les propositions de Qwen. | Mac, port 18768 |
| Qdrant | Conserver les vecteurs et les passages associés à leurs métadonnées. | Docker, accès local sur 16333 |
| PostgreSQL | Conserver les tours terminés, les paramètres et les citations. | Réseau Docker interne |

## Deux chemins distincts

Lors de l’indexation, un conteneur ponctuel lit les fiches figées et publie une collection après vérification. Lors d’une consultation, FastAPI réserve une connexion au moteur natif. Pour un diagnostic, le moteur interroge la collection publiée, classe les passages et demande à Qwen3-4B de formuler des affirmations sourcées. Une demande de catalogue suit un chemin distinct. Les tests isolés utilisent les ports 23000 et 28000 pour préserver les installations existantes.

Ce choix exploite Metal sur Apple Silicon. Le moteur reste extérieur à Docker et doit fonctionner en même temps que les quatre services permanents. L’API distingue la vie de son propre processus de la disponibilité de toute la chaîne. Le chapitre 9 décrit l’essai de panne qui vérifie cette distinction.

> Configuration de production, docker-compose.prod.yml. Implémentation, app/api/routes/chat.py, scripts/chat_worker.py et scripts/production.py.

# 3. Constituer et découper le corpus

Le 24 décembre 2026, la collecte a figé 34 fiches publiques du dictionnaire Twilio. Cette sélection ne couvre pas tout le dictionnaire. Le catalogue recense cinq fiches de destination, quatre de filtrage, dix liées à l’expéditeur, six à la capacité, trois au compte et six au message. Les 102 sections conservent leur URL d’origine. Le script de découverte conserve les nouvelles fiches candidates dans une collection distincte. Aucune extension du corpus ni réponse de référence ne figure dans les 239 passages évalués.

## Préserver l’identité d’un passage

Le découpage respecte les limites de section. Deux passages voisins se recouvrent sur 64 caractères. Le titre et le nom de section précèdent le contenu lors de l’encodage. Le modèle multilingue E5 produit des vecteurs normalisés de 384 dimensions. Qdrant les compare par similarité cosinus.

Un identifiant déterministe dépend du contenu et de ses métadonnées. L’indexeur écrit au plus 64 points à la fois. Avant de modifier l’alias sms_current, il relit toutes les pages de la collection et compare chaque identifiant et chaque contenu à l’instantané prévu.

## Choisir la taille des passages

| Taille maximale | Passages | Rappel à 5 | MRR à 5 | Recherche médiane |
| --- | ---: | ---: | ---: | ---: |
| 256 caractères | 239 | 0,80 | 0,80 | 4,052 ms |
| 512 caractères | 139 | 0,75 | 0,80 | 3,029 ms |

Sur dix questions de développement, chaque configuration a reçu une requête de préchauffage puis trois répétitions par question. Ces temps incluent l’échange avec Qdrant sur un hôte Ubuntu x86-64. Ils excluent l’encodage et la génération.

Le découpage court représente cent points supplémentaires. Son avantage de cinq points de rappel tient à Q06. Les deux index trouvent 30023 au premier rang, mais seul le découpage court retrouve aussi 30022. Cela explique pourquoi le rang du premier résultat utile ne départage pas les configurations. J’ai retenu la limite de 256 caractères.

> Catalogue, data/sources.csv. Essai de segmentation M2, docs/benchmarks/m2.json. Les dix questions figurent dans data/retrieval_eval.json.

# 4. Pourquoi fusionner deux classements ?

La recherche dense rapproche le sens de la question des descriptions en anglais. BM25 exploite les mots et les codes exacts. Pour une demande sur une file saturée, le code 30001 permet ainsi de distinguer la fiche recherchée d’autres incidents de capacité.

## Une mesure de couverture et une mesure de rang

Pour chaque question, le rappel à cinq est la proportion des fiches attendues qui figurent dans les cinq premiers passages. Le MRR à cinq donne la moyenne de l’inverse du rang du premier passage pertinent. Une absence vaut zéro. Lorsqu’il faut deux codes, classer le premier en tête peut donc masquer la perte du second.

Les deux recherches s’exécutent en parallèle. La fusion RRF additionne, pour chaque identifiant, les contributions 1 / (60 + rang) des listes où il apparaît. Le modèle BGE de réordonnancement évalue ensuite les vingt premiers candidats au maximum dans la version actuelle.

| Essai M3 sur dix questions | Rappel à 5 | MRR à 5 |
| --- | ---: | ---: |
| Recherche dense seule | 0,90 | 0,82 |
| Recherche dense et BM25 avec RRF | 1,00 | 0,95 |
| Fusion puis réordonnancement BGE | 0,90 | 1,00 |

## Un meilleur premier rang peut coûter une fiche

BGE place un passage utile en tête des dix classements. En revanche, il perd 30005 pour Q03 et 30022 pour Q06. Sa durée médiane atteint 1 629 ms sur le conteneur ARM64, modèle déjà chargé. À elle seule, cette étape dépasse le repère de 800 ms.

La version actuelle utilise BGE. Pour une comparaison, elle classe les extraits par fiche puis alterne les codes et privilégie un début de section disponible. Le modèle reçoit jusqu’à cinq passages par défaut. Aucun filtre final ne supprime une section d’après son titre. Le tableau M3 décrit une expérience antérieure à cette sélection.

> Expérience de recherche hybride, docs/benchmarks/m3.json. Protocole et contrôles par question, docs/testing/M3.md.

# 5. Comment une réponse obtient ses citations

Le moteur distingue la demande de catalogue, le diagnostic et la clarification. Il masque les données sensibles reconnues avant de planifier la réponse. Pour une recherche, il peut reformuler la demande en anglais. Le serveur contrôle les identifiants, les filtres et les références aux tours antérieurs.

## Une vérification en deux temps

Qwen3-4B propose des affirmations reliées aux passages retenus. Le serveur refuse les références inconnues ou ambiguës. Le modèle examine ensuite chaque affirmation avec ses citations. Quand une affirmation échoue, le système la retire avec les citations devenues inutiles.

Le modèle examine aussi la réponse restante dans son ensemble. Il vérifie qu’elle couvre les sujets demandés et documentés. Le serveur autorise au plus une nouvelle tentative. Faute de réponse complète, il peut s’abstenir. Le contrôle du sens peut se tromper, même lorsque le code et le lien sont valides.

## Les quatre cas à revoir

| Cas | Situation initiale | Information attendue | Résultat | Source |
| --- | --- | --- | --- | --- |
| SMS-04 | Refus | Numéro inconnu | Reprise | 30005 |
| SMS-09 | Refus | Journaux et suivi | Reprise | 30006 |
| SMS-13 | Deux codes incomplets | Signal et règles | Reprise | 30003, 30007 |
| SMS-15 | Deux codes incomplets | Format et règles | Reprise | 30005, 30007 |

Pour SMS-04 et SMS-09, les preuves figuraient déjà dans la sélection. Pour SMS-13 et SMS-15, des instructions manquaient dans les passages retenus. Le dernier essai reproduit les quatre réponses du test ciblé et leurs sources. La comparaison de sens retrouve les points demandés par le relecteur.

> Contrôle des affirmations et de la réponse, app/generation.py et app/inference/conversation.py. Traces des quatre cas, docs/benchmarks/sms-en, fichiers Retest et Checkpoint.

# 5.1. Que mesurent les 27 questions en anglais ?

Chaque question démarre sans historique. Le modèle reçoit la demande et au plus cinq extraits. Les réponses attendues et les avis du relecteur restent hors de ses entrées. Les chiffres suivants décrivent des cas connus pendant le développement.

| Indicateur | Première série | Dernière série |
| --- | ---: | ---: |
| Réponses techniques | 22 sur 27 | 26 sur 27 |
| Abstentions | 4 | 0 |
| Réponses générales | 1 | 1 |
| Extraits attendus retrouvés en entier | 40 sur 53 | 43 sur 53 |
| Fidélité Ragas sur les réponses notées | 0,437 sur 21 | 0,562 sur 26 |
| Fidélité sur les 21 mêmes questions | 0,437 | 0,494 |

## Avis du relecteur et mesure automatique

Le premier fichier contient 23 avis « Correct » et quatre demandes de révision. Le relecteur a accepté la clôture après la reprise des quatre cas. Cette décision porte sur la phase. Le dossier ne contient pas 27 nouveaux verdicts individuels sur les dernières réponses. SMS-08, classé correct au départ, reçoit encore un message général sans recherche.

Ragas 0.2.15 utilise Qwen2.5-3B pour décomposer une réponse et vérifier ses affirmations face à tous les passages retenus. Sa moyenne reste sous la cible de 0,85. Le juge a atteint sa limite de sortie deux fois sur l’ancienne réponse SMS-22. Les moyennes excluent ce résultat absent. Sur SMS-05, il a transformé un conseil de vérification en diagnostic. Sur SMS-24, il a accepté des causes possibles présentées comme certaines.

Les deux premières campagnes françaises ont obtenu 13 puis 17 réponses et une fidélité de 0,519 puis 0,353. Les questions et les consignes ont changé depuis. Ces valeurs ne mesurent pas une progression directe vers le résultat anglais.

> Traces et jugements par affirmation, docs/benchmarks/sms-en/TelecomCopilot-SMS-Checkpoint.json. Historique français, docs/testing/Dialogue-audit.md.

# 6. Ce que le navigateur reçoit et conserve

L’interface envoie la question à FastAPI. La requête peut préciser une session, une catégorie, un code et une limite de 1 à 20 passages. Le serveur vérifie les paramètres avant de démarrer le flux. Il refuse une question vide ou de plus de 2 000 caractères.

## Une réponse contrôlée avant affichage

| Événement SSE | Ce que le navigateur reçoit lors du diagnostic mesuré |
| --- | --- |
| status | L’état du calcul, de la préparation au contrôle du texte. |
| sources | Les passages cités par la réponse finale. |
| token | Le texte contrôlé en un seul envoi, sans brouillon public. |
| done | L’identifiant du tour, le classement et les temps du serveur après enregistrement. |

Le protocole sait aussi transmettre un brouillon si un moteur en produit un. Pour le diagnostic testé, le navigateur affiche une progression avant le premier texte. Un ancien test attendait l’apparition d’un brouillon et a expiré après 180 secondes. Le contrôle complémentaire a vérifié l’ordre réel des événements, le contenu affiché et l’historique PostgreSQL.

## Que se passe-t-il quand le technicien interrompt une demande ?

Pendant une réponse, une seconde demande et une suppression concurrente de la même conversation renvoient HTTP 409. L’essai applicatif a vérifié l’arrêt pendant le chargement puis pendant la génération. Aucun des deux essais n’a ajouté de tour incomplet. Après le second arrêt, Python a signalé le nettoyage d’un sémaphore. Cette observation seule ne démontre pas une fuite persistante.

PostgreSQL conserve les tours terminés, leurs paramètres et leurs citations. Le navigateur conserve notamment des identifiants de session et les mesures locales. La suppression confirmée d’une conversation de test a laissé l’autre intacte.

> Contrat, app/api/routes/chat.py et app/repositories/history.py. Essai applicatif isolé, docs/benchmarks/deployment-en/application.html.

# 7. Vérifier le conseil dans la fiche Twilio

SMS-13 demande la signification de 30003 et de 30007 ainsi que le premier contrôle à réaliser pour chaque erreur. Sur la pile de production isolée, le navigateur a reçu une réponse technique accompagnée de cinq citations distinctes.

![Réponse et sources dans Chromium](../benchmarks/deployment-en/branded/first.png)
Figure 1. Comparaison SMS-13 du 26 décembre 2026. Le volet de droite permet de lire les passages.

## Des citations que le technicien peut ouvrir

Pour 30003, C1 décrit le téléphone indisponible et C4 conseille de vérifier l’alimentation et le signal. Pour 30007, C3 décrit le filtrage et C5 demande de vérifier les règles de messagerie. C2 apporte une cause possible pour 30003.

Le test ouvre chaque citation, compare le texte à celui de Qdrant et vérifie l’adresse Twilio. Le pourcentage affiché exprime la pertinence que BGE attribue au passage. Il ne représente ni la probabilité d’une cause ni la justesse du diagnostic. La lecture de la source reste nécessaire.

> Capture, réponse et extraits, docs/benchmarks/deployment-en/branded/first.png et first.json. Vérification dans Chromium, tests/release_check.cjs.

# 7.1. Une comparaison sensible à la formulation

Deux phrases en anglais demandent le sens des mêmes codes et les premiers contrôles. Le bouton « Compare two codes » envoie la première. Le cas SMS-13 précise que deux envois ont échoué et demande les vérifications pour chacun.

## Résultats avant le changement de nom

| Parcours | Citations | Observation |
| --- | ---: | --- |
| Application isolée, bouton de comparaison | 4 | Réponse complète en 65,07 s. |
| Production isolée, même bouton | 0 | Deux abstentions sur deux essais malgré cinq passages à chaque fois. |
| Production isolée, SMS-13 | 5 | Premier texte à 62,11 s. Fin du tour à 62,14 s. |

La série de production a utilisé une collection reconstruite dans un volume distinct. Le même bouton a fonctionné sur l’installation applicative précédente. Les essais ne permettent pas d’attribuer l’écart à une seule cause. Les deux abstentions de production portent le motif interne « empty_generation ».

## Temps d’attente et portée du résultat

Pour SMS-13, la réponse complète arrive presque en même temps que le premier texte, car la vérification précède la publication. Les 62,14 secondes décrivent ce tour précis. Elles ne constituent ni une moyenne ni une garantie de service. Le repère de 800 ms pour le premier contenu visible reste hors d’atteinte sur cet exemple.

Les 27 questions anglaises mesurent le moteur seul. Leur durée médiane de 32,68 secondes exclut le trajet complet dans le navigateur. Une comparaison directe mélangerait des demandes et des mesures différentes.

> Résultats du bouton, docs/benchmarks/deployment-en/starter.json et application.html. Mesures Chromium, first.json. Médiane du moteur, bilan Checkpoint.

# 8. Quelles vérifications le logiciel a-t-il passées ?

Les essais distinguent trois situations. Les tests automatisés isolent les composants du réseau. Le navigateur peut recevoir un incident simulé. Les essais de bout en bout interrogent le véritable moteur local. Chacun répond à une question différente.

## Résultats du 26 décembre 2026

| Vérification | Résultat et portée |
| --- | --- |
| Suite Python complète | 334 tests réussis, 3 ignorés, un avertissement de dépendance. |
| Couverture du code applicatif | 88,27 % des instructions de app, pour une cible de 80 %. |
| Durée locale sous couverture | De 2,69 à 2,93 s après précompilation. Le seuil de 3 s concerne la session Pytest. |
| Contrôles statiques | Ruff et mypy passent. Le contrôle de types et la construction Next.js passent aussi. |
| API en conditions réelles | 18 contrôles réussis, dont les liens du catalogue et le rejet des requêtes invalides. |

Sur GitHub, la suite échoue au contrôle de durée sur b77078c avec 3,470 s. Après précompilation des modules, elle passe sur 5c5d8d7 en 2,481 s avec les mêmes tests et la même couverture. Sur trois archives locales, la médiane de Pytest est de 2,71 s. En incluant la préparation et le lancement, le processus prend de 3,53 à 3,80 s. Les 18 contrôles API précèdent le changement de nom.

## Incidents et reprise

Le navigateur affiche une erreur exploitable quand le serveur refuse des paramètres ou quand le moteur est arrêté. Une coupure réseau, un flux incomplet et une erreur pendant le flux ont aussi été simulés. Chaque essai a envoyé une seule requête.

Deux hypothèses de l’ancien test navigateur ne correspondent plus à l’interface. Il attend un brouillon public et son sélecteur de catégorie trouve deux champs. Les contrôles séparés ont visé le champ visible et le texte validé. Le test historique demande encore une mise à jour.

> Preuves dans docs/benchmarks/deployment-en, fichiers application.html, ci-python.txt et python-clean.txt. Seuils dans .github/workflows/ci.yml. Méthode, docs/testing/Production-EN.md.

# 9. Reproduire le déploiement et vérifier la reprise

Le déploiement associe Docker Desktop et un moteur MLX sur Mac Apple Silicon. La recette utilise deux volumes neufs, un projet Compose distinct et des poids déjà disponibles. Les cinq images exécutent leur service sous l’utilisateur 10001. Docker affiche 278 Mo pour le backend, sous la cible de 350 Mo. Les poids restent sur le Mac.

## Un contrôle de santé positif peut masquer une panne

Le premier démarrage a pris environ 40 secondes pour la construction puis 29 secondes pour les services, avec les caches disponibles. Le contrôle initial des modèles a réussi. La première demande a pourtant échoué. Après le chargement de BGE, le processus de conversation cherchait Qwen dans un autre répertoire. Aucun tour n’a été enregistré.

Le correctif a40a790 transmet au nouveau processus le cache vérifié au démarrage. Un test reproduit l’échec avant le correctif. Les 14 tests de production passent ensuite. Lorsque le moteur est arrêté, /health répond 200 tandis que /ready répond 503.

## La même conversation après chaque opération

| Opération | Historique PostgreSQL | 239 passages Qdrant |
| --- | --- | --- |
| Redémarrage des quatre services | Identique | Identiques |
| Recréation sur les mêmes volumes | Identique | Identiques |
| Réindexation isolée | Identique | Identiques |
| Reconstruction depuis bb49946 | Identique | Identiques |

Chaque lecture a retrouvé la réponse SMS-13 et ses cinq citations sans envoyer de nouvelle question. Les empreintes portent sur le tour complet et sur les identifiants et contenus des passages. Elles ne comparent pas les vecteurs numériques. La pile de développement sur 13000 et 18000 a signalé son moteur indisponible. Elle est restée inchangée.

Après le changement de nom en 4b34339, un nouvel essai SMS-13 a pris 56,70 s, avec cinq citations. Au redémarrage, les deux empreintes sont restées identiques. Le dossier branded conserve cette seconde série séparément.

> Preuves dans docs/benchmarks/deployment-en, fichiers first, restart, recreate, reindex et archive au format JSON. Images Docker, images.json. Protocole, docs/testing/Production-EN.md.

# 10. Ce que le support peut conclure

Face à deux SMS non livrés, le technicien peut retrouver les vérifications documentées et ouvrir les extraits qui les motivent. Dans la comparaison SMS-13, il commence par le téléphone et le signal pour 30003. Pour 30007, il examine les règles de messagerie. Il lui reste à consulter les données de l’envoi pour établir ce qui s’est effectivement passé.

## Trois limites observables

La présence d’une information dans le corpus ne garantit pas sa sélection. Pour SMS-08, le routeur demande une clarification sans consulter l’index. La fiche 30006 indique pourtant de ne pas renvoyer le même SMS à une ligne fixe confirmée. Pour SMS-21, les cinq passages ne couvrent pas les contrôles américains de marque et de campagne 10DLC.

Une citation exacte peut aussi accompagner une conclusion trop forte. Pour SMS-24, la documentation énumère plusieurs motifs de suspension. Le chatbot les présente comme des faits sur le compte, alors qu’il ne dispose pas de ses journaux. Le juge automatique lui donne pourtant la note maximale.

Enfin, le temps d’attente et les deux abstentions sur la suggestion de comparaison limitent la démonstration en direct. Les contrôles de reprise valident la conservation d’un cas réel, sans établir la fiabilité de toutes les formulations.

## Traçabilité et portée

Le dossier distingue les campagnes historiques, le test anglais du moteur et la recette dans le navigateur. Git conserve les versions antérieures. Les fichiers en attente ont été regroupés par tâche lors de leur sauvegarde. Les dates de ces commits indiquent la mise en historique et ne permettent pas de dater chaque modification initiale.

Pour une prochaine évaluation, il faudra réserver des formulations inédites, relever les décisions humaines pour chaque nouvelle réponse et mesurer les temps sur plusieurs répétitions. L’élargissement du corpus exigera une nouvelle campagne sur la collection retenue.

> Écarts documentés dans le bilan anglais SMS-08, SMS-21 et SMS-24. Registre des preuves et des révisions, docs/testing/Production-EN.md. Guide de démonstration, docs/defense/Guide.md.

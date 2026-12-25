**TelecomCopilot** · Projet fédérateur individuel · BI-AI-3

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

TelecomCopilot aide à consulter en français la documentation publique anglaise de Twilio sur les SMS sortants. Le système n’a accès ni au compte du client ni à ses journaux de livraison. Il n’envoie aucun message. Le technicien conserve la responsabilité du diagnostic et des actions sur le réseau.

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

Lors de l’indexation, un conteneur ponctuel lit les fiches figées et publie une collection après vérification. Lors d’une consultation, FastAPI réserve une connexion au moteur natif. Celui-ci interroge la collection publiée et reconstruit le contexte dans les sections d’origine. Qwen3-4B produit ensuite des propositions en français que le système contrôle avant diffusion.

Ce choix exploite Metal sur Apple Silicon. Le moteur reste extérieur à Docker et doit fonctionner en même temps que les quatre services permanents. L’API distingue la vie de son propre processus de la disponibilité de toute la chaîne. Le chapitre 9 décrit l’essai de panne qui vérifie cette distinction.

> Configuration de production, docker-compose.prod.yml. Implémentation, app/chat.py, scripts/chat_worker.py et scripts/production.py.

# 3. Constituer et découper le corpus

Le corpus comprend 34 fiches réparties entre six familles d’incidents. Le catalogue recense cinq fiches de destination, quatre de filtrage, dix liées à l’expéditeur, six à la capacité, trois au compte et six au message. Les 102 sections conservent leur URL d’origine. Les questions de développement et leurs réponses restent hors de l’index.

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

La recherche dense rapproche les symptômes en français et les descriptions en anglais. BM25 exploite les mots et les codes exacts. Pour une demande sur une file saturée, le code 30001 permet ainsi de distinguer la fiche recherchée d’autres incidents de capacité.

## Une mesure de couverture et une mesure de rang

Pour chaque question, le rappel à cinq est la proportion des fiches attendues qui figurent dans les cinq premiers passages. Le MRR à cinq donne la moyenne de l’inverse du rang du premier passage pertinent. Une absence vaut zéro. Lorsqu’il faut deux codes, classer le premier en tête peut donc masquer la perte du second.

Les deux recherches s’exécutent en parallèle. La fusion RRF additionne, pour chaque identifiant, les contributions 1 / (60 + rang) des listes où il apparaît. Le modèle BGE de réordonnancement évalue ensuite les vingt premiers candidats dans la variante expérimentale.

| Essai M3 sur dix questions | Rappel à 5 | MRR à 5 |
| --- | ---: | ---: |
| Recherche dense seule | 0,90 | 0,82 |
| Recherche dense et BM25 avec RRF | 1,00 | 0,95 |
| Fusion puis réordonnancement BGE | 0,90 | 1,00 |

## Un meilleur premier rang peut coûter une fiche

BGE place un passage utile en tête des dix classements. En revanche, il perd 30005 pour Q03 et 30022 pour Q06. Sa durée médiane atteint 1 629 ms sur le conteneur ARM64, modèle déjà chargé. À elle seule, cette étape dépasse le repère de 800 ms.

J’ai donc choisi la fusion sans BGE pour la conversation. Pour une comparaison explicite, le moteur répartit les places entre les codes et privilégie les débuts de sections utiles. M2 et M3 sont deux campagnes distinctes. Leurs résultats denses diffèrent et ne servent pas à attribuer un gain causal à un seul paramètre.

> Expérience de recherche hybride, docs/benchmarks/m3.json. Protocole et contrôles par question, docs/testing/M3.md.

# 5. Génération et qualité des réponses

Qwen3-4B reçoit la question et des passages identifiés. Le modèle propose des affirmations associées à leurs sources. Les contrôles rejettent notamment les citations absentes, les codes mal associés et certaines comparaisons incomplètes. Si les preuves restent insuffisantes, le système s’abstient. Ces contrôles automatiques laissent subsister des erreurs de sens.

## Une revue technique sur 120 essais historiques

La campagne compare quatre modes sur les mêmes 27 demandes traitables et trois contrôles hors périmètre. Les quatre modes se sont abstenus sur les trois contrôles. Le tableau répartit les 27 autres cas pour chaque mode. Les 67 réponses produites ont fait l’objet d’une revue technique assistée par modèle, sans décision humaine.

| Mode | Complètes | Partielles | À corriger | Abstentions |
| --- | ---: | ---: | ---: | ---: |
| A. Dense | 5 | 8 | 3 | 11 |
| B. Fusion RRF | 8 | 8 | 2 | 9 |
| C. Fusion et BGE | 8 | 3 | 4 | 12 |
| S. Priorité par section | 11 | 5 | 2 | 9 |

Les modes B et S ont répondu à 18 demandes chacun. La revue juge complètes 11 réponses de S et 8 de B. Les cas résolus diffèrent. Quatre réponses gagnées compensent quatre nouveaux refus. Ce petit jeu a déjà guidé le développement et le moteur a changé depuis ces essais. L’écart ne permet donc pas de conclure à une supériorité générale de S.

## Ce que les contrôles ont laissé passer

Dans SMS-10, une réponse du mode C attribue le filtrage à l’opérateur alors que la source envisage également Twilio. Dans SMS-25, les quatre modes expliquent le prix et les caractères spéciaux, mais omettent que le code est obsolète. La présence d’une citation valide ne suffit donc pas pour conclure à la complétude.

> Revue technique, docs/testing/M4-evaluation.md, section 1. Annotations, docs/review/M4-diagnostic.csv. Résultats, docs/benchmarks/m4-technical-review.json.

# 5.1. Où disparaît une instruction utile ?

Une deuxième expérience isole la préparation des preuves dans la version de production. Elle compare la liste de cinq passages au contexte effectivement préparé pour Qwen. La recherche dense utilise un calcul cosinus exhaustif sur CPU à la place de Qdrant. Ce rejeu ne génère aucune nouvelle réponse.

| Mesure sur les 27 demandes traitables | Cinq passages | Contexte réduit |
| --- | ---: | ---: |
| Toutes les fiches attendues présentes | 27/27 | 27/27 |
| Occurrences intégrales des extraits | 46/51 | 36/51 |
| Tous les extraits de la question intacts | 24/27 | 17/27 |

Les 51 occurrences correspondent à 43 extraits distincts dans 16 fiches. Plusieurs questions utilisent le même passage. Le contrôle vérifie la présence du texte intégral dans la bonne section. Il peut donc signaler une perte alors qu’une phrase plus courte suffit encore.

## Deux exemples expliquent la différence

Dans SMS-10, la phrase conservée mentionne toujours les deux acteurs susceptibles de filtrer un message. Dans SMS-09, en revanche, la sélection remplace le passage sur les journaux et StatusCallback par une consigne sur Lookup. Le code reste correct, mais le modèle perd l’action nécessaire pour suivre l’événement.

La priorité est de conserver la phrase qui répond à l’intention précise de la question, puis de vérifier les conditions qui l’accompagnent. Cette modification devra faire l’objet d’un nouvel essai sur des demandes distinctes.

## Évaluation officielle en attente

La revue documentaire assistée par modèle a retrouvé les 51 extraits dans 16 fiches publiques Twilio. Elle retient 24 questions métier et les trois contrôles de refus. Les cas SMS-06, SMS-13 et SMS-15 demandent une reformulation. Ces décisions portent sur les questions et leurs références. Elles ne mesurent pas la qualité des réponses de Qwen.

Le 25 décembre, j’ai accepté 27 références SMS couvrant les six catégories. Les trois autres demandes concernent le Web. Certaines réponses dépassent les extraits ou omettent un contrôle. Ces écarts peuvent fausser les quatre scores Ragas, encore à mesurer.

> Rejeu du sélecteur, docs/benchmarks/m4-chat-retrieval.json. Revue des questions et sources, docs/review/Evaluer-Web.html. Décisions, docs/review/M4-relecture-individuelle.md.

# 6. Livrer une réponse vérifiée

Le navigateur transmet la question par POST sur /api/v1/chat/stream. L’API valide une question non vide de 2 000 caractères au plus, un identifiant de session UUID s’il est fourni, les filtres et un nombre entier de passages compris entre 1 et 20. Elle crée un identifiant par requête pour rapprocher les événements du navigateur, du moteur et de la base.

## Publication du brouillon dans la V2

| Événement SSE | Contenu visible pour le technicien |
| --- | --- |
| status | La recherche commence, puis le modèle se charge et prépare la réponse. |
| token | Les fragments du modèle sont provisoires pendant la génération. |
| sources | Les citations vérifiées deviennent disponibles. |
| correction | Si le texte change, le client remplace le brouillon intégralement. |
| done | Le serveur confirme l’enregistrement du tour et fournit les durées. |

Une entrée invalide produit une réponse HTTP 422. Si le moteur est indisponible avant l’ouverture du flux, l’API renvoie une erreur 500 générique. Après l’envoi des en-têtes, l’événement error termine un flux en échec. Le navigateur évite les nouvelles tentatives automatiques pour ne pas doubler le traitement.

## Concurrence et annulation

Dans la version M5, chaque connexion possédait son propre processus de calcul. Le superviseur autorise deux calculs simultanés. Lors d’un essai avec deux demandes, la sonde de vie a répondu en 12,276 ms. Les deux diagnostics ont pris 31,238 s et 42,312 s. Ce contrôle illustre la disponibilité de la boucle asynchrone sous deux requêtes. Il ne mesure pas le débit en forte charge.

Le bouton Arrêter ferme la connexion. Le moteur retire une requête en attente ou interrompt le processus actif puis libère sa place. PostgreSQL conserve le texte, les paramètres et les extraits des tours terminés. Une demande interrompue pendant la génération ne crée aucun tour partiel dans l’essai du chapitre 9.

> Contrat et concurrence, docs/testing/M5.md et docs/benchmarks/m5_local.json. Traitement des interruptions, app/api/routes/chat.py et scripts/chat_worker.py.

# 7. Vérifier une réponse dans l’interface

Le technicien peut saisir une question, choisir une suggestion ou filtrer les passages par catégorie ou par code. Le chronomètre couvre la recherche, la génération et la vérification. Depuis l’essai M8, la saisie précède les suggestions et un champ permet de rechercher une conversation par titre.

![Comparaison des deux codes dans le navigateur](../benchmarks/m8/sources.png)
Figure 1. Comparaison de 30003 et 30007 dans Chrome lors de l’essai M8. Le volet de droite ouvre la solution citée pour 30007 et donne accès à sa source Twilio.

## Ce que garantit le volet Sources

Un clic sur une citation ouvre son extrait exact avec le titre, la section et le lien d’origine. Le score affiché divise le score de fusion par son maximum théorique de 2/61. La moyenne des quatre citations de cette comparaison atteint 90,35 %. Elle décrit leur classement et ne constitue pas une probabilité que le diagnostic soit vrai.

Un défaut apparaissait au deuxième tour. Après une réponse appuyée par quatre extraits, le volet pouvait les laisser visibles pendant une abstention. Un test sur deux tours vérifie désormais que le volet courant reste vide dès la nouvelle demande et après le refus. Le technicien peut toujours consulter les citations historiques en les sélectionnant explicitement.

> Essai navigateur de production, docs/benchmarks/m8/receipt.json. Régression sur deux tours, tests/browser_sources.cjs.

# 7.1. De la première proposition au texte visible

Dans l’essai de production, le technicien demande la différence entre 30003 et 30007 et le contrôle à effectuer dans chaque cas. La réponse distingue l’indisponibilité du téléphone et le filtrage. Elle cite une description et une solution pour chaque code.

| Mesure de la comparaison | Durée | Origine du chronomètre |
| --- | ---: | --- |
| Recherche | 0,702 s | Début de la recherche |
| Premier fragment brut | 1,425 s | Début de génération |
| Génération complète | 9,219 s | Début de génération |
| Contrôle de la réponse | 3,114 s | Début de vérification |
| Premier fragment visible | 15,787 s | Envoi depuis Chrome |
| Réponse complète | 15,800 s | Envoi depuis Chrome |

Le premier fragment brut fait partie de la génération. Les valeurs de la colonne centrale ne s’additionnent donc pas. La mesure du navigateur comprend aussi les échanges et le démarrage du processus. Le bref intervalle entre les deux dernières lignes montre que l’essentiel de l’attente précède le premier mot visible.

## Ce que disent les douze essais des suggestions

Quatre formulations ont été répétées trois fois chacune. Les douze réponses contiennent 33 citations conformes à l’instantané. La médiane complète s’établit à 16,91 s. Aucun essai ne respecte 800 ms. La comparaison de production reprend l’une de ces formulations, sans ajouter une cinquième question distincte.

La revue technique juge partielle la suggestion consacrée à 30007. Le conseil de conformité concerne la prévention, alors que la demande vise à confirmer le filtrage d’un message donné. Une prochaine version devrait distinguer le sens du code observé de la procédure permettant de le retrouver dans des journaux. Cette procédure exige une source adaptée.

Une question hors périmètre peut déclencher une recherche Web après accord de l’utilisateur. Le modèle local synthétise les extraits et l’interface sépare ces liens des fiches Twilio. Les essais ont simulé le réseau et le modèle.

> Durées de production, docs/benchmarks/m8/receipt.json. Trois séries de quatre suggestions, docs/testing/M6-starters.md. Analyse de leur portée, docs/testing/M4-evaluation.md.

# 8. Contrôler la qualité du logiciel

Les tests isolés remplacent le stockage et les appels aux modèles par des doubles de test. Le blocage des sockets IP empêche les connexions réseau accidentelles. Les essais sous Docker et dans le navigateur complètent ce dispositif pour contrôler les échanges entre les composants réels.

## Les scénarios qui peuvent changer un diagnostic

| Risque | Contrôle automatisé |
| --- | --- |
| Mauvais classement | Vérifier le calcul des contributions RRF et le démarrage concurrent des recherches. |
| Source erronée | Rejeter un code associé au mauvais extrait, une citation inventée ou un texte tronqué. |
| Tour incomplet | Interrompre le calcul et contrôler la fermeture du canal avant sauvegarde. |
| Résultats mal attribués | Rapprocher les annotations des essais archivés et vérifier qu’aucune décision humaine ne change. |

## Résultats de la suite locale

Sur deux extractions de la révision 5c5eb33, les 189 tests Python ont réussi en 2,216 s puis 1,979 s. La couverture des lignes de l’application atteint 90,12 %, au-dessus du seuil de 80 %. Trois essais facultatifs restent ignorés dans cet environnement. Ils nécessitent les bibliothèques des fournisseurs ou un vrai modèle MLX. Un avertissement de dépréciation de Starlette subsiste.

La durée observée concerne la session Pytest. Elle ne comprend ni la construction des images ni les essais de génération. Une forte couverture du code ne mesure pas la justesse des diagnostics en français.

## Intégration continue

Le 25 décembre 2026, les six tâches de GitHub Actions ont réussi sur la demande de fusion n° 2 puis sur la branche principale (54d97c5). Les 189 tests réussis ont pris respectivement 2,391 s et 2,445 s, sous le seuil de 3 s. La couverture atteint 90,12 % dans les deux cas. Les essais du navigateur rejouent des échanges sans lancer Qwen.

> Configuration, .github/workflows/ci.yml et pyproject.toml. Protocole d’isolation, docs/testing/M7.md. Vérifications finales, docs/testing/M9.md.

# 9. Reproduire la démonstration

L’essai de production utilise un Mac Apple M4 avec 16 Gio de mémoire unifiée et Docker Desktop. Le déploiement part d’une archive Git sans fichier privé ni cache applicatif, avec de nouveaux volumes. La préparation crée un secret PostgreSQL local et vérifie les fichiers des modèles. Certaines couches Docker et les poids Qwen étaient déjà présents sur le Mac.

## Le poids des images et celui des modèles

Docker affiche 278 Mo pour le backend et 258 Mo pour le frontend. Leur construction sépare les outils d’installation des fichiers d’exécution. L’indexeur ponctuel occupe 514 Mo. Les cinq services tournent avec l’UID 10001. Les deux fichiers de poids E5 et Qwen représentent 2,38 Go supplémentaires hors des images.

| Essai local | Réponses de l’API et du site | Quatre services sains |
| --- | ---: | ---: |
| Construction et volumes neufs | 85,280 s | 90,796 s |
| Redémarrage sans réindexation | 1,736 s | 6,184 s |

Ces durées excluent la préparation du moteur natif. Deux observations des quatre conteneurs permanents donnent environ 198 Mio au repos et 222 Mio pendant la génération. La mémoire utilisée par le moteur natif et Metal s’ajoute à celle des conteneurs. Le pic mémoire complet reste inconnu.

## Reprendre après une interruption

Lors de la deuxième demande, l’arrêt du processus enfant a été observé 172 ms après le clic. La question météo posée dans une autre session a entraîné une abstention sans citation. Les empreintes des deux historiques et des 239 passages sont restées identiques après redémarrage, remplacement des conteneurs de stockage et seconde ingestion.

Lorsque le moteur natif s’arrête, /health reste à 200 tandis que /ready passe à 503 et que le dialogue renvoie une erreur 500 générique. La relance de MLX rétablit le service. La démonstration dépend donc de ce processus externe et de la communication entre le Mac et Docker.

> Archive 1006eee, journaux et méthodes de mesure dans docs/testing/M8.md. Protocole de démarrage dans le README, section Déployer la version M8.

# 10. Conclusion et suites du projet

TelecomCopilot permet à un technicien de passer d’un code d’erreur à un contrôle documenté. Dans la comparaison de production, l’utilisateur peut lire les deux diagnostics, examiner les quatre extraits et retrouver l’échange après redémarrage. Il peut aussi interrompre un calcul qui ne lui est plus utile.

## Du classement à la réponse

Le rejeu du sélecteur retrouve les codes attendus sur les 27 questions traitables. Pourtant, après réduction du contexte, seules 17 questions conservent l’intégralité de leurs extraits de référence. La copie intégrale d’un paragraphe n’est pas toujours nécessaire. En revanche, supprimer une condition ou remplacer une action par une autre peut modifier la décision du technicien.

## Ce qui change dans la V2

Un plan structuré de Qwen distingue le catalogue, l’aide et le diagnostic. Le catalogue présente les titres de l’instantané. Pour une explication, la recherche combine les rangs dense et lexical puis BGE reclasse au plus vingt passages. La sélection réserve des places aux codes et aux sections demandés. Le technicien peut consulter le passage original et distinguer le score brut de sa transformation par une sigmoïde.

Sur 72 questions contenant des codes explicites, les filtres et la fusion ont conservé les identifiants demandés dans tous les lots de candidats. Le calcul emploie E5, un cosinus en mémoire et BM25 sur 239 passages. Cet essai s’arrête avant le reclassement. Il ne mesure ni la compréhension des questions ni la qualité des réponses.

## Conditions de validation

Dans le navigateur, la V2 a affiché le catalogue de 34 fiches par pages, expliqué le troisième code sur demande et cité quatre extraits pour comparer 30003 et 30007. Sur 30024, un essai a inversé expéditeur et destinataire malgré deux citations valides. Après correction, la réponse demande de vérifier le type d’expéditeur et son enregistrement. La relecture individuelle couvre 27 cas métier. Les quatre scores Ragas restent à mesurer. La cible de fidélité reste fixée à 0,85.

> Essais ciblés, docs/testing/V2-live.md. Recherche, docs/benchmarks/v2-candidate-pool.json. Mesures en attente, fiche_evaluation_ia.md.

# twilioCopilot · État de coordination

## Citations multiples du 26 décembre 2026

Le [contrôle ciblé](testing/Citations-multiples.md) sur 287e16c a donné une réponse en 36,46 s après un échec sur 0d7ad54. Les cinq passages sont inchangés. Le navigateur a vérifié les quatre citations. Le motif du filtrage reste formulé avec trop de certitude. Aucun nouveau score global n’est déduit de ce seul essai.

## Recette du 26 décembre 2026

Les [preuves](testing/Production-EN.md) distinguent la campagne anglaise, les contrôles du navigateur et la reprise après redémarrage. L’[exposé](defense/Discours.md), le [rapport](report/Rapport.md), les [diapositives](defense/twilioCopilot.pptx) et le [guide](defense/Guide.md) couvrent cette version. Le [registre](planning/Plan-TelecomCopilot.md) conserve les écarts. Le contrôle de durée de la suite Python a échoué en 3,470 s sur b77078c, puis réussi en 2,481 s après précompilation sur 5c5d8d7. La répétition sur 2987da1 dépasse de nouveau le seuil avec 3,264 s. Les validations sur demande de fusion et sur main restent distinctes.

## Historique des phases antérieures

[26 décembre · Campagne révisée et contrôle du correctif](testing/Dialogue-audit.md) · 17 réponses sur 27. Les 88 notes sont vérifiées. Fidélité 0,353 et pertinence 0,338. Le correctif 149d2d9 rétablit les solutions sur cinq classements rejoués. La génération après cette correction reste à mesurer. Les sections suivantes décrivent les révisions précédentes.

[Audit des 27 tours et révision 4110e6b](testing/Dialogue-audit.md) · Seconde lecture indépendante par modèle, contrôle de la pertinence et rejeu de la sélection terminés. Les résultats Ragas ci-dessous décrivent la version initiale. La seconde campagne est documentée ci-dessus.

[Évaluation Ragas V2](testing/Ragas-V2.md) · Les 27 tours de la collecte 95b496f ont été conservés et contrôlés. Sur 27 questions, 13 réponses, 13 abstentions et une clarification sans recherche. Le correctif 52596f4 permet de noter les seules données enregistrées. Les 78 notes ont été vérifiées. Fidélité 0,519 et pertinence 0,188 sur 13 réponses. Précision 0,335 et rappel 0,879 sur 26 recherches. M4-02 reste ouvert car la cible de fidélité de 0,85 et le repère de 800 ms ne sont pas atteints.

[Correction des demandes sur un seul code](testing/V2-live.md) · Sens et contrôle vérifiés dans le navigateur sur 30024. Sélection testée sur les 34 suggestions avec classement simulé. Suite locale de 271 réussites, trois tests ignorés, couverture de 92,64 %. Les bilans suivants sont antérieurs.

[Recette du dialogue en direct](testing/V2-live.md) · Catalogue, deux comparaisons et renvoi ordinal vérifiés en cours de correction. 248 tests réussis, trois ignorés. Le bilan ci-dessous décrit la révision antérieure.

## Relecture et recherche externe du 25 décembre 2026

La [révision 171](review/M4-relecture-individuelle.md) contient 30 décisions humaines. Les 27 références SMS sur six catégories passent le contrôle M4-01. Les trois autres demandes expriment un besoin de recherche externe. [Option Web et recette](testing/Web.md). Les essais simulés, les contrôles statiques et la compilation passent. La recette réseau et les mesures Ragas restent à faire. La matrice garde quatre critères ouverts, M4-02, M4-03, M9-01 et M9-02.

## V2 · révision locale du 25 décembre 2026

Le [protocole](testing/V2.md) distingue les contrôles hors ligne du parcours réel. Les 72 essais avec codes explicites ont conservé les identifiants avant BGE. La conservation d’un code ne mesure pas la qualité d’une réponse. Le catalogue est extrait des 34 fiches. La génération et le reclassement natifs restent à qualifier. Le formulaire servi en local dispose d’un historique SQLite. Aucun résultat Ragas officiel ni décision humaine supplémentaire. Le statut des versions antérieures ne vaut pas acceptation de la V2.

## Correction des demandes de catalogue et des comparaisons · 25 décembre 2026

Code local `0022b1e`. Les trois demandes de catalogue, la page suivante et la comparaison ont été vérifiées dans le navigateur sur le profil isolé. [Mesures, limites et tests](testing/Dialogue-contextuel.md). La comparaison complète reste à 31,61 s. La suite standard compte 220 tests réussis. Les résultats ci-dessous décrivent les révisions précédentes.

## Dialogue contextuel · candidat local du 25 décembre 2026

La [recette locale](testing/Dialogue-contextuel.md) documente la révision de code `3669582` sur `feat/contextual-dialogue`. Les 632 consultations de contrôle ont réussi. L’archive compte 205 tests réussis et 91,19 % de couverture. Les 46 demandes libres et les douze conversations avec Qwen, le rendu réel, Docker et les temps de cette version restent à vérifier. Les PDF, les résultats historiques et les cinq critères ouverts restent inchangés.

## M7-02 · Intégration continue validée le 25 décembre 2026

La [demande de fusion n° 2](https://github.com/MohamedBenDaamar/telecom-copilot/pull/2) a intégré `5c5eb33` dans `main` à la révision `54d97c5`. Les six tâches ont réussi sur la branche publiée, la [PR n° 2](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51801243775) et [main](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51801960792). Sur la branche principale, 189 tests ont réussi en 2,445 s avec 90,12 % de couverture, trois tests facultatifs ignorés et un avertissement. Voir les [journaux et le protocole](testing/M7.md).

La [matrice](planning/Plan-TelecomCopilot.md) compte 15 critères obligatoires validés sur 20. M4-01 à M4-03 restent ouverts pour la validation humaine et l’évaluation des réponses. M9-01 et M9-02 restent ouverts pour la répétition chronométrée, le contrôle de l’accès du jury et la remise. GitHub indique que le dépôt est public. Les entrées suivantes décrivent chaque étape au moment de sa réalisation.

## M4 · Revue documentaire du 25 décembre 2026

La [revue des 30 références](review/Evaluer-Web.html) contient les réponses françaises, les décisions, les justifications et les liens vers les fiches. Sur les 27 questions métier, 24 sont retenues et trois sont à reformuler. Les trois contrôles négatifs sont retenus pour évaluer le refus. Le [fichier JSON](review/M4-revue-web.json) conserve la provenance documentaire. Aucun export des décisions humaines n’a pu être récupéré. Les critères M4 restent ouverts.

## M9 · Rapport individuel et soutenance préparés

25 décembre 2026 · Mohamed BEN DAAMAR · [Plan](planning/Plan-M9.md) · [Vérifications](testing/M9.md) · [Chapitre 10](report/chapters/10-bilan.md)

La branche locale `feat/m9-report-defense` reprend directement `25da9c6`, après `471ffa9` et `f13b8e6`. Les deux commits d’évaluation, les annotations, les reçus et les champs de relecture sont conservés. Aucune nouvelle campagne de mesure, aucun appel payant, envoi distant ou fusion.

**Supports disponibles** — [Rapport de 14 pages](../output/pdf/Rapport_Projet_AI_BD_BI_Mohamed_Ben_Daamar.pdf) · [Dix diapositives](../output/pdf/Soutenance_twilioCopilot.pdf) · [Présentation avec notes](defense/twilioCopilot.pptx) · [Démonstration et questions du jury](defense/Guide.md). Les supports distinguent la présence des codes sur 27 cas sur 27 de la conservation intégrale des extraits sur 17 cas. Le cas 30007 et le délai supérieur à 800 ms restent des limites explicites.

**Contrôles locaux** — 187 tests réussis en 0,99 s, couverture de 90,12 %, trois tests facultatifs ignorés et un avertissement. Ruff, format, mypy, catalogue et liens conformes. Les deux PDF ont été rendus et vérifiés. Une archive propre confirme les 187 réussites en 1,16 s et reproduit le texte du rapport. Les notes prévoient dix minutes d’exposé. La répétition orale reste à faire.

**Suite** — M4-01 à M4-03 ouverts, aucune décision humaine sur 30, mesures Ragas officielles en attente. M7-02 a été validé après la fusion. M9-01 et M9-02 attendent la répétition chronométrée, la vérification de l’accès du jury et la remise. La démonstration dépend toujours du moteur MLX natif.

## Évaluation technique sur la base de M8

[Revue et mesures](testing/M4-evaluation.md) · [Annotations](review/M4-diagnostic.csv) · [Grille vierge de relecture humaine](review/M4-saisie.csv). Le rejeu hors ligne de la sélection ne déclenche aucune nouvelle inférence Qwen. Les 30 décisions humaines restent en attente, aucun score officiel Ragas n’est publié. Les critères M4 restent ouverts. Conserver les traces de confirmation et les reçus M6 et M8.

## M8 · Déploiement hybride vérifié sur Mac Apple Silicon

25 décembre 2026 · La revue indépendante locale de M7 a réussi. Branche `feat/m8-production-deployment` issue de `3f99bdf`. [Plan](planning/Plan-M8.md) · [Recette](testing/M8.md) · [Chapitre 9](report/chapters/09-deploiement.md)

**M8-01 et M8-02 validés en configuration hybride.** Archive Git `1006eee`, volumes neufs, services sous UID 10001 et backend à 278 Mo selon Docker. Le moteur MLX sur le Mac reste obligatoire. Les fichiers de poids E5 et Qwen représentent 2,38 Go hors images. Les services HTTP répondent après 85,280 s, hors préparation native. Le contrôle hors ligne a nécessité au préalable de compléter les fichiers du cache Qwen.

La comparaison réelle a livré quatre citations en 15,80 s. Le processus suivant a été arrêté en 172 ms sans tour partiel. Les historiques et 239 passages sont identiques après redémarrage, remplacement des conteneurs de stockage et réingestion. Arrêt de MLX constaté par un 503 sur la disponibilité, puis récupération vérifiée. Les services de recette sont arrêtés, leurs volumes conservés. Les quatre conteneurs de développement d’origine sont de nouveau sains.

184 tests réussis, 3 facultatifs ignorés, 90,12 % de couverture. Ruff, format, mypy, TypeScript et construction de production réussis. Les 12 reçus de suggestions et les 33 citations restent intacts. Aucun appel payant, envoi distant ni fusion.

**Suite.** Revue indépendante de la recette et répétition sur la machine de soutenance. Le temps de préparation sur un Mac sans cache Qwen reste inconnu. M4 demeure ouvert avec 30 décisions humaines en attente, M7-02 a été validé après la fusion. Kubernetes reste optionnel.

## M7 · Contrôles locaux avant publication

25 décembre 2026 · Branche `feat/m7-quality-ci` depuis le correctif du volet Sources `c05f987`. La révision `900d81f` intègre le [plan](planning/Plan-M7.md), les tests asynchrones isolés, le contrôle du réseau, la couverture, mypy et la construction frontend en CI. [Recette](testing/M7.md) · [Chapitre 8](report/chapters/08-qualite.md)

**M7-01 validé localement.** L’archive Git propre donne 173 réussites, zéro échec et trois tests facultatifs ignorés en 1,71 s, soit 2,313 s pour le processus. La couverture atteint 90,02 % sur les 15 fichiers de l’application. Les deux essais facultatifs des SDK avec transport simulé réussissent séparément. Le test MLX réel reste désactivé. Un avertissement de dépréciation Starlette subsiste.

Ruff, le format, mypy, TypeScript, la construction Next.js, trois parcours Playwright et le test de persistance dans une pile Docker jetable ont réussi. Les 12 réponses et les 33 citations archivées concordent avec le corpus. Aucune modification des reçus, des décisions humaines ni des règles de validation factuelle.

**M7-02 était ouvert lors des essais locaux.** Les exécutions sur PR et main sont désormais [consignées](testing/M7.md). Le workflow conserve les contrôles Docker de panne et de réindexation. **M4 reste ouvert**, avec zéro décision humaine sur 30. Aucun appel payant, envoi distant ou fusion.

## Reprise après revue de 82fcdca

La revue indépendante des douze réponses a réussi. Le test Playwright de deux tours reproduisait quatre sources obsolètes après une abstention. Après correction et reconstruction de production, le volet affiche zéro source pendant la nouvelle requête et après le refus. Les citations du premier tour restent accessibles. TypeScript et le rejeu Chrome de deux réponses M6 ont réussi.

## Régression des suggestions · historique de la pause

25 décembre 2026 · Démonstration corrigée sur `feat/m6-chat-interface`. Le correctif indépendant `fdcd03f` a été repris par `3f98d85` avec un arbre identique. Les refus initiaux restent documentés. Le rejeu de 30007 a reproduit `unsupported_claim` avec cinq et douze passages. Le premier essai après reprise a encore refusé la comparaison de destinations pour `incomplete_comparison`. [Diagnostic et rapport](report/chapters/07-interface.md)

Le contexte de génération cible désormais les définitions et contrôles demandés. Les deux situations à distinguer sont présentées ensemble, avec une source par affirmation. La correction grammaticale précède la vérification. Les mêmes juges de support et de complétude restent actifs.

**12 réponses sur 12, 33 citations contrôlées** sur trois passages consécutifs des quatre suggestions. Les durées complètes de 30007 sont 11,538 s, 11,613 s et 12,082 s. Sur l’ensemble, les durées vont de 11,538 à 26,948 s. [Résultats individuels et preuves](testing/M6-starters.md) · [Plan](planning/Plan-starters.md)

La construction frontend de production, TypeScript, Ruff, les 156 tests standard et les trois tests facultatifs hors ligne ont réussi. Les quatre services Docker sont sains. Le moteur MLX a été relancé sans traces de diagnostic. Aucun appel payant, aucune publication ni fusion. Les preuves antérieures et les 30 décisions en attente sont inchangées.

La pause de M7 a pris fin après la revue de la correction. Les limites de latence et de formulation persistent. Cette vérification technique ne clôt aucun critère M4.

25 décembre 2026 · M6 sur `feat/m6-chat-interface` depuis `620e605`

## M6 · interface et tests locaux

M6-01 et M6-02 disposent de leurs preuves. Le [plan de la séance 5](planning/Plan-M6.md), la [recette](testing/M6.md), le [chapitre 7](report/chapters/07-interface.md) et les [captures du README](../README.md) décrivent le parcours. Les données et preuves de M4 et M5 restent intactes, avec 30 décisions en attente et les trois critères M4 ouverts.

Les deux passages Playwright ont rétabli la comparaison 30003 et 30007 depuis PostgreSQL et contrôlé quatre citations. La confirmation a mesuré 31,67 s au premier fragment validé, 31,69 s au total et 90,35 % de score moyen de recherche. L’arrêt mobile en génération a terminé le processus 52753 sans ajouter de tour. La demande météo a produit une abstention. [Premier essai](benchmarks/m6/receipt.json) · [Confirmation](benchmarks/m6-final/receipt.json)

Les cinq scénarios d’erreur ont chacun effectué un seul POST. TypeScript strict, production Next.js, Ruff, les 133 tests standard et les trois tests facultatifs dans leurs environnements isolés ont réussi. Le script de CI exécuté localement a contrôlé la panne et le retour de Qdrant. Les quatre services sont sains et l’index contient toujours 239 passages. [Incidents contrôlés](benchmarks/m6/errors.json)

Les principales limites restent le temps de validation avant affichage, le français produit par Qwen et la dépendance au moteur MLX sur Mac. Les conversations visibles sont celles dont ce navigateur conserve les identifiants. La suite prévue est la revue de M6 puis M7. Aucune publication, fusion ou dépense.

25 décembre 2026 · M5 sur `feat/m5-streaming-api`, base M4 gelée à `4773fbe`

## M5 · vérifications locales du 25 décembre

Les deux flux simultanés ont produit deux et quatre citations sur l’index de 239 passages. Pendant la génération, la sonde de vie a répondu en 12,276 ms. La comparaison a livré son premier fragment à curl après 42,302 s. L’arrêt du client pendant une autre génération a provoqué la fin du PID 48145 avec le code −9. La session interrompue est restée vide. Les trois tours terminés, dont une abstention météo, sont identiques après redémarrage de PostgreSQL et du backend. [Flux](benchmarks/m5_local.json) · [Relecture](benchmarks/m5_restart.json)

Les deux premiers essais de comparaison se sont abstenus. Le parcours M5 distribue désormais les places entre les codes explicitement demandés et privilégie le début des sections pertinentes. La génération et ses contrôles restent ceux de M4. La formulation française, la lenteur et les trois critères de M4 restent à traiter. [Premiers essais](benchmarks/m5_comparison_trials.json)

M5-01, M5-02 et M5-03 disposent de leurs preuves locales. Les 128 tests standard ont réussi et les trois tests facultatifs ont réussi séparément hors ligne. [Recette M5](testing/M5.md) · [Chapitre 6](report/chapters/06-api-conversation.md) · [Exemples HTTP](../requests.http)

La suite prévue est la revue de M5, puis l’intégration navigateur de M6 avec mesure à réception et arrêt par AbortController. Le moteur natif reste nécessaire. Aucun appel payant, aucune publication et aucune fusion. Les 30 décisions humaines restent en attente.

## Dernière itération M4 · confirmation locale

L’audit des trente propositions a modifié huit questions et 23 références. Les 51 passages justificatifs ont été contrôlés dans les fiches Twilio. La table de relecture est reproductible à l’identique dans Docker. Les 30 décisions restent en attente. [Audit documentaire](review/M4-audit.md) · [Table à relire](review/M4-golden-review.md)

La confirmation sur 239 passages et 120 requêtes Qwen3-4B donne 16/27 réponses pour A, 18/27 pour B, 15/27 pour C et 18/27 pour S. Les trois hors périmètre sont refusées partout. S retrouve 38/51 extraits exacts contre 27/51 pour B. Les médianes complètes de S et B atteignent respectivement 8 779,0 et 8 109,7 ms. B reste le choix par défaut. Sur SMS-06, C décrit un essai de réception et les trois autres modes s’abstiennent. [Fiche de confirmation](testing/M4.md) · [Comparaison détaillée](benchmarks/m4_confirm_differences.json) · [Chapitre 5](report/chapters/05-evaluation-generation.md)

La suite standard a réussi 98 tests. Les trois tests optionnels ont réussi dans leurs environnements dédiés, dont la vérification native MLX. Les 50 tests du lot de campagne avec les bibliothèques Ragas et les transports hébergés simulés sont passés. Docker a reproduit la fiche, vérifié l’empreinte des entrées de D et confirmé les 60 prédictions extractives. Le contrôle synthétique avec juge local a mesuré les deux contextes et la seule réponse présente. [Reçu synthétique](benchmarks/m4_sections_ragas_synthetic.json)

**M4-01, M4-02 et M4-03 restent ouverts.** La prochaine étape consiste à faire relire les propositions, constituer un jeu accepté comprenant au moins 15 cas traitables et régénérer les traces sur ce jeu. Les scores Ragas du projet restent à mesurer. Le français, la fidélité et la latence de 800 ms restent à vérifier ou à améliorer. L’évaluation hébergée et D nécessitent une autorisation de dépense. Les essais précédents sont retracés ci-dessous dans leur contexte historique.

## Campagne initiale M4 avant audit

Les trois configurations Qwen3-4B ont exécuté 90 requêtes sur les 239 passages existants. Le validateur a retenu 14/27 réponses traitables en dense (A), 15/27 en hybride RRF (B) et 15/27 avec réordonnancement (C). Chacune s’est abstenue sur les trois questions hors périmètre. Les médianes de réponse complète sont respectivement 7 850,3, 8 465,6 et 9 094,9 ms. Les quatre services Docker sont sains. [Fiche initiale](testing/M4-1be2886.md)

B reste le mode par défaut. Deux des douze abstentions historiques ont donné une réponse citée et deux réponses antérieures sont maintenant refusées. La reprise d’une sortie inutilisable conserve les preuves initiales. Le rejet d’une affirmation ou une abstention explicite clôt la requête. Le chapitre 5 documente les défauts encore visibles sur C. [Analyse française](report/chapters/05-evaluation-generation.md)

La fiche a été recalculée à l’identique dans l’image Docker reconstruite. Le contrôle de D a vérifié les cinq passages de chacune des 30 questions. Les clients du générateur et du juge indépendants restent soumis à une activation explicite. Les 84 tests de la suite standard ont réussi. Les deux tests optionnels ont également réussi dans leurs environnements dédiés, avec MLX et avec les SDK hébergés sur transport simulé. Les 23 tests de campagne ont réussi dans l’environnement évaluateur. Les reçus historiques et le dossier de relecture restent identiques au commit de départ.

**M4-01, M4-02 et M4-03 restent ouverts.** Les 30 décisions humaines sont en attente. La prochaine étape est de constituer le jeu relu, de produire les traces correspondantes puis de mesurer les quatre métriques Ragas. D et le juge hébergé attendent une autorisation de dépense et un modèle explicite. La qualité du support factuel et le repère de 800 ms restent à traiter. [Dossier de relecture](review/M4-golden-review.md) · [Protocole de reproduction](planning/Plan-M4.md)

### Reprise aveugle antérieure

Le banc précédent consultait la cible `answerable` avant la génération. Ses trois abstentions hors périmètre sont invalides comme mesure de détection. Les fichiers historiques restent disponibles pour reproduire ce défaut.

Le contrôle Docker final a rejoué 30 questions avec le fichier candidat puis 31 avec uniquement les identifiants et les questions. Les 30 prédictions communes sont identiques, passages et citations compris. Sur les 27 cas proposés comme traitables, 23 ont reçu un extrait et quatre ont déclenché une abstention. Les trois hors périmètre ainsi que le témoin météo par SMS ont reçu cinq passages et déclenché une abstention. Les résultats sont conservés dans `docs/benchmarks/m4_extractive_verified.json` et `m4_questions_only_verified.json`.

La table française reprend les références proposées et toutes les URL, avec accès aux sections complètes. Les 30 décisions de relecture sont en attente. Les tests de régression vérifient la table et l’indépendance des prédictions. La suite locale compte 62 tests réussis, avec un test MLX exécuté séparément sur le Mac. Le contrôle de périmètre et le catalogue passent.

Le Mac dispose d’une puce Apple M4 et de 16 Gio de mémoire unifiée. Le premier essai MLX de Qwen2.5-3B-Instruct quantifié sur quatre bits a accepté une réponse sur 30. Le texte libre a notamment inversé une réserve sur SMS-04, puis le contrôle a rejeté la réponse. Le parcours contrôlé rattache chaque phrase au passage choisi par le modèle. La première passe française a donné deux réponses retenues avec Qwen2.5-3B et 21 avec Qwen3-4B sur 27 questions traitables. L’inspection de SMS-11 a révélé une attribution catégorique à partir de causes possibles. Le reçu final `docs/benchmarks/m4_blind_verified.json` conserve 15 réponses citées sur 27 questions traitables, 12 abstentions sur ces questions et quatre abstentions hors périmètre. SMS-11 et SMS-13 sont rejetées. SMS-14 cite les deux codes. Pour les 27 appels au modèle, la médiane de la réponse complète atteint 8 766,365 ms et son p95 12 762,248 ms. Le repère de 800 ms reste ouvert. Le contrôle natif sur une ligne fixe a accepté la traduction étayée et rejeté le conseil inversé ainsi que le délai inventé de 72 heures. Ragas 0.2.15 a produit et relu deux structures valides sur un exemple synthétique, avec verdicts 1 et 0 pour un fait étayé et sa contradiction. Le contrôle synthétique français des quatre métriques a également rendu quatre valeurs finies avec le juge local et les embeddings E5. La recherche utilise RRF sans réordonnancement par défaut.

Le jalon d’intégrité est enregistré localement dans `739bc5a`. Un contrôle Docker supplémentaire sur huit formulations sans étiquettes a refusé les quatre demandes étrangères au corpus et fourni trois extraits sur quatre questions de diagnostic. La paraphrase « veut dire » a déclenché une abstention erronée. Après correction, le même lot donne quatre réponses et quatre abstentions. Le build Docker sans cache a réussi. Le rejeu principal depuis cette image a reproduit les 31 prédictions avec leurs passages et citations.

## M3 — publié et fusionné

- `publication/m3-hybrid-retrieval` a été poussé puis fusionné normalement dans `main` par `58720316a4bf394fb77f296c0ccc10b67d66abec`.
- GitHub Actions `51675726586` et `51676363970` sont terminés avec les cinq jobs en succès.
- `backup/m3-before-review` et `backup/publication-m3` sont conservés.
- `docs/benchmarks/m3.json` est inchangé par M4 et reste la preuve M3.
- Le build Docker M3 et le benchmark réel ont utilisé les 34 documents et 239 passages existants sans supprimer de volume.

## M4 — historique des essais antérieurs au test aveugle

- M4 n’est ni publié ni fusionné.
- Le défaut P0 est corrigé : `ExtractiveGenerator` reçoit maintenant `question` et `list[Evidence]` structurés et ne parse plus le prompt complet, ce qui supprimait le premier marqueur `[C1]` de l’instruction et capturait la question.
- Le contrôle rejette désormais les échos de question, citations inconnues, codes absents, mauvais couples citation/code, affirmations sans support lexical, réponses multi-codes incomplètes et preuves absentes.
- Les 33 tests précédents ont été étendus à 39 tests : génération structurée, écho de question et de contexte, mapping de citation, multi-code incomplet, affirmation non étayée, hors périmètre avec retrieval non vide, et garde Ragas contre IDs/questions/receipt/citations invalides.
- Le paquet préparatoire contient maintenant 30 questions : 27 answerable réparties dans les six catégories du corpus et 3 hors périmètre. `human_reviewed` vaut `false` partout ; aucune golden set n’a été créée.
- `docs/review/M4-golden-review.md` contient les 30 lignes de relecture en français : question, réponse proposée, passage exact fourni, URL Twilio et décision `PENDING_HUMAN_REVIEW`.
- `scripts/ragas_eval.py` vérifie maintenant le hash des questions, le nombre et l’unicité des traces, l’égalité exacte des questions, les codes attendus, les marqueurs de citation, les passages et le mapping code/URL. Il configure explicitement un LLM et des embeddings Hugging Face locaux et refuse l’inférence externe.
- `scripts/m4_retrieval_compare.py` exécute dense et BM25 en parallèle avec `asyncio.gather` et enregistre dense, BM25, durée parallèle, fusion, reranking et total séparément.
- `scripts/m4_grounded_eval.py` sépare retrieval, fusion, reranking, premier jeton, génération et réponse complète. Le premier jeton est `null` pour l’extractif et mesuré par `TextIteratorStreamer` pour le modèle local.

### Receipts conservés

- Échec original conservé : `docs/benchmarks/m4_grounded_draft.json` contient les réponses qui capturaient la question ; `docs/benchmarks/m4_retrieval_draft.json` conserve l’ancienne comparaison sur 15 candidats. Ils ne sont pas écrasés.
- Nouveau smoke extractif : `docs/benchmarks/m4_grounded_corrected_extractive.json`, Docker, 239 passages, 26 réponses, 4 abstentions. Les 3 hors périmètre abstiennent ; les autres abstentions proviennent d’une preuve/couverture insuffisante.
- Nouveau modèle local réel : `docs/benchmarks/m4_grounded_corrected_transformer.json`, `google/flan-t5-small`, 0 réponse acceptée par les garde-fous, 30 abstentions après rejet des sorties qui copiaient les métadonnées du contexte. Ce décompte décrit le comportement du modèle et du filtre, pas une qualité humaine ou Ragas.
- Nouveau retrieval concurrent : `docs/benchmarks/m4_retrieval_corrected.json`, 30 candidats, 27 answerable. Dense recall@5 `0,778`, RRF `1,000`, reranked `0,981`; MRR dense `0,685`, RRF `0,781`, reranked `0,981`. Ces valeurs sont des mesures de candidats non relus.

### Latence Docker corrigée

- Retrieval concurrent : médiane `2,298 ms`, p95 `3,618 ms`; dense `2,256 / 3,579 ms`; BM25 `0,549 / 1,295 ms`.
- Reranking : `833,585 / 1 005,785 ms`; total recherche+reranking `838,859 / 1 012,602 ms`.
- Extractif : génération `0,014 ms` médiane, réponse complète `848,440 ms` médiane.
- Transformers local : premier jeton `94,510 ms` médiane sur 27 sorties, génération `12 188,390 ms`, réponse complète `13 070,726 ms`. Le repère de 800 ms n’est pas atteint pour une réponse complète.

## Blocages consignés avant la reprise aveugle

- `M4-01` reste ouvert : les 30 lignes attendent la relecture humaine et aucune réponse de référence n’est considérée validée.
- `M4-02` reste ouvert : Ragas n’a pas été lancé et aucun score n’est publié. Il sera lancé seulement après `data/benchmark_golden.json` accepté et traces cohérentes.
- `M4-03` reste ouvert : le modèle local réel est exécuté, mais ses réponses sont fortement rejetées par les garde-fous ; aucune validation de qualité n’est revendiquée.
- Le 800 ms complet reste non atteint. Les prochaines optimisations doivent conserver les mesures séparées et les échecs.

M3-01 est `VALIDÉ`. M4-01, M4-02 et M4-03 restent `OUVERTS`. Aucun merge ou push M4 n’est autorisé à ce stade.


## Prochaine étape M4

Les 30 références proposées attendent la relecture humaine. Après acceptation d’au moins 15 questions traitables, générer les traces depuis le fichier relu puis évaluer la couverture, les abstentions et les quatre métriques de contenu. La qualité française et la latence restent à vérifier sur ce jeu. Les sept reçus antérieurs à cette reprise sont identiques octet par octet à ceux du commit `2d8b474`. Les quatre services Docker sont sains. M4 reste sur la branche locale.

## Journal des essais comparatifs

L’image Docker reconstruite a exécuté les 30 questions sur la collection existante de 239 passages. Le contrôle extractif final a retenu 17 réponses et produit 13 abstentions. L’empreinte des passages RRF de Docker diffère de celle du premier reçu natif pour 16 listes ordonnées sur 30. D doit donc rejouer B directement. Les deux adaptateurs hébergés ont été exercés avec le SDK installé et un transport HTTP en mémoire. Les 17 tests de campagne de cet environnement ont réussi. Le garde Ragas a refusé le fichier candidat à la première décision humaine manquante. [Contrôle Docker](benchmarks/m4_campaign_docker_rrf.json)

La configuration C corrigée a terminé ses 30 requêtes. Le validateur a retenu 19 réponses sur les 27 questions proposées comme traitables. Les trois hors périmètre ont déclenché une abstention. Le premier contenu brut arrive en médiane à 3 161,1 ms sur 26 requêtes ayant produit un jeton. La réponse complète atteint 10 289,3 ms en médiane sur les 30 requêtes. SMS-11 conserve les deux origines possibles du filtrage. SMS-13, SMS-17 et SMS-18 déclenchent une abstention. [Reçu C](benchmarks/m4_campaign_checked_C.json)

La configuration B avec contrôle d’action a retenu 16/27 réponses et refusé les trois demandes hors périmètre. L’examen de SMS-01 révèle une cause réseau absente de C1 après seconde tentative. La politique finale réserve la reformulation aux sorties inutilisables et termine la requête si le validateur rejette une affirmation factuelle. Un test de régression vérifie que le modèle ne reçoit alors aucun deuxième appel. Les trois configurations doivent être remesurées avec cette politique. [Essai intermédiaire B](benchmarks/m4_campaign_checked_B.json)

Trois paires d’essais sur preuves figées ont donné 3/3 réponses sur SMS-03 avec reprise et 0/3 sans reprise. Les six essais sur SMS-17 se sont arrêtés après le rejet factuel. Le test MLX de traduction, de conseil inversé et de quantité inventée a réussi avec Qwen3-4B. [Essais appariés](benchmarks/m4_campaign_retry_pairs.json)

Avec la règle finale, B donne 15 réponses sur 27, trois abstentions hors périmètre sur trois et une médiane complète de 8 465,6 ms. Les 30 listes de preuves sont identiques au témoin historique. SMS-03 et SMS-12 sont récupérées. SMS-25 et SMS-26 déclenchent désormais une abstention faute d’action explicitement étayée. Le total reste à 15. Le contrôle hors ligne de D a vérifié les 150 passages de B. [Reçu B final](benchmarks/m4_campaign_final_B.json)

Le reçu C final donne 15/27 et 3/3 abstentions hors périmètre. Les médianes de premier jeton et de réponse complète sont respectivement 2 893,7 et 9 094,9 ms. L’analyse des réponses propres à C signale une citation insuffisante sur SMS-01, une interprétation de la segmentation sur SMS-06 et une attribution excessive sur SMS-10. Ces limites du juge local sont consignées au chapitre 5. [Reçu C final](benchmarks/m4_campaign_final_C.json)

## Itération corrective · audit des références

L’audit documentaire des 30 entrées a précédé le dépouillement des prédictions. Les 27 cas traitables renvoient à 51 extraits vérifiés dans 16 fiches du corpus. Huit formulations de questions et 23 réponses proposées ont été révisées. Les trois demandes hors périmètre conservent des sources vides. Toutes les décisions restent en attente. Les 30 tests ciblés de génération et de classement ont réussi. Prochaine étape, rejouer A, B, C et S à l’aveugle. [Dossier corrigé](review/M4-golden-review.md)

Le rejeu Docker après reconstruction a donné 17 réponses extractives pour B et 19 pour S sur 30 entrées. Les deux relectures avec les seuls identifiants et questions ont reproduit les 60 décisions, textes et preuves hors chronométrage. Les tests Ragas couvrent les abstentions intercalées, les scores manquants et le cas où toutes les questions traitables déclenchent une abstention. Les mesures Qwen et le rapprochement des reçus restent en cours. [B extractif](benchmarks/m4_audit_docker_B.json) · [S extractif](benchmarks/m4_audit_docker_S.json)

Le premier essai natif sur les références corrigées a révélé une nouvelle extrapolation sur SMS-06. Le texte évoquait une hypothèse de format ou de traitement à écarter à partir d’un simple essai de réception. Le premier reçu B est conservé. La vérification distingue désormais cette inférence d’une consigne documentée et des segments supplémentaires explicitement décrits pour certains caractères Unicode. Les 33 tests ciblés de génération et de classement passent. Les résultats définitifs de l’itération porteront le préfixe `m4_sections_`.

Les validateurs de schéma installés de Ragas 0.2.15 ont accepté les deux lots synthétiques, dont un contexte sans réponse. Le rejeu des rangs RRF et du classement par section correspond aux 30 listes ordonnées des reçus exploratoires B et S. Le contrôle Docker retrouve 28/51 extraits exacts pour B et 39/51 pour S. Dans le premier essai natif, ces comptes sont respectivement 27 et 38. Les passages proviennent des mêmes fiches, avec des classements variables selon l’environnement. La vérification distingue également une mention explicite d’encodage UCS-2 ou GSM d’une hypothèse de segmentation.

L’image finale a rejoué les 30 requêtes pour B et pour S. Les 60 prédictions extractives et leurs preuves ordonnées sont identiques aux essais Docker exploratoires, hors durées. Les trois anciens reçus natifs passent les contrôles avec les candidats archivés. [B Docker final](benchmarks/m4_sections_docker_B.json) · [S Docker final](benchmarks/m4_sections_docker_S.json)

B corrigé a retenu 17 réponses sur les 27 questions traitables. SMS-06 est une abstention après rejet d’une comparaison avec un message long absente de l’extrait cité. Le rejeu hors ligne de D a vérifié les 30 entrées B. Le contrôle Ragas refuse toujours les décisions en attente. [B corrigé](benchmarks/m4_sections_B.json)

S et B corrigés ont chacun retenu 17/27 et refusé les trois demandes hors périmètre. Les 30 listes RRF de départ concordent dans leurs cinq premiers rangs. S retrouve 38/51 extraits exacts contre 27/51 pour B. Les quatre gains de réponse de S s’accompagnent de quatre pertes. B reste le mode par défaut. [S corrigé](benchmarks/m4_sections_S.json)

C corrigé a retenu 15 réponses sur les 27 cas traitables. Sur SMS-06, C cite le test de réception d’un message d’un segment et le changement de numéro Twilio. La formulation française reste lourde. Le contrôle rejette les deux extrapolations historiques dans les tests de régression. [C corrigé](benchmarks/m4_sections_C.json)

La première campagne de sections a révélé un refus excessif lorsque la fiche permet explicitement d’isoler le type d’expéditeur ou le contenu. Le correctif conserve le contrôle des affirmations supplémentaires. La confirmation des quatre modes utilise des reçus distincts `m4_confirm_`. Le contrôle Ragas synthétique avec le juge local a produit deux résultats finis pour chacune des métriques de contexte et un pour chacune des métriques de réponse sur deux exemples dont une abstention. [Dénominateurs synthétiques](benchmarks/m4_sections_ragas_synthetic.json)

Confirmation B et S avec le correctif ciblé. Chaque variante a retenu 18/27 réponses et s’est abstenue sur les trois demandes hors périmètre. Les preuves ordonnées coïncident intégralement avec les essais précédents de chaque mode. Dans les deux modes, seule SMS-02 passe d’une abstention à une réponse. SMS-06 demeure une abstention. [B de confirmation](benchmarks/m4_confirm_B.json) · [S de confirmation](benchmarks/m4_confirm_S.json)

## M5 · ouverture sur feat/m5-streaming-api

M4 est gelé au commit `4773fbe` avec ses trois critères ouverts et 30 décisions en attente. Le plan de la séance 4 est écrit avant implémentation. Les résultats de recette M5 restent à établir. [Plan M5](planning/Plan-M5.md)

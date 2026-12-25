# Soutenance de TelecomCopilot

**Mohamed BEN DAAMAR · Projet fédérateur individuel · BI-AI-3**

[Diapositives PDF](../../output/pdf/Soutenance_TelecomCopilot.pdf) · [Support avec notes](TelecomCopilot.pptx) · [Rapport](../../output/pdf/Rapport_Projet_AI_BD_BI_Mohamed_Ben_Daamar.pdf) · [Revue technique](../testing/M4-evaluation.md)

## Présenter la V2 après validation du parcours réel

Les diapositives et les captures M6 et M8 sont historiques. Présenter séparément le nouveau parcours. Une demande d’inventaire consulte les titres de la version publiée. Une demande d’explication passe par la fusion puis par BGE. Le score affiché indique la pertinence du passage. Le brouillon peut être retiré avant enregistrement.

Pour l’essai de dix minutes, consacrer deux minutes à une liste demandée avec une faute puis à une référence ordinale. Pendant trois minutes, comparer deux codes choisis par le jury et ouvrir les passages originaux et leurs rangs. Prendre deux minutes pour une référence inconnue et une question hors domaine. Montrer la restauration puis l’annulation en deux minutes. Réserver la dernière minute à la distinction entre couverture technique et évaluation humaine. Si le moteur est indisponible, annoncer clairement le passage à la démonstration historique.

## Avant d’entrer en salle

- Préparer la [version de production](../../README.md) sur le Mac Apple Silicon avant la séance. Conserver le répertoire extrait et son projet Compose isolé. Vérifier les ports 3000, 8000, 16333 et 18768. Garder les volumes et le fichier privé en place.
- Dans le répertoire de production, laisser le moteur MLX en cours d’exécution. Garder son journal dans un terminal visible. Ne projeter ni le fichier de configuration privé ni des données client.
- Dans un autre terminal, vérifier les services avec les commandes ci-dessous. Attendre la fin de l’indexation de 34 fiches et 239 passages, quatre services sains et la disponibilité du moteur.
- Dans le dépôt de la même révision, préparer un terminal avec Python 3.12 et les [dépendances de développement](../../requirements.dev.txt). Ouvrir le [workflow](../../.github/workflows/ci.yml) et la [capture de secours](../benchmarks/m8/sources.png). Tester le vidéoprojecteur avec le PDF en plein écran.

```bash
docker compose -f docker-compose.prod.yml ps -a
docker compose -f docker-compose.prod.yml logs --tail 10 ingest
curl -fsS http://127.0.0.1:8000/ready
tail -f data/cache/production-worker.log
```

## Exposé de 10 minutes

Les horaires sont des repères de répétition. Lancer le chronomètre au premier mot.

| Temps cible | Diapositive | Fil de l’explication |
|---|---|---|
| 0:00–0:35 | 1. Incident | « Deux clients me disent que leur SMS n’est jamais arrivé. Quel contrôle proposer à chacun et comment le justifier ? » |
| 0:35–1:30 | 2. Décision | Le code 30003 oriente vers le téléphone. Le code 30007 indique un filtrage sans en désigner l’auteur. Je n’ai accès à aucun compte client. |
| 1:30–2:35 | 3. Architecture | Suivre une question française jusqu’à cinq extraits anglais. BM25 retrouve un code, E5 rapproche des formulations. Qwen propose le texte. Le moteur vérifie les affirmations avant diffusion. |
| 2:35–3:45 | 4. Classement | Avec deux fiches attendues, une seule au premier rang donne un rang réciproque de 1 et un rappel de 0,5. Expliquer la perte de 30005 et de 30022. |
| 3:45–5:00 | 5. Réponses | Quatre modes historiques, chacun avec 27 demandes traitables et trois contrôles. B et S répondent à 18 demandes chacun. La revue technique en juge 8 et 11 complètes. |
| 5:00–6:05 | 6. Sélection | Sur SMS-09, le code survit, la consigne sur les journaux disparaît. Ce rejeu hors ligne du sélecteur ne produit aucune réponse. |
| 6:05–7:00 | 7. Sources | Montrer la solution 30007. Le contrôle de conformité aide à prévenir un blocage. Il ne confirme pas le résultat d’un envoi précis. |
| 7:00–8:00 | 8. Délai | Distinguer le premier fragment brut, inclus dans la génération, et le premier fragment affiché. Le contrôle ajoute une attente. Les douze essais des suggestions dépassent 800 ms. |
| 8:00–9:00 | 9. Déploiement | Distinguer le poids des images et celui des modèles. Expliquer la dépendance à MLX, l’arrêt du processus et la reprise des historiques. |
| 9:00–10:00 | 10. Limite | « Les 27 demandes conservent les bons codes, mais seulement 17 gardent tous les extraits. Je vais montrer comment un technicien peut contrôler lui-même le conseil. » |

## Démonstration de 10 minutes

**0:00–1:30 · Question réelle.** Ouvrir [l’interface](http://127.0.0.1:3000). Cliquer sur **Nouvelle conversation**, conserver cinq passages et aucun filtre. Envoyer une seule fois « Quelle différence entre 30003 et 30007 et que dois-je vérifier dans chaque cas ? ». Montrer les états de recherche, de chargement et de génération. Lire les temps affichés ce jour-là.

**1:30–3:30 · Vérification.** Ouvrir une citation pour chaque code. Dans le [reçu M8](../benchmarks/m8/receipt.json), C3 invite à contrôler le signal pour 30003. C2 précise que Twilio ou l’opérateur peut filtrer le SMS pour 30007. C4 porte sur la conformité. En direct, suivre les codes et les sections même si les numéros changent. Montrer l’extrait anglais et le lien d’origine. Expliquer pourquoi le score affiché ne mesure pas la véracité.

**3:30–5:15 · Arrêt.** Dans la même session, choisir **Filtres**, catégorie Destination, code 30003 et quatre passages. Envoyer « Que signifie le code 30003 ? ». Pendant la génération, cliquer sur **Arrêter**. Rapprocher l’identifiant de requête et le PID des lignes `generating`, `disconnect` et `stopped` du journal. Le [journal M8](../benchmarks/m8/worker.log) montre une sortie −9 pour le PID 69893. Le PID du jour sera différent. Si la réponse a déjà abouti, signaler que cet essai ne prouve pas l’annulation.

**5:15–6:45 · Historique et refus.** Actualiser et rouvrir le premier échange. Vérifier les citations et l’absence de tour interrompu. Démarrer une nouvelle conversation sans filtre, avec cinq passages. Envoyer « Quelle météo demain à Tunis ? ». Vérifier le refus et le volet Sources vide. En cas de réponse erronée, montrer l’écart observé.

**6:45–8:30 · Tests en direct.** Dans le terminal de développement préparé, lancer les tests isolés. Lire les réussites, les tests ignorés, le temps et la couverture effectivement observés. Ouvrir le [test des pièces d’évaluation](../../tests/test_evaluation_review.py) qui refuse les annotations en double.

```bash
python -m pytest -q -rs --cov=app
```

**8:30–10:00 · CI et conclusion.** Montrer les déclencheurs, les seuils de trois secondes et de 80 %, puis les contrôles Docker et frontend. Ne présenter un résultat distant que si la révision correspond. « La prochaine amélioration consiste à préserver l’action décisive lors de la réduction du contexte, puis à la tester sur des questions inédites. »

### Si la démonstration s’interrompt

En cas de 503, consulter [la disponibilité](http://127.0.0.1:8000/ready) et [la sonde de vie](http://127.0.0.1:8000/health). Si le moteur manque, vérifier le terminal MLX. Si la panne persiste, annoncer explicitement le passage aux preuves archivées du 25 décembre. Montrer la capture et le reçu, puis poursuivre les tests isolés en direct. Si Twilio est inaccessible, lire l’extrait local et signaler que la page distante n’a pas été vérifiée en séance.

## Échange avec le jury de 10 minutes

**Pourquoi RRF ?** Les scores BM25 et cosinus ont des échelles différentes. J’additionne les contributions 1 / (60 + rang) par identifiant. RRF est une méthode de classement. Le MRR est une mesure du premier rang utile.

**Pourquoi désactiver BGE ?** Sur dix questions, le rappel à cinq passe de 1,00 à 0,90. BGE perd une source dans chacune de deux comparaisons et ajoute une médiane de 1,629 s. Ce choix dépend du corpus étudié.

**Pourquoi 17 sur 27 ne mesure-t-il pas la qualité des réponses ?** Le contrôle exige une correspondance textuelle intégrale. Une phrase peut suffire, comme pour SMS-10. Une autre peut changer l’action à entreprendre, comme pour SMS-09. Le rejeu utilise le cosinus exact sur CPU et s’arrête avant Qwen.

**Les douze essais réussis prouvent-ils la fiabilité ?** Il s’agit de quatre formulations répétées trois fois. La suggestion isolée sur 30007 a une réponse partielle malgré des citations valides. Je ne généralise pas à de nouveaux incidents.

**Quelle qualité avez-vous mesurée ?** Sur 27 questions relues, 13 réponses, 13 abstentions et une clarification. Le [juge local](../testing/Ragas-V2.md) donne 0,335 en précision du contexte et 0,879 en rappel sur les 26 recherches. Sur les 13 réponses, la fidélité atteint 0,519 et la pertinence 0,188. La cible de fidélité de 0,85 reste à atteindre. Sur SMS-09, le système définit le code au lieu d’expliquer où le surveiller. Sur SMS-01, le juge pénalise une réponse pourtant adaptée. Ces deux cas montrent pourquoi il faut lire les réponses en plus des moyennes.

**Pourquoi diffuser si le texte est retenu ?** Les événements SSE permettent de suivre les phases et d’interrompre le calcul. Le modèle peut proposer un mauvais code ou une comparaison incomplète. Je retiens donc le texte jusqu’au contrôle. Un essai de préchargement devra mesurer le gain et préserver l’annulation.

**Que se passe-t-il avec deux demandes ?** Le superviseur admet deux calculs et peut retirer une requête en attente. La sonde de vie a répondu en 12,276 ms pendant l’[essai à deux demandes](../testing/M5.md). Les réponses ont pris 31,238 et 42,312 s. Le débit à forte charge reste inconnu.

**Que protège un UUID ?** Il identifie la session. Le déploiement local n’authentifie pas l’utilisateur. Avant tout accès partagé, il faut contrôler les droits sur les conversations, chiffrer les échanges et limiter la conservation.

**Le professeur peut-il tout lancer avec Docker ?** La conversation nécessite aussi un Mac Apple Silicon avec Metal, le moteur natif et ses poids. La [recette M8](../testing/M8.md) précise les caches utilisés. Le temps d’installation sans cache reste inconnu.

**À consigner après la répétition** — Date, révision, machine, durées réelles des trois parties, étapes réussies en direct, écarts et corrections. Aucun temps oral n’a encore été mesuré.

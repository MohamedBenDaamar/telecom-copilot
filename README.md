# twilioCopilot

**Mohamed BEN DAAMAR · Projet fédérateur individuel · BI-AI-3 · Décembre 2026**

twilioCopilot aide un technicien à interpréter les erreurs de livraison de SMS Twilio. Par exemple, le code **30003** oriente le diagnostic vers le téléphone du destinataire. Le code **30007** indique un filtrage par Twilio ou par l’opérateur. À lui seul, il ne permet pas d’identifier qui a bloqué le message ni pourquoi. L’assistant donne accès aux extraits qui étayent sa réponse. Il ne consulte aucun compte client et n’envoie aucun SMS.

[Rapport PDF](output/pdf/Rapport_Projet_AI_BD_BI_Mohamed_Ben_Daamar.pdf) · [Diapositives PDF](output/pdf/Soutenance_twilioCopilot.pdf) · [PowerPoint avec notes](docs/defense/twilioCopilot.pptx) · [Guide de démonstration](docs/defense/Guide.md) · [Exposé sur l’architecture](output/pdf/Discours_5min_twilioCopilot.pdf)

**Branche de soutenance** `docs/twiliocopilot-defense` · [Architecture](#architecture) · [Installation sur Mac](#déployer-la-version-m8) · [Évaluation](fiche_evaluation_ia.md) · [Registre des critères](docs/planning/Plan-TelecomCopilot.md)

## Démonstration et limites

Dans une nouvelle conversation, cliquer sur **Compare two codes**, garder cinq passages et laisser les filtres de code et de catégorie vides. La suggestion remplit la question suivante en anglais. Appuyer sur Entrée pour l’envoyer.

> How do errors 30003 and 30007 differ, and what should I check for each one?

![Comparaison des codes 30003 et 30007 avec le passage C5 ouvert dans le volet des sources](docs/benchmarks/multi-source/first.png)

Le 26 décembre, le moteur `287e16c` a répondu en **36,46 s** sur cet essai. La première phrase cite C1 et C2. Les vérifications s’appuient sur C3 pour le téléphone et sur C2 et C5 pour le filtrage. Les quatre citations correspondent aux extraits enregistrés. La réponse présente toutefois une infraction comme certaine alors que la fiche 30007 en fait une cause possible.

[Réponse et extraits](docs/benchmarks/multi-source/first.json) · [Sélection des cinq passages](docs/benchmarks/multi-source/after-selection.json) · [Essais précédents et méthode](docs/testing/Citations-multiples.md)

**Comment lire « Insufficient evidence » ?** L’interface utilise aussi ce libellé par défaut si le moteur renvoie `empty_generation`. Une sortie JSON illisible ou des références mal formées peuvent empêcher la constitution des phrases citées avant le contrôle du sens. Pour distinguer ce cas d’une recherche sans résultat, consulter `retrieved`, `ranking` et `abstention_reason` dans l’événement SSE `done`. Un [essai antérieur](docs/benchmarks/multi-source/before.json) montre une abstention malgré cinq passages retrouvés. Voir le [décodage des phrases](app/inference/conversation.py), le [contrôle des affirmations](app/generation.py) et les [messages de l’interface](frontend/app/workspace.tsx).

### Résultats de la campagne anglaise

Cette [campagne de 27 questions](docs/benchmarks/sms-en/TelecomCopilot-SMS-Checkpoint.json) précède la modification des citations multiples. Chaque question démarre sans historique, avec cinq passages au maximum. Le contrôle ciblé ci-dessus ne recalcule aucun de ces indicateurs.

| Mesure | Résultat enregistré |
|---|---|
| Réponses à 27 demandes | 26 réponses techniques et une clarification |
| Extraits attendus entièrement retrouvés | 43 sur 53 |
| Fidélité Ragas sur les 26 réponses notées | 0,562 pour une cible de 0,85 |
| Fidélité sur les 21 réponses comparables | 0,437 avant et 0,494 après |
| Durée médiane du moteur seul | 32,68 s |

La fidélité évalue l’appui des affirmations sur les passages retrouvés. La relecture humaine a donné 23 avis favorables initiaux. Les quatre cas signalés ont ensuite été comparés aux références du relecteur. Il n’y a pas eu de nouvelle notation individuelle des 27 réponses. [Évaluation détaillée](docs/report/chapters/05-evaluation-generation.md) · [Rapport complet](docs/report/Rapport.md) · [État des vérifications](docs/STATUS.md)

## Architecture

Le [corpus figé du 24 décembre](deployment/twilio.json) contient **34 fiches SMS** réparties en six catégories. Le [découpage par section](app/retrieval/index.py) produit **239 passages** de 256 caractères au plus. Le [catalogue des sources](data/sources.csv) délimite cette sélection dans le dictionnaire Twilio. L’interface est en anglais. Le moteur essaie de répondre dans la langue de la question.

```mermaid
flowchart TD
    A[34 fiches Twilio] --> B[Découpage par section et encodage E5]
    B --> C[Qdrant · 239 passages]
    E[Next.js] --> F[FastAPI]
    F <--> J[PostgreSQL · conversations et citations]
    F --> K[Moteur MLX · plan et contexte]
    K --> L[Catalogue, aide ou clarification]
    L --> F
    K -->|Diagnostic| M[Recherche dense E5]
    K -->|Diagnostic| D[Recherche lexicale BM25]
    C --> M
    C --> D
    M --> G[Fusion RRF]
    D --> G
    G --> H[BGE · 20 candidats au maximum]
    H --> I[Qwen3-4B · cinq passages par défaut]
    I --> V[Contrôle des références, du sens et de la couverture]
    V -->|Au plus une nouvelle tentative| I
    V -->|Réponse ou abstention| F
    F -->|Événements SSE| E
```

1. **Recherche.** Le [moteur](scripts/chat_worker.py) interroge les passages publiés par similarité avec `multilingual-e5-small` et par mots clés avec BM25. La [fusion RRF](app/retrieval/hybrid.py) combine les rangs avec `k=60`.
2. **Sélection.** [BGE et la sélection des passages](app/services/rag_engine.py) traitent jusqu’à 20 candidats. Pour une comparaison, le moteur répartit les passages entre les codes et privilégie les débuts de section disponibles. Aucun filtre final n’exclut une section en fonction de son titre.
3. **Réponse.** Qwen3-4B-Instruct en 4 bits produit des phrases associées à un ou plusieurs identifiants. Le serveur vérifie les références. Le modèle contrôle ensuite l’appui de chaque phrase et la couverture de la demande. Une réponse incomplète peut entraîner une nouvelle tentative puis une abstention. Les réponses de référence du banc d’essai restent hors du chemin de génération.

[Collecte](docs/data/corpus.md) · [Recherche hybride](docs/report/chapters/04-recherche-hybride.md) · [API et historique](docs/report/chapters/06-api-conversation.md) · [Déploiement et reprise](docs/testing/Production-EN.md)

## Déployer la version M8

Ce profil est destiné à une démonstration sur une machine de confiance. Il exécute Next.js, FastAPI, PostgreSQL, Qdrant et l’indexation dans Docker. **Le moteur natif reste indispensable** pour la recherche hybride et la génération Qwen. L’API communique avec lui via `host.docker.internal:18768`. Le Mac accède à Qdrant sur `127.0.0.1:16333`. Les ports publiés sont locaux. Il n’y a ni authentification des utilisateurs ni terminaison TLS. Ne pas exposer cette pile sur Internet.

### Choisir les ports

| Configuration | Interface | API | Qdrant | Moteur |
|---|---:|---:|---:|---:|
| [Déploiement M8 par défaut](docker-compose.prod.yml) | 3000 | 8000 | 16333 | 18768 |
| [Démonstration isolée](docs/benchmarks/deployment-en/ports.yml) | 23000 | 28000 | 16333 | 18768 |
| [Développement par défaut](docker-compose.yml) | 3000 | 8000 | 6333 | 8768 |

Les commandes ci-dessous utilisent les ports M8 par défaut. Pour la démonstration sur [127.0.0.1:23000](http://127.0.0.1:23000), préparer puis lancer le moteur comme indiqué ci-dessous. Dans le deuxième terminal, utiliser les commandes Compose de la [procédure isolée](docs/testing/Production-EN.md) avec le fichier de ports supplémentaire. Les deux configurations M8 partagent les ports de Qdrant et du moteur. Choisir une seule configuration à la fois.

### Préparer le Mac

Utiliser un Mac Apple Silicon avec Metal, Docker Desktop et Compose récent, Git et uv. La [configuration mesurée](docs/testing/M8.md) est un M4 de 16 Go. Les autres architectures n’ont pas été validées. Python 3.12 est géré par uv. Le premier lancement nécessite l’accès aux registres Docker, PyPI, npm et Hugging Face. Aucun compte Twilio, modèle distant payant ni fichier du Mac de développement n’est nécessaire. Chrome et Node locaux servent uniquement à la recette automatisée.

Pour partir de GitHub, récupérer la branche de soutenance dans un nouveau répertoire.

```bash
git clone --branch docs/twiliocopilot-defense --single-branch https://github.com/MohamedBenDaamar/telecom-copilot.git twilioCopilot
cd twilioCopilot
```

Depuis cette branche, créer une copie propre dans un emplacement partagé avec Docker Desktop. Vérifier la disponibilité des quatre ports du profil choisi. Si vous disposez déjà de l’archive des sources, décompressez-la dans un répertoire neuf, placez-vous à côté de `requirements.prod-native.txt` et exécutez uniquement la dernière commande du bloc.

```bash
dest=$(mktemp -d "$HOME/telecom-m8.XXXXXX")
git archive HEAD | tar -x -C "$dest"
cd "$dest"
pwd
uv run --isolated --python 3.12 --with-requirements requirements.prod-native.txt python -m scripts.production prepare
```

Conserver le chemin affiché. La préparation crée un mot de passe PostgreSQL aléatoire dans `.env` avec le mode 0600. Ne pas partager ce fichier. Conserver le même fichier pour retrouver les volumes lors d’une reprise. La commande vérifie les sources figées, télécharge E5 dans `data/cache/` et prépare BGE dans le cache du projet et Qwen dans le cache Hugging Face de l’utilisateur. Laisser la connexion active pour cette étape.

### Lancer le moteur et les services

Dans le premier terminal, depuis le répertoire préparé, lancer la commande suivante et la laisser active. Attendre `Chat worker listening on 127.0.0.1:18768` après le contrôle des modèles. La commande suivante utilise les dépendances mises en cache à l’étape précédente.

```bash
uv run --offline --isolated --python 3.12 --with-requirements requirements.prod-native.txt python -m scripts.production serve 2>&1 | tee data/cache/production-worker.log
```

Dans un deuxième terminal, rejoindre **le même répertoire** avec `cd`. Par défaut, le projet Compose s’appelle `telecom-production`. Pour chaque nouvelle installation indépendante, choisir un nom unique via `COMPOSE_PROJECT_NAME` et le conserver pour toutes les commandes de cette installation. Ne jamais reprendre celui du développement.

```bash
docker compose -f docker-compose.prod.yml up --build -d
docker compose -f docker-compose.prod.yml ps -a
docker compose -f docker-compose.prod.yml logs ingest
curl --retry 10 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:8000/ready
curl -fsS http://127.0.0.1:8000/api/v1/services
curl --retry 10 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:3000/ -o /dev/null
```

Le service ponctuel `ingest` doit terminer avec le code 0 et annoncer 34 documents et 239 passages. Les quatre services permanents doivent devenir sains. Ouvrir [twilioCopilot](http://127.0.0.1:3000), envoyer la comparaison 30003/30007, examiner les citations et actualiser. [Swagger](http://127.0.0.1:8000/docs) décrit l’API. Si le démarrage échoue, examiner `docker compose -f docker-compose.prod.yml logs --tail 50` et le terminal MLX. Une réponse 503 avec `worker=false` indique un moteur absent ou incompatible. Après correction, relancer la commande de démarrage.

### Arrêter et reprendre

Exécuter `docker compose -f docker-compose.prod.yml stop` puis interrompre le moteur avec Ctrl+C. Conserver le répertoire, son fichier privé, le nom de projet et les volumes. Pour reprendre, relancer le moteur puis Compose. Ne pas utiliser l’option de suppression des volumes.

L’[essai historique M8](docs/testing/M8.md) a mesuré 278 Mo pour le backend selon Docker, 85,280 s jusqu’aux réponses HTTP et 15,80 s pour la comparaison. Le démarrage a réutilisé des couches de construction et les poids Qwen. Le protocole complet inclut l’installation des outils de navigateur, la vérification des arrêts et le contrôle des données après redémarrage.

## Démarrer en local

Cette section décrit le profil de développement, distinct du déploiement M8. Docker seul permet de consulter le catalogue. Pour le diagnostic, préparer aussi l’index en M2 et le moteur en M5. Installer Python 3.11 ou plus récent, Docker et Docker Compose v2 ou plus récent, puis exécuter ces commandes à la racine du dépôt.

```bash
python3 scripts/init_env.py
docker compose up --build -d --wait --wait-timeout 150
docker compose ps
```

La première commande crée `.env` avec un mot de passe aléatoire et préserve tout fichier existant. En cas de configuration manuelle, renseigner les valeurs de `.env.example` dans `.env`, y compris un mot de passe non vide. Conserver ce fichier privé. Les ports hôtes sont configurables et limités à la boucle locale.

1. Ouvrir [Diagnostic SMS](http://127.0.0.1:3000). Dans **Twilio errors**, saisir `30007` ou `filtered` et ouvrir la fiche correspondante.
2. Effacer la recherche, sélectionner 30003 et comparer les vérifications proposées.
3. Consulter [Swagger](http://127.0.0.1:8000/docs) et le [tableau de bord Qdrant](http://127.0.0.1:6333/dashboard). Pour alimenter Qdrant, suivre la procédure ci-dessous.

| Service | Accès par défaut | Fonction |
|---|---|---|
| Next.js | 127.0.0.1:3000 | Conversation, fiches et état des bases au chargement |
| FastAPI | 127.0.0.1:8000 | `/health` pour le processus, `/ready` pour les deux bases, `/api/v1/catalogue` pour les 34 fiches |
| PostgreSQL | 127.0.0.1:5435 | Historique des questions, réponses et citations |
| Qdrant | 127.0.0.1:6333 | Stockage vectoriel persistant |

Pour arrêter les services en conservant les données, exécuter `docker compose down`. Pour tester la persistance dans un projet temporaire indépendant, lancer `python3 scripts/check_storage.py`. Seuls les volumes de ce projet temporaire sont supprimés à la fin du contrôle.

## M2 · Construire et interroger l’index

Le service ponctuel `ingest` utilise le profil Compose `tools`. Le premier lancement télécharge les fiches publiques et le modèle multilingue. Il suffit de lancer ces deux commandes depuis la racine du dépôt après l’initialisation de `.env`.

```bash
docker compose run --rm --build ingest
docker compose run --rm ingest python scripts/search_test.py --query "Que signifie 30003 ?" --category destination
```

La console affiche cinq passages avec score, catégorie, section et adresse d’origine. Retirer `--category destination` pour chercher dans les six catégories. L’alias `sms_current` désigne la collection validée. L’interface lit `/api/v1/catalogue` depuis l’instantané publié. La route historique `/api/v1/examples` conserve les quatre exemples de M1.

Pour comparer les deux tailles sur les [dix questions](data/retrieval_eval.json) et publier le meilleur résultat, exécuter la commande suivante.

```bash
docker compose run --rm ingest python scripts/ingest.py --benchmark
```

Ajouter `--refresh` pour télécharger à nouveau les articles. Le volume `source_cache` contient l’instantané, les poids et, après comparaison, le fichier `/srv/data/cache/benchmark.json`. Le volume Qdrant conserve les anciennes collections lors d’un changement de version. Une nouvelle collecte peut modifier l’empreinte du corpus et donc les résultats. Les [contrôles de M2](docs/testing/M2.md) détaillent les garanties et les limites.

## M3 · Recherche hybride et réordonnancement

La recherche M3 lance en parallèle la requête dense Qdrant et BM25 sur les mêmes passages, fusionne les rangs par identifiant avec RRF (`k=60`), puis réordonne les 20 candidats avec `BAAI/bge-reranker-base` pour retourner cinq passages. Le script conserve, pour chaque question, les rangs dense, BM25, RRF et réordonné ainsi que les temps séparés.

```bash
docker compose run --rm --build ingest python scripts/hybrid_test.py --output /srv/data/cache/m3.json
```

Comparer le résultat imprimé sous `M3_RESULT=` avec la [mesure historique M3](docs/benchmarks/m3.json). Le jeu de questions reste hors de l’index. La [recette M3](docs/testing/M3.md) précise le protocole et les limites de l’essai.

## M4 · Génération et évaluation aveugle

Les procédures de cette section décrivent les campagnes antérieures. Le [bilan anglais](docs/benchmarks/sms-en/TelecomCopilot-SMS-Checkpoint.json) conserve les notes antérieures et les nouvelles réponses.

**Revue documentaire du 25 décembre** — [Ouvrir les 30 réponses et décisions](docs/review/Evaluer-Web.html) · [Données JSON](docs/review/M4-revue-web.json). Les références et les décisions sont intégrées au fichier HTML. Le filtre « À revoir » isole les trois formulations à corriger. La revue assistée par modèle reste distincte de la saisie humaine et des scores Ragas.

Ouvrir le [formulaire de relecture](docs/review/Evaluer.html) dans un navigateur. Rédiger chaque référence à partir des passages affichés, puis choisir une décision. Télécharger la sauvegarde JSON pour reprendre ailleurs. Le jeu de référence s’exporte séparément dès que 15 cas métier au moins sont acceptés et que les six catégories sont représentées. Vérifier le fichier avant de l’intégrer au dépôt.

Le banc M4 prend les cinq premiers passages RRF par défaut. L’option `--rerank` active le réordonnancement BAAI. L’option historique `--section-aware` appartient au [banc M4](scripts/m4_grounded_eval.py). Le moteur de conversation utilise la sélection décrite dans [Architecture](#architecture). L’inférence reçoit uniquement la question et les passages. La table de relecture propose 30 questions avec références françaises et sources complètes. La relecture individuelle est terminée pour les 30 demandes. [Table de relecture](docs/review/M4-golden-review.md) · [Audit des 30 cas](docs/review/M4-audit.md)

La [fiche comparative](docs/testing/M4.md) rassemble les mesures par configuration. Le [protocole](docs/planning/Plan-M4.md) précise les conditions de rejeu des preuves figées et d’activation du juge indépendant.

Le [chapitre 5](docs/report/chapters/05-evaluation-generation.md) détaille le contrôle des citations, les quatre cas repris et les résultats de la série anglaise. Les [campagnes françaises](docs/testing/Dialogue-audit.md) utilisent des questions et des consignes différentes.

## M5 · Interroger le modèle local

La configuration testée associe Docker Desktop pour l’API, PostgreSQL et Qdrant à un moteur MLX sur Mac Apple Silicon. Utiliser l’index de M2 et le cache natif de M4. Pour préparer un Mac sans cache, après ingestion, copier l’instantané et l’encodeur depuis le volume puis télécharger une fois les poids publics de Qwen et BGE. Ignorer ce bloc si le cache est déjà prêt.

```bash
mkdir -p data/cache
docker compose run --rm -T --no-deps ingest tar -C /srv/data/cache -cf - twilio.json 761b726dd34fb83930e26aab4e9ac3899aa1fa78 | tar -xkf - -C data/cache
uv run --isolated --python 3.12 --with-requirements requirements.prod-native.txt python -m scripts.production prepare-models
```

Depuis la racine, laisser ce terminal ouvert. Les ports supposent les valeurs par défaut. Si le port publié de Qdrant change, exporter `QDRANT_URL` avant le lancement.

```bash
docker compose up -d --build --wait backend
HF_HUB_DISABLE_PROGRESS_BARS=1 uv run --isolated --python 3.12 --with-requirements requirements.prod-native.txt python -m scripts.chat_worker >> data/cache/m5-worker.log 2>&1
```

Dans un deuxième terminal, suivre le flux sans mise en tampon par curl. Reprendre l’UUID de session du premier événement pour consulter l’historique ou poser une autre question.

```bash
curl -N -H 'Content-Type: application/json' http://127.0.0.1:8000/api/v1/chat/stream \
  -d '{"prompt":"Quelle différence entre 30003 et 30007 et que dois-je vérifier dans chaque cas ?","top_k":5}'
read -r SESSION_ID
curl "http://127.0.0.1:8000/api/v1/sessions/$SESSION_ID/history"
```

Le serveur accepte un `prompt` de 1 à 2 000 caractères après retrait des espaces périphériques, un UUID `session_id` facultatif et un `top_k` entier de 1 à 20 (5 par défaut). Les filtres facultatifs `filters.code` et `filters.category` se cumulent. Le champ de filtre accepte cinq chiffres commençant par 3, conformément à la sélection locale. La saisie libre accepte aussi des codes absents de cette sélection. [Swagger](http://127.0.0.1:8000/docs) indique les six catégories. Le [stockage](app/repositories/history.py) fournit jusqu’à six tours récents de la même session pour la planification. En cas de référence au dialogue, la génération du diagnostic reçoit au plus les deux derniers tours comme contexte. Une opération concurrente sur le même UUID renvoie 409. Cet accès local sans authentification est réservé aux exemples publics.

Les événements `status` suivent les étapes. Dans le [diagnostic mesuré](docs/report/chapters/06-api-conversation.md), le serveur envoie le texte contrôlé en une seule fois après les sources. Le protocole permet aussi un brouillon. Les fragments `token` marqués `provisional` restent provisoires. `sources` annonce les citations validées. `correction` remplace le brouillon. Seul `done` confirme le texte final et sa sauvegarde. Annuler ou recevoir `error` retire le brouillon.

En développement, `/ready` vérifie PostgreSQL et Qdrant. En M8, la présence de `CHAT_COLLECTION` ajoute le contrôle du moteur. La [route](app/main.py) `/api/v1/services` vérifie les bases, le moteur et le nombre de passages dans l’index. Le moteur écoute par défaut sur le port 8768 en développement et 18768 en M8. Un corps invalide renvoie HTTP 422, un moteur inaccessible avant l’ouverture renvoie HTTP 500. En cours de flux, traiter `error` comme un échec terminal. [Recette reproductible](docs/testing/M5.md) · [Chapitre 6](docs/report/chapters/06-api-conversation.md)

## M6 · Résoudre un incident dans le navigateur

Un [aperçu hors ligne](output/preview/TelecomCopilot.html) présente les vues historiques de M6. Il reproduit la comparaison de M6 sur des données archivées. La version contextuelle nécessite de redémarrer ensemble le moteur, le backend et le frontend depuis la même révision. La recherche dans l’historique porte sur les titres conservés dans le navigateur.

Après le démarrage de M5, ouvrir [Diagnostic SMS](http://127.0.0.1:3000). L’API autorise le navigateur sur `http://127.0.0.1` et `http://localhost` avec le port `WEB_PORT` de Compose (3000 par défaut). Le panneau des services vérifie aussi la taille de l’index et la connexion au moteur toutes les trente secondes lorsque la page est visible. La sonde ne lance aucune inférence.

1. Sélectionner **Compare two codes** pour remplir la zone de saisie. Ajuster **Filters** si nécessaire. Le nombre de passages va de 1 à 20. Une catégorie et un code peuvent être combinés. Pour comparer plusieurs codes, laisser le filtre de code vide.
2. Appuyer sur Entrée ou sur la flèche. Maj + Entrée insère une ligne. La recherche, le chargement et la génération suivent les événements de M5. **Stop** coupe la connexion et le processus de calcul associé.
3. Ouvrir une citation dans la réponse. Le volet présente le passage exact, son score de recherche et le lien Twilio. Le navigateur mesure le délai jusqu’au premier fragment public. Le temps total se termine à la réception de `done`. La moyenne porte sur les passages cités, sans recompter un marqueur répété.
4. Actualiser la page ou sélectionner un titre de l’historique pour relire les tours de PostgreSQL. **New conversation** démarre une autre session. Une relance peut se rapporter aux codes déjà affichés. **Delete conversation** retire les tours de PostgreSQL et l’entrée locale après confirmation. Le navigateur conserve localement les UUID, le début de la première question et les chronométrages. Effacer le stockage local supprime cet accès depuis ce profil sans effacer les lignes en base. Utiliser des exemples sans données client.

### Captures de la recette

Les [quatre suggestions de M6](docs/testing/M6-starters.md) ont été testées sur une version antérieure. Les captures ci-dessous et leurs temps correspondent à la campagne M6 antérieure.

La confirmation locale initiale a donné un premier fragment après **31,67 s** et une réponse complète en **31,69 s**. Le modèle avait commencé à produire du contenu interne après 2,45 s de génération. Le contrôle intégral de M5 retarde l’affichage. Le score moyen de 90,35 % est un score de recherche.

**Bureau · 1 440 × 900.** Les suggestions préremplissent la question. Le panneau de droite s’ouvre au clic sur une citation. Sur la capture de la comparaison, le passage sélectionné concerne les vérifications associées à 30007.

![Question, réponse, chronométrages et volet Twilio](docs/benchmarks/m6-final/sources.png)

**Mobile · 390 × 844.** À gauche, le menu donne accès aux conversations. Au centre, les filtres sont réglés sur quatre passages de la catégorie Destination et le code 30003. À droite, la citation C1 présente le texte d’origine et son URL.

| Accueil | Paramètres | Passage cité |
|---|---|---|
| ![Accueil mobile](docs/benchmarks/m6-final/mobile.png) | ![Filtres mobiles](docs/benchmarks/m6-final/mobile-filtres.png) | ![Source mobile](docs/benchmarks/m6-final/mobile-source.png) |

[Accueil bureau](docs/benchmarks/m6-final/accueil.png) · [Génération et arrêt](docs/benchmarks/m6-final/generation.png) · [Conversation terminée](docs/benchmarks/m6-final/conversation.png)

## M7 · Qualité et intégration continue

Le [bilan de la branche](docs/testing/Production-EN.md) sépare la durée de Pytest du temps de préparation. Les chiffres suivants sont historiques.

Sur l’archive Git de `900d81f`, la suite isolée a réussi **173 tests en 1,71 s** avec **90,02 %** de couverture des lignes de `app/`. Le processus complet a duré 2,313 s. Trois tests facultatifs sont ignorés dans cet environnement. Les deux essais des SDK avec transport simulé ont réussi séparément. Le test d’inférence MLX reste volontairement désactivé pour M7.

Utiliser Python 3.12 comme en CI et Node 22 pour le frontend. Les tests Python standard bloquent les sockets réseau. Les services Docker, les poids des modèles et les clés de fournisseurs sont inutiles pour cette suite.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.dev.txt
ruff check .
ruff format --check .
mypy app
python -m compileall -q app scripts
python -m pytest -v -rs --cov=app --cov-report=term-missing
python scripts/check_scope.py
python scripts/check_catalog.py
(cd frontend && npm ci --no-audit --no-fund && npm run typecheck && npm run build)
```

Le [workflow GitHub Actions](.github/workflows/ci.yml) s’exécute sur chaque push et pull request. Il exige une couverture globale d’au moins 80 % et une durée de session Pytest strictement inférieure à 3 s. Les vérifications du stockage, de l’interface sous Docker et de la recherche restent séparées. Les six tâches ont réussi sur la [PR n° 2](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51801243775) puis sur [main](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51801960792) après fusion. Sur `54d97c5`, 189 tests ont réussi en 2,445 s, avec trois tests facultatifs ignorés et 90,12 % de couverture. [Recette et sorties](docs/testing/M7.md) · [Chapitre 8](docs/report/chapters/08-qualite.md)

Le [protocole de recette](docs/testing/M1.md) décrit les contrôles de panne et de reprise. Le [chapitre 2](docs/report/chapters/02-infrastructure.md) décrit la répartition des services entre le Mac et Docker.

## Dossier de soutenance

[Inscription](docs/Inscription.md) · [Discours de deux minutes](output/pdf/Discours_court_twilioCopilot.pdf) · [Discours de cinq minutes](output/pdf/Discours_5min_twilioCopilot.pdf) · [Exposé complet](output/pdf/Discours_twilioCopilot.pdf) · [Vérification des exports](docs/testing/M9.md)

Les documents historiques conservent parfois le nom TelecomCopilot. La branche de soutenance contient les livrables twilioCopilot. Le [registre de recette](docs/planning/Plan-TelecomCopilot.md) indique les critères encore ouverts et les preuves associées.

## Contrôle du cadrage

Depuis la racine, exécuter `python3.12 scripts/check_scope.py`. L'option `--release` exige aussi un jeu de référence relu et les preuves des critères obligatoires. Les contrôles structurels ne remplacent ni l'évaluation des réponses ni les essais de déploiement.

## Méthode de travail

Une branche par tâche. Définir les critères avant de coder, tester, documenter, vérifier les preuves et actualiser le rapport, les diapositives, les notes, le discours, les exports et les preuves avant fusion. Conserver la configuration locale hors Git. Versionner les exemples de configuration, les scripts et les résultats reproductibles expurgés de toute donnée client.

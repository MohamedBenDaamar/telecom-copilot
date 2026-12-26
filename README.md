# TelecomCopilot

Aide au diagnostic des échecs de livraison de SMS à partir de la documentation publique de Twilio. Projet fédérateur individuel · BI-AI-3 · **Mohamed BEN DAAMAR**

**V2 · branche locale en cours de validation** — [Protocole et limites](docs/testing/V2.md) · [Plan](docs/planning/Plan-V2.md) · [Fiche d’évaluation](fiche_evaluation_ia.md). Les fiches proviennent de l’instantané Twilio. Un plan de lecture typé pilote le diagnostic. Le worker reclasse les candidats avec BGE. Le modèle vérifie les affirmations puis la réponse complète avant publication. Voir le [fonctionnement du diagnostic](docs/testing/Diagnostic-semantique.md). Les mesures et diapositives M3–M9 documentent les versions antérieures.

[Audit des citations et du juge](docs/testing/Dialogue-audit.md) · [Seconde lecture par question](docs/benchmarks/v2-blind-assessment.json) · [Rejeu du filtre](docs/benchmarks/claims-focus.json)

**Essai local du dialogue contextuel** — [État, limites et commandes](docs/testing/Dialogue-contextuel.md). Après préparation des caches E5, Qwen et BGE décrite dans le protocole V2, lancer `bash scripts/try_dialogue.sh` et ouvrir [le profil isolé](http://127.0.0.1:13000) après démarrage du moteur. Utiliser Ctrl+C puis `bash scripts/try_dialogue.sh --stop` pour arrêter cet essai. La version de soutenance reste celle des essais antérieurs.

**Questions générales** — Avec `bash scripts/try_dialogue.sh --web`, une question classée hors périmètre propose une [recherche externe sur demande](docs/testing/Web.md). La recette réseau reste à faire.

**Soutenance** — [Rapport PDF](output/pdf/Rapport_Projet_AI_BD_BI_Mohamed_Ben_Daamar.pdf) · [Diapositives PDF](output/pdf/Soutenance_TelecomCopilot.pdf) · [Présentation modifiable avec notes](docs/defense/TelecomCopilot.pptx) · [Guide de démonstration et questions du jury](docs/defense/Guide.md)

Le [rapport en français](docs/report/Rapport.md) distingue les essais historiques, le choix des passages et les observations dans le navigateur. La [revue technique](docs/testing/M4-evaluation.md) relève que les 27 demandes traitables conservent leurs codes, mais que seulement 17 conservent tous leurs extraits après réduction du contexte. Les [30 décisions individuelles](docs/review/M4-relecture-individuelle.md) donnent 27 références SMS sur six catégories. La [comparaison Ragas](docs/testing/Dialogue-audit.md) montre une hausse de couverture de 48,1 % à 63,0 % et une baisse de fidélité de 0,519 à 0,353. Le correctif suivant a été vérifié sur les classements enregistrés. [Vérification des livrables et procédure d’export](docs/testing/M9.md)

**M8 · Déploiement local sur Mac Apple Silicon** — [Procédure de reproduction](#déployer-la-version-m8) · [Preuves](docs/testing/M8.md) · [Chapitre 9](docs/report/chapters/09-deploiement.md). La conversation nécessite le moteur MLX sur le Mac en plus de Docker.

**M6 · Espace de diagnostic** — [Ouvrir TelecomCopilot](http://127.0.0.1:3000) après démarrage de Compose et du moteur natif décrit dans la section M5. [Recette navigateur](docs/testing/M6.md) · [Chapitre 7](docs/report/chapters/07-interface.md)

**M5 · Conversation locale** — [Essais sur 239 passages](docs/testing/M5.md) et [exemples HTTP](requests.http). Le backend diffuse les réponses vérifiées et conserve les tours terminés. Le moteur Qwen fonctionne sur le Mac.

**M2 · Recherche vectorielle en console** — 34 fiches et 239 passages dans l’[essai de référence](docs/report/chapters/03-ingestion.md). Le découpage par défaut limite chaque extrait à 256 caractères.

**M1 · Consultation locale** — La première version utilisait quatre fiches. La route `/api/v1/catalogue` fournit maintenant les 34 fiches avec résumé français et extrait original. Ce filtre textuel sert à valider le parcours entre le navigateur et l’API. Les chapitres 4 et 5 présentent les essais de recherche et de génération.

- [Plan de réalisation et critères de recette](docs/planning/Plan-TelecomCopilot.md)
- [Introduction du rapport](docs/report/chapters/01-cadrage.md)
- [Catalogue de 34 sources et protocole de collecte](docs/data/corpus.md)
- [Références proposées pour relecture humaine](data/benchmark_candidates.json)
- [Contrôles du cadrage](docs/testing/M0.md)

## Déployer la version M8

Ce profil est destiné à une démonstration sur une machine de confiance. Il exécute Next.js, FastAPI, PostgreSQL, Qdrant et l’indexation dans Docker. **Le moteur natif reste indispensable** pour la recherche hybride et la génération Qwen. L’API communique avec lui via `host.docker.internal:18768`. Le Mac accède à Qdrant sur `127.0.0.1:16333`. Les ports publiés sont locaux. Il n’y a ni authentification des utilisateurs ni terminaison TLS. Ne pas exposer cette pile sur Internet.

### Préparer le Mac

Utiliser un Mac Apple Silicon avec Metal, Docker Desktop et Compose récent, Git et uv. La [configuration mesurée](docs/testing/M8.md) est un M4 de 16 Go. Les autres architectures n’ont pas été validées. Python 3.12 est géré par uv. Le premier lancement nécessite l’accès aux registres Docker, PyPI, npm et Hugging Face. Aucun compte Twilio, modèle distant payant ni fichier du Mac de développement n’est nécessaire. Chrome et Node locaux servent uniquement à la recette automatisée.

Depuis cette branche, créer un répertoire neuf dans un emplacement partagé avec Docker Desktop. Si les ports 3000 et 8000 servent au développement, exécuter d’abord `docker compose stop frontend backend` dans le dépôt de développement. Laisser les bases de développement en place. Les ports 16333 et 18768 doivent aussi être libres.

```bash
dest=$(mktemp -d "$HOME/telecom-m8.XXXXXX")
git archive HEAD | tar -x -C "$dest"
cd "$dest"
pwd
uv run --isolated --python 3.12 --with-requirements requirements.prod-native.txt python -m scripts.production prepare
```

Conserver le chemin affiché. Si la remise est déjà une archive M8, l’extraire dans un répertoire neuf puis y lancer la dernière commande. La préparation crée un mot de passe PostgreSQL aléatoire dans `.env` avec le mode 0600. Ne pas partager ce fichier. Conserver le même fichier pour retrouver les volumes lors d’une reprise. La commande vérifie les sources figées, télécharge E5 dans `data/cache/` et prépare Qwen dans le cache Hugging Face de l’utilisateur. Laisser la connexion active pour cette étape.

### Lancer le moteur et les services

Dans le premier terminal, depuis le répertoire préparé, lancer la commande suivante et la laisser active. Attendre `Chat worker listening on 127.0.0.1:18768` après le contrôle des deux modèles. La commande suivante utilise les dépendances mises en cache à l’étape précédente.

```bash
uv run --offline --isolated --python 3.12 --with-requirements requirements.prod-native.txt python -m scripts.production serve 2>&1 | tee data/cache/production-worker.log
```

Dans un deuxième terminal, rejoindre **le même répertoire** avec `cd`. Par défaut, le projet Compose s’appelle `telecom-production`. Pour chaque nouvelle installation indépendante, choisir un nom unique via `COMPOSE_PROJECT_NAME` et le conserver pour toutes les commandes de cette installation. Ne jamais reprendre celui du développement.

```bash
docker compose -f docker-compose.prod.yml up --build -d
docker compose -f docker-compose.prod.yml ps -a
docker compose -f docker-compose.prod.yml logs ingest
curl -fsS http://127.0.0.1:8000/ready
curl --retry 10 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:3000/ -o /dev/null
```

Le service ponctuel `ingest` doit terminer avec le code 0 et annoncer 34 documents et 239 passages. Les quatre services permanents doivent devenir sains. Ouvrir [TelecomCopilot](http://127.0.0.1:3000), envoyer la comparaison 30003/30007, examiner les citations et actualiser. [Swagger](http://127.0.0.1:8000/docs) décrit l’API. Si le démarrage échoue, examiner `docker compose -f docker-compose.prod.yml logs --tail 50` et le terminal MLX. Une réponse 503 avec `worker=false` indique un moteur absent ou incompatible. Après correction, relancer la commande de démarrage.

### Arrêter et reprendre

Exécuter `docker compose -f docker-compose.prod.yml stop` puis interrompre le moteur avec Ctrl+C. Conserver le répertoire, son fichier privé, le nom de projet et les volumes. Pour reprendre, relancer le moteur puis Compose. Pour remettre le développement sur les mêmes ports, exécuter `docker compose start --wait backend frontend` dans son dépôt d’origine. Ne pas utiliser l’option de suppression des volumes.

L’[essai M8](docs/testing/M8.md) a mesuré 278 Mo pour le backend selon Docker, 85,280 s jusqu’aux réponses HTTP et 15,80 s pour la comparaison. Le démarrage a réutilisé des couches de construction et les poids Qwen. Le protocole complet inclut l’installation des outils de navigateur, la vérification des arrêts et le contrôle des données après redémarrage.

## Démarrer en local

Prérequis : Python 3.11 ou plus récent, Docker et Docker Compose v2 ou plus récent. Depuis la racine du dépôt, avec le moteur Docker actif, exécuter les commandes suivantes.

```bash
python3 scripts/init_env.py
docker compose up --build -d --wait --wait-timeout 150
docker compose ps
```

La première commande crée `.env` avec un mot de passe aléatoire et préserve tout fichier existant. En cas de configuration manuelle, renseigner les valeurs de `.env.example` dans `.env`, y compris un mot de passe non vide. Conserver ce fichier privé. Les ports hôtes sont configurables et limités à la boucle locale.

1. Ouvrir [Diagnostic SMS](http://127.0.0.1:3000). Ouvrir **Fiches Twilio** dans le menu puis saisir « filtre » pour retrouver 30007 puis ouvrir sa fiche Twilio.
2. Effacer la recherche, sélectionner 30003 et comparer les vérifications proposées.
3. Consulter [Swagger](http://127.0.0.1:8000/docs) et le [tableau de bord Qdrant](http://127.0.0.1:6333/dashboard). Pour alimenter Qdrant, suivre la procédure ci-dessous.

| Service | Accès par défaut | Fonction |
|---|---|---|
| Next.js | 127.0.0.1:3000 | Conversation, fiches et état des bases au chargement |
| FastAPI | 127.0.0.1:8000 | `/health` pour le processus, `/ready` pour les deux bases, `/api/v1/examples` pour les fiches |
| PostgreSQL | 127.0.0.1:5435 | Historique des questions, réponses et citations |
| Qdrant | 127.0.0.1:6333 | Stockage vectoriel persistant |

Pour arrêter les services en conservant les données, exécuter `docker compose down`. Pour tester la persistance dans un projet temporaire indépendant, lancer `python3 scripts/check_storage.py`. Seuls les volumes de ce projet temporaire sont supprimés à la fin du contrôle.

## M2 · Construire et interroger l’index

Le service ponctuel `ingest` utilise le profil Compose `tools`. Le premier lancement télécharge les fiches publiques et le modèle multilingue. Il suffit de lancer ces deux commandes depuis la racine du dépôt après l’initialisation de `.env`.

```bash
docker compose run --rm --build ingest
docker compose run --rm ingest python scripts/search_test.py --query "Que signifie 30003 ?" --category destination
```

La console affiche cinq passages avec score, catégorie, section et adresse d’origine. Retirer `--category destination` pour chercher dans les six catégories. L’alias `sms_current` désigne la collection validée. L’interface web conserve les quatre exemples de M1.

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

Le résultat imprimé sous `M3_RESULT=` est à reporter dans `docs/benchmarks/m3.json`. Le jeu de questions reste hors de l’index. La [recette M3](docs/testing/M3.md) précise le protocole et les limites de l’essai.

## M4 · Génération et évaluation aveugle

**Revue documentaire du 25 décembre** — [Ouvrir les 30 réponses et décisions](docs/review/Evaluer-Web.html) · [Données JSON](docs/review/M4-revue-web.json). Les références et les décisions sont intégrées au fichier HTML. Le filtre « À revoir » isole les trois formulations à corriger. La revue assistée par modèle reste distincte de la saisie humaine et des scores Ragas.

Ouvrir le [formulaire de relecture](docs/review/Evaluer.html) dans un navigateur. Rédiger chaque référence à partir des passages affichés, puis choisir une décision. Télécharger la sauvegarde JSON pour reprendre ailleurs. Le jeu de référence s’exporte séparément dès que 15 cas métier au moins sont acceptés et que les six catégories sont représentées. Vérifier le fichier avant de l’intégrer au dépôt.

Le banc M4 prend les cinq premiers passages RRF par défaut. L’option `--rerank` active le réordonnancement BAAI. La variante `--section-aware` privilégie les descriptions pour les définitions et les solutions pour le dépannage. L’inférence reçoit uniquement la question et les passages. La table de relecture propose 30 questions avec références françaises et sources complètes. La relecture individuelle est terminée pour les 30 demandes. [Table de relecture](docs/review/M4-golden-review.md) · [Audit des 30 cas](docs/review/M4-audit.md)

La [fiche comparative](docs/testing/M4.md) rassemble les mesures par configuration. Le [protocole](docs/planning/Plan-M4.md) précise les conditions de rejeu des preuves figées et d’activation du juge indépendant.

Le chapitre 5 donne les commandes de rejeu Docker, de génération native sur Mac et d’évaluation locale avec Ragas, ainsi que les mesures et les refus enregistrés. [Chapitre 5](docs/report/chapters/05-evaluation-generation.md) · [État de coordination](docs/STATUS.md)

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

Le serveur accepte un `prompt` de 1 à 2 000 caractères après retrait des espaces périphériques, un UUID `session_id` facultatif et un `top_k` entier de 1 à 20 (5 par défaut). Les filtres facultatifs `filters.code` et `filters.category` se cumulent. Le champ de filtre accepte cinq chiffres commençant par 3, conformément à la sélection locale. La saisie libre accepte aussi des codes absents de cette sélection. [Swagger](http://127.0.0.1:8000/docs) indique les six catégories. L’UUID délimite la mémoire des trois derniers tours. Une opération concurrente sur le même UUID renvoie 409. Cet accès local sans authentification est réservé aux exemples publics.

Les événements `status` suivent les étapes. Les fragments `token` marqués `provisional` restent provisoires. `sources` annonce les citations validées. `correction` remplace le brouillon. Seul `done` confirme le texte final et sa sauvegarde. Annuler ou recevoir `error` retire le brouillon.

Le contrôle `/ready` vérifie les bases. Le service natif écoute séparément sur la boucle locale au port 8768. Un corps invalide renvoie HTTP 422, un moteur inaccessible avant l’ouverture renvoie HTTP 500. En cours de flux, traiter `error` comme un échec terminal. [Recette reproductible](docs/testing/M5.md) · [Chapitre 6](docs/report/chapters/06-api-conversation.md)

## M6 · Résoudre un incident dans le navigateur

Un [aperçu hors ligne](output/preview/TelecomCopilot.html) présente les vues de la nouvelle interface. Il reproduit la comparaison de M6 sur des données archivées. La version contextuelle nécessite de redémarrer ensemble le moteur, le backend et le frontend depuis la même révision. La recherche dans l’historique porte sur les titres conservés dans le navigateur.

Après le démarrage de M5, ouvrir [Diagnostic SMS](http://127.0.0.1:3000). L’API autorise le navigateur sur `http://127.0.0.1` et `http://localhost` avec le port `WEB_PORT` de Compose (3000 par défaut). Le panneau des services vérifie aussi la taille de l’index et la connexion au moteur toutes les trente secondes lorsque la page est visible. La sonde ne lance aucune inférence.

1. Sélectionner **Comparer deux codes** pour remplir la zone de saisie. Ajuster **Filtres** si nécessaire. Le nombre de passages va de 1 à 20. Une catégorie et un code peuvent être combinés. Pour comparer plusieurs codes, laisser le filtre de code vide.
2. Appuyer sur Entrée ou sur la flèche. Maj + Entrée insère une ligne. La recherche, le chargement et la génération suivent les événements de M5. **Arrêter** coupe la connexion et le processus de calcul associé.
3. Ouvrir une citation dans la réponse. Le volet présente le passage exact, son score de recherche et le lien Twilio. Le premier jeton est mesuré à la réception du premier fragment public validé. Le temps total se termine à la réception de `done`. La moyenne porte sur les passages cités, sans recompter un marqueur répété.
4. Actualiser la page ou sélectionner un titre de l’historique pour relire les tours de PostgreSQL. **Nouvelle conversation** démarre une autre session. Une relance peut se rapporter aux codes déjà affichés. **Supprimer la conversation** retire les tours de PostgreSQL et l’entrée locale après confirmation. Le navigateur conserve localement les UUID, le début de la première question et les chronométrages. Effacer le stockage local supprime cet accès depuis ce profil sans effacer les lignes en base. Utiliser des exemples sans données client.

### Captures de la recette

Les [quatre suggestions](docs/testing/M6-starters.md) disposent d’une recette distincte après correction de la sélection des passages. Les captures ci-dessous et leurs temps correspondent à la campagne M6 antérieure.

La confirmation locale initiale a donné un premier fragment après **31,67 s** et une réponse complète en **31,69 s**. Le modèle avait commencé à produire du contenu interne après 2,45 s de génération. Le contrôle intégral de M5 retarde l’affichage. Le score moyen de 90,35 % est un score de recherche.

**Bureau · 1 440 × 900.** Les suggestions préremplissent la question. Le panneau de droite s’ouvre au clic sur une citation. Sur la capture de la comparaison, le passage sélectionné concerne les vérifications associées à 30007.

![Question, réponse, chronométrages et volet Twilio](docs/benchmarks/m6-final/sources.png)

**Mobile · 390 × 844.** À gauche, le menu donne accès aux conversations. Au centre, les filtres sont réglés sur quatre passages de la catégorie Destination et le code 30003. À droite, la citation C1 présente le texte d’origine et son URL.

| Accueil | Paramètres | Passage cité |
|---|---|---|
| ![Accueil mobile](docs/benchmarks/m6-final/mobile.png) | ![Filtres mobiles](docs/benchmarks/m6-final/mobile-filtres.png) | ![Source mobile](docs/benchmarks/m6-final/mobile-source.png) |

[Accueil bureau](docs/benchmarks/m6-final/accueil.png) · [Génération et arrêt](docs/benchmarks/m6-final/generation.png) · [Conversation terminée](docs/benchmarks/m6-final/conversation.png)

## M7 · Qualité et intégration continue

Sur l’archive Git de `900d81f`, la suite isolée a réussi **173 tests en 1,71 s** avec **90,02 %** de couverture des lignes de `app/`. Le processus complet a duré 2,313 s. Trois tests facultatifs sont ignorés dans cet environnement. Les deux essais des SDK avec transport simulé ont réussi séparément. Le test d’inférence MLX reste volontairement désactivé pour M7.

Utiliser Python 3.12 comme en CI et Node 22 pour le frontend. Les tests Python standard bloquent les sockets réseau. Les services Docker, les poids des modèles et les clés de fournisseurs sont inutiles pour cette suite.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.dev.txt
ruff check .
ruff format --check .
mypy app
python -m pytest -v -rs --cov=app --cov-report=term-missing
python scripts/check_scope.py
python scripts/check_catalog.py
(cd frontend && npm ci --no-audit --no-fund && npm run typecheck && npm run build)
```

Le [workflow GitHub Actions](.github/workflows/ci.yml) s’exécute sur chaque push et pull request. Il exige une couverture globale d’au moins 80 % et une durée de session Pytest strictement inférieure à 3 s. Les vérifications du stockage, de l’interface sous Docker et de la recherche restent séparées. Les six tâches ont réussi sur la [PR n° 2](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51801243775) puis sur [main](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51801960792) après fusion. Sur `54d97c5`, 189 tests ont réussi en 2,445 s, avec trois tests facultatifs ignorés et 90,12 % de couverture. [Recette et sorties](docs/testing/M7.md) · [Chapitre 8](docs/report/chapters/08-qualite.md)

Le [protocole de recette](docs/testing/M1.md) décrit les contrôles de panne et de reprise. Le [chapitre 2](docs/report/chapters/02-infrastructure.md) distingue les mesures du socle des objectifs de recherche.

## Parcours cible

```mermaid
flowchart TD
    A[Documentation Twilio] --> B[Découpage par section]
    B --> C[Qdrant HNSW]
    B --> D[BM25]
    E[Next.js] --> F[FastAPI]
    F --> K[Plan de lecture et mémoire de session]
    K --> C
    K --> D
    K --> L[Catalogue et aide]
    C --> G[Fusion RRF]
    D --> G
    G --> H[Cross-Encoder BGE · 20 candidats au maximum]
    H --> I[Qwen avec cinq passages par défaut]
    I -->|Brouillon SSE| E
    I --> V[Validation des affirmations et citations]
    V --> J[Historique PostgreSQL]
    V -->|Confirmation ou correction| E
```

## Contrôle du cadrage

Depuis la racine, exécuter `python3.12 scripts/check_scope.py`. L'option `--release` exige aussi un jeu de référence relu et les preuves des critères obligatoires. Les contrôles structurels ne remplacent ni l'évaluation des réponses ni les essais de déploiement.

## Méthode de travail

Une branche par tâche. Définir les critères avant de coder, tester, documenter, vérifier les preuves et intégrer les résultats au rapport avant fusion. Conserver la configuration locale hors Git. Versionner les exemples de configuration, les scripts et les résultats reproductibles expurgés de toute donnée client.

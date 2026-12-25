# Dialogue contextuel · journal de réalisation

## Référence avant modification

Le [plan](../planning/Plan-dialogue-contextuel.md) est figé à `e30df1d`. La branche locale `feat/contextual-dialogue` part de ce point. Les deux scripts de l’[audit](Audit-dialogue.md) reproduisent les fichiers JSON à l’identique avant modification. Ils restent les témoins de la logique historique et ne mesurent pas le nouvel aiguillage. Les 34 fiches et les 239 passages proviennent de la même copie. Aucune décision humaine récupérée dans les fichiers du projet. Le dossier de référence, les reçus et les candidats sont conservés.

## Réserve pour la validation ultérieure

Préparer douze conversations inédites sans les inclure dans les exemples de développement. Couvrir les six catégories, une relance ordinale, une correction, deux langues, un mélange de codes connus et inconnus, une ambiguïté numérique, un filtre contradictoire, le refus d’une action externe et l’isolation entre sessions. Les exemples de l’audit sont des tests de régression. Enregistrer chaque tour, y compris les refus, et distinguer essais avec doublures, rejeu hors ligne et essai du moteur réel.

## Candidat du 25 décembre 2026

Le code mesuré correspond à `3669582`. Cette version reste isolée de la démonstration publiée. Les quinze critères obligatoires validés sur la révision antérieure demeurent des résultats historiques. Le contrôle de remise signale toujours l’absence du jeu humain.

### Contrat et choix de conception

- Les quatre suggestions restent disponibles. Les 34 fiches du catalogue associent un résumé français maintenu avec le corpus à l’extrait anglais qui ouvre la description. Les identifiants de passage sont recalculés depuis la copie versionnée. Une consultation directe n’a pas de rang de recherche.
- Pour une saisie de codes seuls ou séparés par « vs », le moteur consulte les fiches en lot dans l’ordre de la demande. Pour une question libre, Qwen3-4B propose une opération, un sujet, une référence éventuelle, une catégorie, les quantités et une reformulation. Pydantic refuse les champs non prévus. Une seconde tentative est permise en cas de sortie invalide, puis le serveur demande une précision. Il n’existe pas de correspondance entre une question de démonstration et une réponse stockée.
- Le serveur résout les références avec les trois derniers tours de la session, les filtres et les codes présents. Il présente les limites et les capacités à partir des métadonnées du service. Les indications de format concernent uniquement les fiches locales. Une demande d’accès au compte n’ouvre aucune connexion au fournisseur.
- Le diagnostic conserve E5 et BM25 en parallèle pour le classement, la fusion RRF et la vérification de chaque affirmation. Une reformulation ne sert qu’à la recherche. La question transmise à la génération précise les références résolues. Une comparaison réserve des places aux codes demandés. Pour une question ciblée, le modèle reçoit les passages sans réduction supplémentaire. L’API recoupe l’identifiant, l’URL, le code, le titre, la section et le texte de chaque nouvelle citation technique avec la copie de référence.
- Le flux ouvre par `preparing`. Selon le chemin il peut annoncer `loading`, `planning`, `retrieving` et `generating`. Les sources et fragments publics suivent la validation. Le statut final distingue réponse documentée, définition partielle avec code absent, aide et abstention. Une proposition factuelle refusée ne devient pas une réponse partielle. Les anciens tours restent lisibles.
- Une opération simultanée sur le même UUID reçoit 409. Ce verrou est local au processus FastAPI unique du déploiement. Le client peut supprimer la conversation après confirmation. Le serveur masque certains numéros, adresses, jetons et identifiants usuels avant stockage. Le masquage reste heuristique. Conserver un usage local, sans données client, sans exposition publique du service.
- Le mode par défaut conserve un processus par demande. `CHAT_KEEP_WARM=1` autorise la réutilisation d’un processus disponible et de l’encodeur. BM25 suit la collection courante, vérifiée à chaque recherche. Une interruption ou une sortie invalide retire le processus. L’essai de ce mode avec MLX reste à faire.

### Vérifications reproductibles

| Épreuve | Observation | Limite |
|---|---|---|
| Archive Git, Python 3.12.13 | 205 tests réussis en 2,58 s, 3 facultatifs ignorés, couverture applicative 91,19 % | Avertissement de dépréciation Starlette. Services simulés |
| Ruff, formatage, mypy, typage TypeScript, compilation Next.js | Réussite, 17 fichiers contrôlés par mypy | Dépendances locales déjà installées |
| Rejeu des scripts historiques | Les deux fichiers JSON d’audit sont identiques octet pour octet, y compris le rejeu E5 sur processeur | L’ancien filtre reste le témoin de départ |
| [Sous-processus de consultation](../benchmarks/dialogue-lookup.json) | 34 codes seuls, 561 paires « vs », 3 absences et 34 paires mixtes. Les 632 sorties ont le statut et les citations attendus | Aucun test de compréhension libre ni de qualité du français dans ce décompte |
| Composants React sous jsdom 25 | Recherche parmi 34 fiches, 4 suggestions, flux, pagination, message partiel, suppression confirmée, restauration des filtres, arrêt simulé | Transport simulé et données du catalogue réel |
| Configuration du profil isolé | Syntaxe Bash et résolution de Compose réussies | Socket Docker refusé, réseau local indisponible, lancement de Chromium impossible et aucun périphérique Metal accessible |

Depuis la racine, avec les dépendances de développement Python et frontend installées, utiliser les commandes suivantes. Le test des composants attend jsdom 25 sur le chemin des modules Node et le même environnement Python actif.

```bash
python -m pytest -q --cov=app
ruff check .
ruff format --check .
mypy app
python scripts/check_scope.py
python scripts/check_catalog.py
python -m scripts.check_dialogue | cmp - docs/benchmarks/dialogue-lookup.json
node tests/workspace_dom.cjs
npm --prefix frontend run typecheck
npm --prefix frontend run build
bash scripts/try_dialogue.sh --check
```

### Essai réel à effectuer avant bascule

Sur un Mac avec Docker Desktop, uv, Python 3.12, les dépendances natives en cache, les poids Qwen et le répertoire E5 de M8, lancer `bash scripts/try_dialogue.sh`. Le script vérifie E5 et teste le chargement de Qwen avant le démarrage de la pile isolée. Le projet Compose `telecom-dialogue` utilise ses propres volumes. L’interface écoute sur [13000](http://127.0.0.1:13000), l’API sur 18000, PostgreSQL sur 15435, Qdrant sur 16334 et le moteur sur 18769. Conserver le terminal ouvert. Après l’essai, interrompre le moteur puis utiliser `bash scripts/try_dialogue.sh --stop`. Les volumes sont conservés.

Dans un second terminal, avec les dépendances de développement, lancer `python -m scripts.check_dialogue --port 18000 --live data/cache/dialogue-01.jsonl`. Choisir un nom neuf pour chaque campagne. Les 46 demandes d’audit ont chacune une session. Douze conversations réservées ajoutent trois tours chacune. Les 82 demandes peuvent prendre plusieurs dizaines de minutes. Seuls les textes et les UUID sont envoyés. Le contrôle de restauration compare les identifiants, le texte et les citations après chaque requête. Une restauration réussie ne démontre pas la qualité du contenu.

Examiner les refus, les formulations inconnues, les corrections de sujet, la conservation des conditions, les preuves manquantes, les temps à froid et à chaud. Vérifier séparément les quatre suggestions, l’arrêt effectif, le redémarrage, les deux largeurs d’écran et les pannes. Les 632 contrôles structurels ne permettent de conclure ni sur les seuils de compréhension du plan, ni sur la fidélité Ragas, ni sur le délai de 800 ms. Le jeu humain, la répétition et la remise restent ouverts. Maintenir les supports de soutenance sur la version précédemment démontrée jusqu’à validation native.

## Régression constatée pendant le premier essai utilisateur

Le 25 décembre, trois demandes libres de catalogue ont reçu une demande de précision identique après 12 à 16 secondes. La comparaison suivie de contrôles a été interprétée comme un volume. Les tests de consultation exacte à eux seuls ne couvraient aucun de ces chemins.

Plan de correction avant modification du moteur

1. Séparer la navigation documentaire de la génération de diagnostics. Mesurer une sélection sémantique avec E5 local sur les demandes de catalogue, les relances et des contre-exemples. N’enregistrer aucun texte de réponse par question.
2. Déduire les quantités de leurs unités ou du contexte numérique explicite. Empêcher une annotation erronée du modèle de faire disparaître des codes de comparaison. Conserver le contrôle des actions et des filtres.
3. Rejouer les saisies utilisateur par le véritable point d’entrée du moteur, puis contrôler la sélection hybride des deux codes et des deux vérifications. Distinguer les décisions, les preuves retrouvées et la qualité de la génération native.

### Correction et vérification du 25 décembre · code `0022b1e`

L’ancienne interprétation pouvait perdre des codes si le modèle les classait comme quantités. Le serveur ne s’appuie désormais que sur le contexte numérique observable pour cette décision. Il traite la comparaison avec contrôles comme un diagnostic nécessitant les deux rubriques pour chaque code. Qwen produit toujours les explications à partir des sources. Pour une demande générale de catalogue, E5 compare localement la saisie aux descriptions des fonctions. Une décision incertaine ou une demande ciblée retourne au planificateur. Le texte affiché vient des fiches. Les seuils internes de similarité et d’écart de rang sont expérimentaux, sans valeur de probabilité. Le motif exact des trois anciennes clarifications reste inconnu, car les sorties internes n’ont pas été conservées.

**Essai dans le navigateur sur le profil 13000 déjà démarré.** Nouvelle session, cinq passages par demande. Durées de la saisie à la réception de la confirmation finale, relevées à l’écran pendant la correction.

| Demande | Avant | Après | Résultat observé |
|---|---:|---:|---|
| Inventaire abrégé en anglais | 15,26 s | 1,97 s | 30001 à 30005, cinq sources |
| Relance avec la mention Twilio | 15,77 s | 1,53 s | Cinq définitions et accès aux 34 fiches |
| Liste complète en français avec fautes | 12,13 s | 1,58 s | Cinq définitions et 29 fiches restantes |
| Page suivante | — | 1,98 s | 30006, 30007, 30008, 30010 et 30017, cinq sources |
| Comparaison 30003 et 30007 avec vérifications | 13,41 s | 31,61 s | Deux descriptions et deux contrôles, quatre citations |

Avant correction, les quatre temps mesuraient des clarifications inadaptées. Pour la comparaison corrigée, le premier fragment visible est arrivé à 31,59 s. Le panneau des sources présente C1 et C3 pour 30003, C2 et C4 pour 30007. La vérification de conformité proposée pour 30007 ne permet pas de déterminer qui a bloqué cet envoi. La réponse alterne encore tutoiement et vouvoiement. Aucun des temps observés ne respecte le repère de 800 ms.

Après ajustement des descriptions de navigation, les trois formulations initiales ont de nouveau abouti à la première page dans le sous-processus réel. Le [rejeu E5 sur processeur](../benchmarks/navigation-e5.json) couvre neuf formulations, six changements de page jusqu’à la dernière fiche et six demandes laissées au planificateur. Reproduction avec `python -m scripts.check_navigation` dans l’environnement natif disposant des poids E5. Ces exemples de développement ne constituent pas un jeu indépendant. Les 632 consultations exactes donnent la même empreinte. La suite standard passe avec 220 tests en 2,32 s, trois tests facultatifs ignorés, 91,36 % de couverture et un avertissement de dépréciation. Ruff, formatage, mypy et contrôle du catalogue ont réussi. Les essais navigateur sont des observations ponctuelles. La campagne complète, les critères M4 et la remise restent à vérifier.

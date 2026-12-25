# Recette des quatre suggestions SMS

## Protocole

Sur le Mac M4 de 16 Gio, le frontend Next.js de production et l’API de Compose utilisent Qdrant, PostgreSQL et le moteur natif Qwen3-4B-Instruct-2507 sur quatre bits. Les poids sont en cache disque. Chaque question démarre un nouveau processus MLX. Aucune réponse n’est rejouée dans le navigateur.

Les questions proviennent des boutons de la page, dans l’ordre de l’interface. Chaque clic remplit le champ, puis Playwright clique sur Envoyer. Le test exige cinq passages sans filtre, un seul POST et une seule ligne relue en base. Il compare les fragments reçus et la réponse de PostgreSQL, vérifie les marqueurs et ouvre les liens vers les extraits. Chaque mesure du navigateur commence à l’envoi. La première correspond au premier fragment validé. La seconde s’arrête à la réception de `done`. Le délai interne du premier jeton part du début de la génération.

Le [protocole de départ](../planning/Plan-starters.md) et le [chapitre 7](../report/chapters/07-interface.md) décrivent le défaut signalé. La première [exécution réelle](../benchmarks/m6-starters/starter-live.json) a refusé la quatrième question. Les [traces internes de diagnostic](../benchmarks/m6-starters/initial-diagnostics.json) contiennent des propositions brutes, y compris une réponse rejetée. Elles ne sont pas diffusées par le serveur.

Les [essais de mise au point 1](../benchmarks/m6-starters/starter-run1.json) et [2](../benchmarks/m6-starters/starter-run2.json) ont ensuite rendu les quatre réponses. Une faute après un verbe modal négatif dans la première série a entraîné une correction grammaticale avant validation, introduite pendant la deuxième série. Ces deux séries sont exclues de la confirmation qui utilise la même version de bout en bout.

## Reproduction

Après le [démarrage local](../../README.md), avec Playwright 1.56.1 et Chrome installés comme pour [M6](M6.md), choisir de nouveaux chemins. Les fichiers existants ne sont pas écrasés. Les commandes suivantes supposent les ports par défaut et un instantané local `data/cache/twilio.json` identique à l’index.

```bash
docker compose up -d --no-deps --build --wait frontend
node tests/browser_starters.cjs data/cache/confirmation-a.json
node tests/browser_starters.cjs data/cache/confirmation-b.json
node tests/browser_starters.cjs data/cache/confirmation-c.json
python -m scripts.verify_starters data/cache/confirmation-a.json data/cache/confirmation-b.json data/cache/confirmation-c.json
```

Relancer le moteur natif après toute modification de sa version. Pour le diagnostic local, définir `CHAT_TEST_TRACES=1` dans les terminaux du moteur et du test. Le test réserve les UUID de ses propres sessions. Le moteur consigne alors les preuves, les sorties brutes et les motifs de rejet sous `data/cache/starter-traces`. Ne pas activer cette option pour des données client.

## Lecture des réponses

- **Comparaison 30003 et 30007.** Deux descriptions et deux contrôles distincts. La réponse oppose le téléphone indisponible au filtrage par Twilio ou par l’opérateur. Elle recommande de contrôler le téléphone et la conformité de l’usage.
- **Téléphone injoignable.** La vérification porte sur l’alimentation et la qualité du signal. La reconnexion et le nouvel essai sont conditionnés à un signal faible.
- **Filtrage.** Le code indique un blocage. La fiche ne permet pas d’attribuer l’incident à un acteur précis. Le contrôle de conformité s’appuie sur le début des solutions, sans présenter l’escalade comme une première action obligatoire.
- **Destination.** Un numéro inconnu peut ne plus exister. La seconde situation recouvre la ligne fixe ou le cas où le numéro court ne peut pas atteindre l’opérateur de destination. La vérification du format E.164 et celle du type de ligne s’appuient chacune sur leur propre fiche.

Les articles sources sont [30003](https://www.twilio.com/docs/api/errors/30003), [30007](https://www.twilio.com/docs/api/errors/30007), [30005](https://www.twilio.com/docs/api/errors/30005) et [30006](https://www.twilio.com/docs/api/errors/30006). Le contrôle porte sur les passages de l’instantané indexé. Les propositions en attente de relecture M4 ne sont pas des entrées du test.

## Douze résultats de confirmation

Les trois séries consécutives correspondent aux fichiers [3](../benchmarks/m6-starters/starter-run3.json), [4](../benchmarks/m6-starters/starter-run4.json) et [5](../benchmarks/m6-starters/starter-run5.json). Les temps sont en secondes. La première durée interne part du lancement de la génération. Les deux autres partent de l’envoi par le navigateur.

| Série | Bouton | Résultat | Premier contenu brut | Premier fragment public | Fin | Marqueurs et codes |
|---|---|---|---:|---:|---:|---|
| 1 | Comparaison | Réponse | 2,326 | 21,927 | 21,936 | C1 (30003) · C3 (30003) · C2 (30007) · C4 (30007) |
| 1 | Téléphone | Réponse | 2,250 | 11,576 | 11,581 | C1 (30003) |
| 1 | Filtrage | Réponse | 2,202 | 11,531 | 11,538 | C1 (30007) · C2 (30007) |
| 1 | Destination | Réponse | 2,006 | 25,227 | 25,242 | C1 (30005) · C2 (30006) · C3 (30005) · C4 (30006) |
| 2 | Comparaison | Réponse | 2,094 | 21,414 | 21,426 | C1 (30003) · C3 (30003) · C2 (30007) · C4 (30007) |
| 2 | Téléphone | Réponse | 2,294 | 12,370 | 12,388 | C1 (30003) |
| 2 | Filtrage | Réponse | 2,070 | 11,603 | 11,613 | C1 (30007) · C2 (30007) |
| 2 | Destination | Réponse | 2,185 | 26,639 | 26,666 | C1 (30005) · C2 (30006) · C3 (30005) · C4 (30006) |
| 3 | Comparaison | Réponse | 2,377 | 22,629 | 22,640 | C1 (30003) · C3 (30003) · C2 (30007) · C4 (30007) |
| 3 | Téléphone | Réponse | 1,913 | 11,682 | 11,689 | C1 (30003) |
| 3 | Filtrage | Réponse | 2,336 | 12,071 | 12,082 | C1 (30007) · C2 (30007) |
| 3 | Destination | Réponse | 2,350 | 26,934 | 26,948 | C1 (30005) · C2 (30006) · C3 (30005) · C4 (30006) |

Le [relevé des rangs](../benchmarks/m6-starters/ranks.json) associe chaque UUID aux cinq passages retrouvés, aux marqueurs transmis pour la proposition et aux scores RRF avant normalisation. Les 33 citations correspondent à l’instantané, y compris leur texte complet après alignement sur les phrases. Les 12 réponses ont passé les contrôles dès la première proposition. Les trois rangs non cités 2 à 4 du diagnostic téléphone ont un ordre différent dans le rejeu hors ligne. Les identifiants et les rangs de tous les passages cités concordent.

Pour contrôler les reçus archivés depuis la racine avec le cache local et l’environnement Python du backend, exécuter la commande suivante.

```bash
python -m scripts.verify_starters docs/benchmarks/m6-starters/starter-run3.json docs/benchmarks/m6-starters/starter-run4.json docs/benchmarks/m6-starters/starter-run5.json
```

# 8. Quelles vérifications le logiciel a-t-il passées ?

Les essais distinguent trois situations. Les tests automatisés isolent les composants du réseau. Le navigateur peut recevoir un incident simulé. Les essais de bout en bout interrogent le véritable moteur local. Chacun répond à une question différente.

## Résultats du 26 décembre 2026

| Vérification | Résultat et portée |
| --- | --- |
| Suite Python complète | 334 tests réussis, 3 ignorés, un avertissement de dépendance. |
| Couverture du code applicatif | 88,27 % des instructions de app, pour une cible de 80 %. |
| Durée locale sous couverture | 4,25 s. Le seuil de la CI impose moins de 3 s. |
| Contrôles statiques | Ruff et mypy passent. Le contrôle de types et la construction Next.js passent aussi. |
| API en conditions réelles | 18 contrôles réussis, dont les liens du catalogue et le rejet des requêtes invalides. |

La suite Python est passée de 4,56 s avant le changement de nom à 4,25 s sur f0928bc. Les 18 contrôles API précèdent ce changement. Les résultats locaux ne prouvent pas la réussite de GitHub Actions sur cette nouvelle révision.

## Incidents et reprise

Le navigateur affiche une erreur exploitable quand le serveur refuse des paramètres ou quand le moteur est arrêté. Une coupure réseau, un flux incomplet et une erreur pendant le flux ont aussi été simulés. Chaque essai a envoyé une seule requête.

Deux hypothèses de l’ancien test navigateur ne correspondent plus à l’interface. Il attend un brouillon public et son sélecteur de catégorie trouve deux champs. Les contrôles séparés ont visé le champ visible et le texte validé. Le test historique demande encore une mise à jour.

> Recette du logiciel, docs/benchmarks/deployment-en/application.html et checks.txt. Seuils, .github/workflows/ci.yml. Procédure et limites, docs/testing/Production-EN.md.

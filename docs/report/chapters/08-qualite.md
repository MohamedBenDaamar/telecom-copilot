# 8. Quelles vérifications le logiciel a-t-il passées ?

Les essais distinguent trois situations. Les tests automatisés isolent les composants du réseau. Le navigateur peut recevoir un incident simulé. Les essais de bout en bout interrogent le véritable moteur local. Chacun répond à une question différente.

## Résultats avant la correction des citations

| Vérification | Résultat et portée |
| --- | --- |
| Suite Python complète | 334 tests réussis, 3 ignorés, un avertissement de dépendance. |
| Couverture du code applicatif | 88,27 % des instructions de app, pour une cible de 80 %. |
| Durée locale sous couverture | De 2,69 à 2,93 s après précompilation. Le seuil de 3 s concerne la session Pytest. |
| Contrôles statiques | Ruff et mypy passent. Le contrôle de types et la construction Next.js passent aussi. |
| API en conditions réelles | 18 contrôles réussis, dont les liens du catalogue et le rejet des requêtes invalides. |

GitHub mesure 3,470 s sur b77078c. Après précompilation, la même suite prend 2,481 s sur 5c5d8d7 et 3,264 s sur 2987da1. Le seuil reste incertain. Sur trois archives locales, la médiane atteint 2,71 s dans Pytest. Le processus complet prend de 3,53 à 3,80 s. Les 18 contrôles API précèdent le changement de nom.

## Incidents et reprise

Le navigateur affiche une erreur exploitable quand le serveur refuse des paramètres ou quand le moteur est arrêté. Une coupure réseau, un flux incomplet et une erreur pendant le flux ont aussi été simulés. Chaque essai a envoyé une seule requête.

Deux hypothèses de l’ancien test navigateur ne correspondent plus à l’interface. Il attend un brouillon public et son sélecteur de catégorie trouve deux champs. Les contrôles séparés ont visé le champ visible et le texte validé. Le test historique demande encore une mise à jour.

> Preuves dans docs/benchmarks/deployment-en, fichiers application.html, ci-python.txt et python-clean.txt. Seuils dans .github/workflows/ci.yml. Méthode, docs/testing/Production-EN.md.

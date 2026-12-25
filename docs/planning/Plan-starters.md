# Diagnostic des suggestions de la page d’accueil

1. Rejouer les quatre questions du navigateur, sans filtres avec cinq passages, sur les 239 passages du cache. Examiner les extraits avant la génération et conserver le cas 30007 signalé.
2. Appliquer la priorité aux débuts de section déjà utilisée pour les comparaisons aux demandes portant sur un code unique. Respecter les filtres et le nombre de passages. Préciser les deux codes de la comparaison de destinations. Garder les contrôles de fidélité et d’abstention.
3. Tester la sélection des preuves, les filtres incompatibles, les questions hors sujet et le parcours des quatre boutons. Vérifier séparément les réponses réelles avec le moteur natif. Conserver les échecs et les durées.
4. Documenter les résultats reproductibles, les limites et la recette restante au chapitre 7. Ne modifier ni le jeu de référence ni les traces antérieures.

## Contrôles réalisés le 25 décembre

La suite standard a réussi 139 tests, dont six nouveaux contrôles. Trois tests optionnels ont été ignorés. Ruff, le formatage, le contrôle du périmètre, TypeScript et la construction Next.js de production ont réussi. Le rejeu hors ligne est décrit au chapitre 7.

## Recette native prévue avant exécution

Après application du correctif, reconstruire le frontend et relancer le processus principal du moteur MLX pour charger la nouvelle version. Utiliser l’environnement Playwright de M6 et un chemin de sortie disponible.

```bash
node tests/browser_starters.cjs data/cache/starter-live.json
```

Examiner les quatre réponses dans le navigateur, vérifier le sens des réponses et conserver le reçu. Le test vérifie les identifiants des codes cités. La qualité des diagnostics et les quatre mesures Ragas relèvent de M4.

## Suite du diagnostic après reprise sur M6

Le premier passage réel doit rester distinct des trois passages de confirmation. Recueillir les temps du navigateur et ceux du serveur. Examiner la proposition brute rejetée, les entrées du modèle, le contenu exact des passages et la réponse retenue. Une correspondance des numéros de code ne suffit pas à garantir le bien-fondé des conseils.

Pour les questions ciblées, sélectionner les sections selon la demande sans renuméroter les preuves. Conserver les contrôles de support, de complétude et de citation. Vérifier que les deux diagnostics restent distincts, que les possibilités restent conditionnelles et que le conseil donné répond à la question. Rejouer les quatre boutons trois fois sur la version retenue. Maintenir M7 en pause.

## Recette effectuée

Le [détail des douze demandes](../testing/M6-starters.md) et le [chapitre 7](../report/chapters/07-interface.md) conservent les premiers refus, les corrections et la confirmation finale. M7 reste en pause.

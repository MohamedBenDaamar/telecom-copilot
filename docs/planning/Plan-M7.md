# M7 · Tests isolés et intégration continue

Branche `feat/m7-quality-ci` depuis `c05f987`. Les exigences de la séance 6 sont consignées aux lignes M7-01 et M7-02 du [registre](Plan-TelecomCopilot.md). La correction du volet Sources précède ce jalon.

1. Mesurer la suite initiale et inventorier les dépendances facultatives. Fixer les versions des outils de développement hors des images de production.
2. Isoler les entrées et sorties des tests, y compris les modèles, les appels payants, le stockage et le réseau. Exercer les coroutines, les bornes de top_k, les refus 422, le flux SSE et ses erreurs. Vérifier la fusion RRF et cibler aussi les chemins peu couverts. Conserver les tests existants et les règles de validation des réponses.
3. Mesurer toutes les lignes exécutables de l’application avec pytest-cov, imposer au moins 80 % et chronométrer la suite standard complète, cible inférieure à trois secondes. Distinguer le temps Pytest, le temps du processus et les essais optionnels.
4. Contrôler Ruff, le format et les types de l’application avec mypy. Sur push et pull request, ajouter les vérifications Python et frontend de production en gardant les contrôles du périmètre, du stockage, du navigateur et de la recherche Docker.
5. Rejouer les vérifications locales, contrôler les douze preuves de suggestions et l’intégrité des archives. Consigner les sorties, limites et échecs dans la recette, le README, le chapitre 8 et le journal. Garder M7-02 ouvert jusqu’aux réussites observées sur PR et main. Maintenir M4 ouvert et les décisions humaines intactes. Commit local uniquement.

## Suivi de la publication

1. Vérifier la révision publiée, le compte, les auteurs et les messages. Conserver l’historique d’origine.
2. Attendre les six tâches du push et de la demande de fusion, puis contrôler les six tâches sur la branche principale après la fusion.
3. Consigner les liens, les révisions, les durées JUnit, les tests ignorés et la couverture. Distinguer les contrôles simulés de la génération native.
4. Après vérification des résultats, mettre à jour M7-02, le chapitre 8 et le PDF. Vérifier ensuite les liens, le registre et le rendu.

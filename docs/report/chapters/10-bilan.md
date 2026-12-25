# 10. Conclusion et suites du projet

TelecomCopilot permet à un technicien de passer d’un code d’erreur à un contrôle documenté. Dans la comparaison de production, l’utilisateur peut lire les deux diagnostics, examiner les quatre extraits et retrouver l’échange après redémarrage. Il peut aussi interrompre un calcul qui ne lui est plus utile.

## Du classement à la réponse

Le rejeu du sélecteur retrouve les codes attendus sur les 27 questions traitables. Pourtant, après réduction du contexte, seules 17 questions conservent l’intégralité de leurs extraits de référence. La copie intégrale d’un paragraphe n’est pas toujours nécessaire. En revanche, supprimer une condition ou remplacer une action par une autre peut modifier la décision du technicien.

## Ce qui change dans la V2

Un plan structuré de Qwen distingue le catalogue, l’aide et le diagnostic. Le catalogue présente les titres de l’instantané. Pour une explication, la recherche combine les rangs dense et lexical puis BGE reclasse au plus vingt passages. La sélection réserve des places aux codes et aux sections demandés. Le technicien peut consulter le passage original et distinguer le score brut de sa transformation par une sigmoïde.

Sur 72 questions contenant des codes explicites, les filtres et la fusion ont conservé les identifiants demandés dans tous les lots de candidats. Le calcul emploie E5, un cosinus en mémoire et BM25 sur 239 passages. Cet essai s’arrête avant le reclassement. Il ne mesure ni la compréhension des questions ni la qualité des réponses.

## Conditions de validation

Dans le navigateur, la V2 a affiché le catalogue de 34 fiches par pages, expliqué le troisième code sur demande et cité quatre extraits pour comparer 30003 et 30007. Sur 30024, un essai a inversé expéditeur et destinataire malgré deux citations valides. Après correction, la réponse demande de vérifier le type d’expéditeur et son enregistrement. Sur les 27 questions relues, la couverture progresse de 48,1 % à 63,0 %. Le délai médian atteint 24,69 s. La fidélité mesurée de 0,353 reste sous la cible de 0,85.

Deux lectures par des modèles distincts, sans les références ni les notes, jugent huit réponses entièrement utiles avant modification et douze après. Sur cinq classements enregistrés, un correctif ultérieur rétablit les passages de dépannage écartés. Son effet sur les réponses reste à mesurer.

> Essais ciblés, docs/testing/V2-live.md. Recherche, docs/benchmarks/v2-candidate-pool.json. Résultats Ragas, fiche_evaluation_ia.md. Audit, docs/testing/Dialogue-audit.md.

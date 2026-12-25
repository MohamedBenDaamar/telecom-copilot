# V2 · conversation et conformité

Point de départ local `6517a19` du 25 décembre 2026. Les correctifs de routage précédents ont traité deux incidents documentés dans [la recette](../testing/Dialogue-contextuel.md). Ne pas les confondre avec une mesure V2. Suite initiale de 220 réussites, trois tests facultatifs ignorés et 91,36 % de couverture. Docker inaccessible dans la session de travail. Aucun changement de volumes ni de publication.

## Découpage et critères de sortie

| Lot | Travail et vérification |
|---|---|
| 0 | Conserver les reçus, identifier les réponses imposées et rejouer les demandes libres |
| 1 | Isoler transport, schémas, persistance, configuration et services. Erreurs 422 et 500 sans données sensibles |
| 2 | Plan typé de Qwen, outils en lecture seule, refus de paramètres arbitraires et deux tentatives au maximum |
| 3 | Catalogue issu de l'instantané, test d'ajout et retrait de fiche, citations exactes |
| 4 | Recherche dense et BM25 concurrentes, fusion k=60, vingt candidats, reclassement BGE obligatoire et cinq extraits par défaut |
| 5 | Contexte borné par session, listes, ordinaux, références et changements de sujet |
| 6 | Génération vérifiée, contrôle des affirmations, une correction et abstention si nécessaire |
| 7 | Flux réel de génération, distinction du brouillon et de la réponse finale, annulation et conservation de la seule réponse validée |
| 8 | Interface adaptative, navigation documentaire, états provisoires, extraits originaux et scores attribués |
| 9 | Isoler les références, préparer 140 contrôles et mesurer quatre métriques Ragas après revue humaine de 15 cas métier minimum sur six catégories |
| 10 | Tests, analyse statique, contrôle de dépendances et intégrité des sources, intégration native et navigateur à distinguer des simulations |
| 11 | Vérifier les prérequis, la reproductibilité et le redémarrage sur une installation isolée |
| 12 | Actualiser le rapport et la défense, valider la CI de la révision finale, répéter et vérifier la remise individuelle |

## Risques à rejouer

- « what r the diff codes err ? », « non mate code rrr twilio », « j e voudrere avoir tous les code erreur de twilio idiot » doivent permettre de parcourir le corpus sans boucle.
- « Quelle différence entre 30003 et 30007 et que dois-je vérifier dans chaque cas ? » demande deux sens et deux contrôles, sans confusion avec une quantité.
- Vérifier identité, code inconnu, quantité réelle, filtrage, nouvelle rubrique, troisième élément et question hors périmètre.
- Retirer les textes de service de dialogue.py, le CSV de définitions et le routage lexical de navigation.py du parcours de production. Conserver les contraintes de sécurité, de périmètre, de cohérence et de confidentialité.
- Ne publier aucun score synthétique comme mesure métier. Ne jamais assimiler la revue documentaire à une décision humaine.

Chaque lot fait l'objet d'un contrôle local et d'un commit. Les tests réels indisponibles restent ouverts. Les temps ne sont pas optimisés dans cette itération.

# Audit du dialogue et du catalogue SMS

Le point de départ est le contenu publié sur main à la révision `27f8ab5`. Ne pas modifier les mesures M4, les références, les décisions humaines ou les quatre exemples historiques.

1. Rejouer les formulations signalées et des variantes avec et sans code. Isoler la reconnaissance du code, le filtre de pertinence, la validation et la présentation des refus. Ne pas attribuer au modèle une décision prise avant son chargement.
2. Rapprocher les exemples de l’API, les fiches proposées par le navigateur, le manifeste et la copie Twilio. Distinguer le périmètre du corpus de celui du fournisseur.
3. Vérifier les cas limites, notamment erreurs inconnues, requêtes mixtes, filtres, hors périmètre et collisions avec les nombres ordinaires. Préserver les exigences de citation des diagnostics.
4. Consigner les observations reproductibles, les priorités, les limites et la recette dans la documentation et le chapitre technique. Distinguer les contrôles hors ligne de la validation réelle.

## Extension à la chaîne complète, sans modification fonctionnelle

Rejouer les demandes libres et les contrôles sur les 239 passages avec le modèle E5 en cache et la recherche cosinus exacte. Mesurer le classement, les filtres et le contexte transmis séparément. Rapprocher les échecs historiques des contrôles actuels, puis inspecter le dialogue, le stockage, la présentation des scores, les délais et la supervision. Distinguer les observations reproductibles des risques et des recommandations. Aucun changement de comportement ni déploiement.

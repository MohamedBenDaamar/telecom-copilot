# 10. Conclusion et suites du projet

TelecomCopilot permet à un technicien de passer d’un code d’erreur à un contrôle documenté. Dans la comparaison de production, l’utilisateur peut lire les deux diagnostics, examiner les quatre extraits et retrouver l’échange après redémarrage. Il peut aussi interrompre un calcul qui ne lui est plus utile.

## La principale limite se situe dans le choix des phrases

Le rejeu du sélecteur retrouve les codes attendus sur les 27 questions traitables. Pourtant, après réduction du contexte, seules 17 questions conservent l’intégralité de leurs extraits de référence. La copie intégrale d’un paragraphe n’est pas toujours nécessaire. En revanche, supprimer une condition ou remplacer une action par une autre peut modifier la décision du technicien.

Je propose de conserver l’action demandée et les conditions qui s’y rattachent. Une question sur le suivi d’un événement doit garder l’instruction de consultation des journaux. Il faudra mesurer l’effet de cette règle sur des cas inédits et conserver les refus au dénominateur.

## Deux conditions pour élargir l’usage

La première concerne la qualité. Une personne doit revoir les propositions sans connaître les prédictions, notamment les six formulations signalées. Après constitution d’un jeu accepté, l’évaluation Ragas pourra mesurer la fidélité, la pertinence et la qualité du contexte. La cible de fidélité de 0,85 reste un objectif.

La seconde concerne le délai. L’essai de comparaison a duré 15,80 s et aucun des douze envois de suggestions n’a respecté 800 ms. Une expérience utile serait de précharger le modèle tout en conservant l’interruption du travail et le contrôle avant affichage. Il faudrait alors comparer le temps du premier mot visible, la mémoire et la qualité sous plusieurs requêtes simultanées.

Le périmètre actuel reste celui d’une aide locale à la consultation documentaire. Une utilisation partagée exigerait également de protéger les accès aux conversations et de définir une politique de conservation des données.

## Pièces de soutenance

Le [rapport individuel](../../../output/pdf/Rapport_Projet_AI_BD_BI_Mohamed_Ben_Daamar.pdf) rassemble les dix chapitres. La [présentation](../../../output/pdf/Soutenance_TelecomCopilot.pdf) reprend le cas des erreurs 30003 et 30007. Le [guide de démonstration](../../defense/Guide.md) indique comment vérifier les citations et l’arrêt du processus.

La [revue technique](../../testing/M4-evaluation.md) et la [grille de relecture](../../review/M4-saisie.csv) distinguent les observations existantes des décisions attendues. Les [contrôles de remise](../../testing/M9.md) précisent les limites de la vérification locale.

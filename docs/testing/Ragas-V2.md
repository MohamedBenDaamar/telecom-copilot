# Évaluation Ragas de la V2

## Protocole avant mesure

1. Vérifier la révision 171, ses 27 références métier et les 239 passages figés. Garder les trois demandes de recherche Web hors du jeu SMS. Conserver les [limites des références](../review/M4-relecture-individuelle.md).
2. Envoyer chaque question seule à l’API du profil de dialogue local dans une session distincte. Conserver le résultat final, le classement, les citations et les temps. Vérifier la persistance. Sauvegarder chaque tour séparément pour reprendre après interruption.
3. Reconstituer les passages réellement sélectionnés. Vérifier les références, les identifiants, le texte et les citations avant toute notation. Signaler explicitement toute absence de contexte, sans injecter de passages de substitution.
4. Évaluer hors ligne avec Ragas 0.2.15, Qwen2.5-3B comme juge distinct du générateur Qwen3-4B et E5 multilingue. Mesurer la précision et le rappel du contexte sur les cas métier, la fidélité et la pertinence sur les réponses produites. Conserver les abstentions dans le calcul de couverture. Afficher les dénominateurs, les valeurs absentes et la comparaison au seuil de fidélité de 0,85.
5. Vérifier les reçus et les moyennes avant mise à jour de la matrice et du rapport. Un contrôle synthétique ou un essai sur les anciens candidats ne valide pas cette campagne.

# M5 · API de conversation et diffusion des réponses

## Périmètre arrêté avant implémentation

La branche `feat/m5-streaming-api` part de `4773fbe`. M4-01, M4-02 et M4-03 restent ouverts. Les références humaines, les reçus M4 et les volumes existants sont préservés. Le registre de la séance 4 du [plan directeur](Plan-TelecomCopilot.md) fixe les trois critères M5.

1. Décrire le contrat FastAPI asynchrone avec Pydantic v2 et Swagger. Prévoir un prompt de 1 à 2 000 caractères après suppression des espaces périphériques, un UUID de session facultatif, un filtre de catégorie et un entier strict top_k de 1 à 20, par défaut 5. Rejeter les champs inconnus. Documenter les appels dans requests.http.
2. Relier le backend Docker à un service local sur la boucle du Mac pour exécuter le modèle MLX de M4. Réutiliser E5, Qdrant, BM25, RRF et le générateur Qwen3-4B avec ses contrôles. Appliquer le filtre aux deux recherches. Limiter à deux processus simultanés sur la machine de 16 Gio. Interrompre et attendre le processus de calcul quand son client disparaît, y compris pendant la validation.
3. Diffuser avec sse-starlette dans l’ordre status → sources → token → done. Garder la proposition brute en mémoire jusqu’au contrôle complet des assertions et des citations. Restituer le texte validé ou une abstention par fragments. Mesurer le premier contenu brut, la fin des contrôles, le premier fragment émis et la durée totale. Mesurer séparément la réception côté client. Une erreur antérieure au flux permet un statut HTTP 500. Après envoi des en-têtes, terminer par une erreur SSE expurgée.
4. Enregistrer les tours terminés avec SQLAlchemy 2 asynchrone et asyncpg. Conserver session, ordre, question, réponse, paramètres et passages cités dans une transaction. Exposer la lecture de l’historique. Éviter toute ligne partielle après interruption.
5. Tester les limites, l’ordre, la validation, les erreurs et l’annulation avec des doubles isolés. Vérifier sur la pile existante les 239 passages, une réponse citée, une abstention, curl -N, les requêtes simultanées, l’arrêt réel du calcul et la relecture après redémarrage. Conserver les traces utiles sans données de connexion.
6. Mettre à jour la matrice à partir des preuves obtenues, le README, STATUS et le chapitre 6. Contrôler le gel de M4 puis enregistrer localement.

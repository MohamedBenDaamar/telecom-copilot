# M6 · Interface de diagnostic SMS

## Périmètre avant implémentation

Branche `feat/m6-chat-interface` depuis `620e605`. Les exigences de la séance 5 figurent aux lignes M6-01 et M6-02 du [registre](Plan-TelecomCopilot.md). Conserver les preuves M4 et M5 et les décisions humaines en attente.

1. Garder Next.js 14, React, TypeScript strict et Tailwind. Composer un espace de travail clair, une navigation bleu nuit et un volet de sources repliable. Proposer de vraies questions de dépannage. Conserver la consultation des quatre fiches et les contrôles de santé de la CI.
2. Autoriser explicitement les origines locales du frontend sur le port configuré. Utiliser fetch-event-source vers M5, une seule tentative par action, sans reconnexion au changement d’onglet. Transmettre uniquement la question, l’UUID et les paramètres autorisés. Interrompre la connexion avec AbortController.
3. Suivre les phases fournies par le serveur et le temps écoulé. Afficher uniquement les fragments validés de M5. Relier les marqueurs aux extraits complets, aux sections, aux scores normalisés et aux URL. Mesurer le délai de réception du premier fragment public et de done depuis l’envoi. Calculer le score moyen sur les passages cités. Distinguer refus, interruption et panne.
4. Indexer dans le navigateur les sessions créées sur cet appareil et leurs durées de réception. Relire les tours et les citations dans PostgreSQL via M5 après sélection et actualisation. Ne pas exposer de liste globale des échanges sans authentification.
5. Contrôler les types, la production, les anciens parcours CI et les origines autorisées. Avec Playwright contre Compose et MLX, tester une comparaison, les sources, une actualisation, une abstention, les filtres, les erreurs et l’arrêt. Corréler l’interruption au journal du processus et à l’historique. Conserver des captures bureau et mobile.
6. Reporter les mesures, limites et preuves dans le README, le registre, STATUS et le chapitre 7. Vérifier le gel des preuves antérieures et enregistrer localement sans publication.

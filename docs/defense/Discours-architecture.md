# twilioCopilot · Discours de soutenance

Mohamed BEN DAAMAR · Environ cinq minutes · Les horaires indiquent quand changer de diapositive.

## 01 · 0:00 · Le problème du technicien

Bonjour, je suis Mohamed Ben Daamar. Imaginez qu’un client vous appelle et vous dise « J’ai envoyé deux SMS. Aucun n’est arrivé. Est-ce que je dois les renvoyer ? » J’ai développé twilioCopilot pour aider le technicien à savoir quoi vérifier avant de répondre.

## 02 · 0:20 · Deux SMS, deux pistes

Pour le premier SMS, Twilio affiche le code 30003. Le téléphone était indisponible sur le réseau. Je demande donc au destinataire de vérifier que son téléphone est allumé et qu’il capte le réseau.

Pour le second, le code 30007 indique un filtrage. Je vais plutôt vérifier les règles de messagerie. Comment l’assistant retrouve-t-il ces deux conseils à partir d’une seule question ?

## 03 · 0:50 · De la question à la réponse

J’ai choisi une architecture RAG, ou génération augmentée par la recherche. L’assistant retrouve les extraits utiles avant de rédiger sa réponse.

Tout commence avant la première question. J’ai découpé 34 fiches officielles de Twilio en 239 passages. Le modèle multilingue E5 transforme chaque passage en une suite de nombres qui représente son sens. Qdrant conserve cette représentation avec le texte, le code d’erreur et le lien vers la fiche.

Quand le technicien saisit sa question dans l’interface Next.js, elle arrive dans FastAPI. Cette API vérifie les paramètres et transmet la demande au moteur local.

Le moteur lance deux recherches en parallèle. BM25 repère les termes exacts, comme 30003. De son côté, E5 permet de rapprocher une expression comme « mon téléphone ne capte plus » d’un passage rédigé en anglais.

## 04 · 2:00 · Pourquoi combiner les résultats ?

La méthode RRF fusionne les deux classements en utilisant la position de chaque passage. Ensuite, le modèle BGE relit jusqu’à vingt candidats avec la question pour les reclasser. Par défaut, les cinq passages retenus accompagnent la question envoyée au modèle Qwen3-4B, qui rédige une réponse en citant ses sources.

Le tableau montre pourquoi le premier résultat ne suffit pas. Lors de ces essais, BGE plaçait toujours une fiche utile en tête, mais deux comparaisons perdaient la seconde fiche. Le moteur répartit désormais les places entre les codes demandés.

## 05 · 2:35 · Ce que la relecture a révélé

La relecture a fait ressortir quatre cas. Pour deux d’entre elles, il manquait un extrait utile. Pour les deux autres, l’information était déjà là, mais la validation bloquait la réponse. Il fallait donc distinguer les erreurs de recherche des erreurs de validation.

## 06 · 2:55 · La qualité des réponses

Sur 27 questions en anglais, le moteur a fourni 26 réponses techniques. La fidélité mesure à quel point les extraits justifient les affirmations. Elle atteint 0,562 pour une cible de 0,85. Il reste donc essentiel de pouvoir consulter les sources.

## 07 · 3:15 · Une phrase, deux sources

Revenons à nos deux SMS. Sur cette capture, Qwen compare les deux erreurs dans une seule phrase. Vous voyez les références C1 et C2 à la fin. Chacune renvoie à une fiche différente.

Le serveur vérifie que les références correspondent aux codes cités. Le modèle vérifie ensuite si les extraits justifient la phrase et si la réponse couvre la demande. Il peut encore se tromper. Ici, le filtrage est certain, mais son motif exact reste inconnu.

## 08 · 3:50 · L’attente dans le navigateur

Pendant le calcul, FastAPI envoie les étapes de progression au navigateur. Sur cet essai, le premier texte vérifié est apparu après 36 secondes. C’est long pour un technicien qui attend avec un client au téléphone.

## 09 · 4:10 · Le déploiement et la mémoire

Docker héberge quatre services. On retrouve l’interface Next.js, l’API FastAPI et deux bases de données. Qdrant sert à retrouver les passages. PostgreSQL conserve les conversations terminées et leurs citations. Après un redémarrage, j’ai pu rouvrir la conversation testée sans redemander la réponse au modèle.

Le moteur d’IA tourne directement sur mon Mac pour profiter de l’accélération matérielle avec MLX. Si ce moteur s’arrête, l’API reste accessible et signale que le diagnostic est indisponible.

## 10 · 4:45 · La démonstration

Alors, faut-il renvoyer les deux SMS ? Je commencerais par vérifier le téléphone pour le premier et les règles de messagerie pour le second. Je vais vous montrer comment retrouver ces deux conseils dans l’application.

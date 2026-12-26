# twilioCopilot · Texte de soutenance

Mohamed BEN DAAMAR · BI-AI-3 · Durée visée de 10 minutes

## 01 · 0:00–0:35 · Un ticket de support

Bonjour, je suis Mohamed Ben Daamar. Imaginez que vous travaillez au support et que vous recevez ce message d’un client. « J’ai envoyé deux SMS et aucun des deux n’est arrivé. Est-ce que je dois les renvoyer ? »

Avant de lui répondre, j’aimerais connaître les codes d’erreur. C’est précisément le point de départ de twilioCopilot, l’assistant que j’ai développé pour retrouver les premières vérifications à faire dans la documentation de Twilio.

## 02 · 0:35–1:25 · Deux codes, deux décisions

Le premier envoi porte le code 30003. Au moment de la tentative, le téléphone du destinataire était indisponible sur le réseau de l’opérateur. Je commence donc par demander si le téléphone est allumé et s’il capte le réseau. Je ne peux pas affirmer qu’il était éteint. C’est une possibilité parmi d’autres.

Le deuxième envoi porte le code 30007. Le message a été filtré. Cette fois, je vérifie si l’usage respecte les règles de messagerie. Le code seul ne permet pas de savoir si Twilio ou l’opérateur a bloqué le message.

Le symptôme était identique. Le premier geste change complètement. Comment retrouver cette nuance sans relire plusieurs fiches à chaque incident ?

## 03 · 1:25–2:40 · De la question à la preuve

J’ai retenu 34 fiches publiques en anglais sur les erreurs SMS. Elles couvrent six catégories. J’ai conservé les sections et les liens, puis découpé les textes en 239 passages. Ce périmètre me permet de contrôler exactement ce que le moteur peut consulter.

Quand le technicien pose une question, le modèle multilingue E5 rapproche son sens de celui des passages. En parallèle, BM25 recherche les mots et les codes. C’est utile parce que deux messages peuvent décrire le même symptôme avec des mots différents, alors qu’un seul chiffre peut changer le sens d’un code.

Je fusionne les rangs obtenus par les deux méthodes. BGE réexamine ensuite jusqu’à vingt candidats. Par défaut, le modèle Qwen reçoit cinq extraits. Il prépare des affirmations, les associe à des citations, puis vérifie si elles sont justifiées et si la réponse couvre la question. Le moteur peut faire une seconde tentative ou s’abstenir. Les corrigés du test restent en dehors de ce parcours.

## 04 · 2:40–3:35 · Le piège du premier résultat

Comment savoir si le classement est bon ? Prenons une question qui compare deux codes. Si le premier passage répond parfaitement pour l’un des deux, mais que le second code disparaît, le technicien n’a que la moitié de sa réponse.

C’est ce que montre cette expérience sur dix questions de développement. Le MRR mesure le rang du premier résultat utile. Le rappel indique quelle part des fiches attendues figure dans les cinq premiers passages. Avec BGE, le premier résultat est toujours utile dans cet essai. Pourtant, deux comparaisons perdent une fiche.

Dans la version actuelle, le moteur répartit les places entre les sujets à comparer. Le tableau montre l’expérience qui explique ce choix. Il faudra remesurer ce classement sur des questions inédites.

## 05 · 3:35–4:35 · Ce que la relecture a changé

Pour évaluer les réponses, j’ai utilisé 27 questions en anglais. La première relecture en a accepté 23 et en a signalé quatre. Plutôt que de corriger chaque phrase à la main, j’ai cherché à quel moment le système perdait l’information.

Sur les cas 04 et 09, elle figurait déjà dans les passages sélectionnés. Le contrôle de la réponse empêchait sa publication. Sur les cas 13 et 15, certaines vérifications utiles manquaient dans le contexte transmis au modèle.

Cette distinction compte. Dans le premier cas, ajouter des documents ne résout rien. Dans le second, assouplir la validation ne fournit pas les preuves manquantes. Après la reprise, les quatre réponses contiennent les éléments attendus. Le relecteur a accepté de clore cette étape.

## 06 · 4:35–5:40 · Lire les résultats

Le moteur fournit maintenant 26 réponses techniques sur 27, contre 22 dans la première série. Pour la dernière question restante, il demande une précision avant même de consulter l’index. Pourtant, la fiche contient bien une consigne pour une ligne fixe confirmée.

J’ai aussi mesuré la fidélité avec Ragas. Le juge automatique examine si les passages fournis soutiennent les affirmations de la réponse. La moyenne atteint 0,562 sur 26 réponses, sous la cible de 0,85. Ce chiffre ne signifie pas que 56 % des réponses sont correctes.

Le nombre de réponses évaluées a changé. Si je conserve les 21 questions pour lesquelles le juge a produit une note dans les deux séries, la moyenne passe de 0,437 à 0,494. Cette comparaison donne une idée plus précise du progrès mesuré.

## 07 · 5:40–6:40 · Lire une citation

Revenons aux deux SMS. Voici une capture du navigateur pendant le test de production. La réponse contient cinq citations. Je vais en montrer deux qui changent directement la conduite à tenir.

Si j’ouvre C4, je retrouve le passage qui conseille de vérifier l’alimentation et le signal du téléphone. En ouvrant C5, je retrouve les règles de messagerie à contrôler pour le second envoi. Le technicien peut lire le passage et ouvrir la fiche officielle pour retrouver le contexte complet.

Le pourcentage affiché à côté d’un extrait exprime sa pertinence pour la question. Il ne donne pas la probabilité que le téléphone soit éteint. Cette distinction évite de présenter une hypothèse comme un diagnostic.

## 08 · 6:40–7:30 · Deux délais différents

La suite Python a réussi 334 tests, trois ont été ignorés et la couverture atteint 88,27 %. Sur GitHub, la session a dépassé le seuil de trois secondes. Après précompilation des modules, la même suite a pris 2,481 secondes, puis 3,264 secondes. Le respect du seuil reste irrégulier. Sur mon Mac, avec la préparation et le lancement, le processus complet dépasse toujours trois secondes.

Pour le technicien, le délai important est celui qui précède le premier texte. Sur le tour que vous venez de voir, il a attendu environ 57 secondes. Il voyait les étapes du traitement, mais il devait attendre la vérification avant de lire la réponse.

Deux essais avec une autre formulation ont même abouti à une abstention. Je ne peux donc pas promettre qu’une comparaison réussira à chaque fois.

## 09 · 7:30–8:45 · Une panne que les sondes ne voyaient pas

L’interface Next.js, l’API FastAPI, PostgreSQL et Qdrant tournent dans Docker. Un service ponctuel construit l’index. Le moteur de calcul reste sur le Mac pour utiliser l’accélération matérielle avec MLX.

Cette séparation a révélé un problème concret. Au démarrage, le contrôle trouvait bien les modèles. Pourtant, à la première question, après le chargement de BGE, le processus de conversation cherchait Qwen dans un autre répertoire. Le correctif transmet au processus le chemin du cache déjà vérifié. Un test a reproduit cette panne avant la correction.

J’ai ensuite redémarré les services. Le navigateur a retrouvé la conversation et ses cinq citations sans redemander une réponse au modèle. J’ai comparé les empreintes de l’historique et des contenus des 239 passages. Elles sont restées identiques. Cela vérifie la conservation des données dans cet essai.

## 10 · 8:45–10:00 · Répondre au client

Que dirais-je finalement à notre client ? Pour le premier SMS, vérifions d’abord que le téléphone peut recevoir le message. Pour le second, examinons les règles de messagerie avant d’envisager un nouvel envoi. Et pour établir la cause réelle, regardons les journaux des deux tentatives.

C’est la limite que je souhaite garder visible. L’assistant connaît une sélection de documents publics. Il n’a pas accès au compte du client. Sur un autre cas, il a présenté plusieurs motifs possibles de suspension comme des faits établis. Le juge automatique lui a pourtant donné la note maximale.

Pour poursuivre ce travail, je commencerais par de nouvelles formulations que le système n’a jamais vues. Je vérifierais si les réponses conservent les incertitudes des sources et je mesurerais le délai sur plusieurs essais.

Je vous propose maintenant de reprendre les deux codes dans l’application, d’ouvrir les passages et de vérifier ensemble ce qui reste dans l’historique.

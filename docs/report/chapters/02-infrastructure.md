# 2. Infrastructure et vérification des dépendances

## 2.1 Architecture mise en place

Le navigateur consulte une interface Next.js. À chaque chargement, le serveur web demande à FastAPI les fiches et l’état des dépendances en parallèle. Cette séparation permet au technicien de lire les quatre exemples lorsque le service vectoriel est indisponible. Le lien de chaque fiche ouvre la documentation de Twilio. Les textes en français sont des résumés éditoriaux et restent distincts des futurs extraits cités par le moteur de recherche.

Docker Compose relie quatre services sur un réseau interne. PostgreSQL 16 utilise un volume pour les données relationnelles et Qdrant 1.15.4 utilise un autre volume pour les vecteurs. L’API et l’interface s’exécutent avec l’identifiant utilisateur 10001. La configuration locale limite les ports publiés à la machine hôte. Le script d’initialisation génère un mot de passe propre à l’installation.

## 2.2 Disponibilité et persistance

Deux questions guident le diagnostic d’une panne. Le processus HTTP peut-il répondre ? Les deux bases sont-elles accessibles ? La route `/health` répond à la première question. La route `/ready` lance simultanément une requête SQL et une requête HTTP vers Qdrant. Chaque contrôle dispose d’un délai maximal de deux secondes. Si un contrôle échoue, la réponse HTTP 503 identifie la dépendance indisponible sans renvoyer les détails de connexion.

Pour distinguer la survie des données d’un simple redémarrage de processus, le test écrit un même marqueur aléatoire dans une table et dans la charge utile d’un point vectoriel. Il impose ensuite la recréation des conteneurs et compare leurs identifiants. Après le retour à l’état opérationnel, il relit les deux marqueurs et compare leurs valeurs à l’original. Chaque exécution utilise un projet isolé avec ses propres volumes.

## 2.3 Résultats et limites

Le [contrôle du stockage](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51650244216/job/159654172297) a retrouvé les deux marqueurs après le remplacement des conteneurs. Les [six tests de l’API](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51650244216/job/159654171769) ont réussi en 0,35 s sous Python 3.12. Ils vérifient les réponses HTTP en mode normal et dégradé, la temporisation, la correspondance des exemples avec le catalogue et le contrat OpenAPI.

Ces résultats concernent le stockage et les routes de contrôle. Ils ne mesurent ni la qualité d’une réponse générée ni la latence de la recherche. Le corpus complet et la comparaison des méthodes de recherche feront l’objet des chapitres suivants.

Lors de l’[essai de bout en bout](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51650509588/job/159655065930), les quatre conteneurs ont démarré sur un hôte Ubuntu isolé. La recherche « filtre » a retrouvé le libellé accentué de l’incident 30007. Le navigateur a ensuite testé une recherche sans résultat et la sélection du code 30003. Aucune des deux largeurs testées, 375 et 1 280 pixels, n’a produit de débordement horizontal.

Après l’arrêt volontaire de Qdrant, la route de disponibilité a signalé une défaillance et l’interface a continué à présenter les fiches. La relance de Qdrant a rétabli la disponibilité des deux dépendances. Ce fonctionnement dégradé s’explique par la lecture d’un échantillon local. Il ne garantit pas la disponibilité d’une future recherche vectorielle pendant la panne.

# 6. Ce que le navigateur reçoit et conserve

L’interface envoie la question à FastAPI. La requête peut préciser une session, une catégorie, un code et une limite de 1 à 20 passages. Le serveur vérifie les paramètres avant de démarrer le flux. Il refuse une question vide ou de plus de 2 000 caractères.

## Une réponse contrôlée avant affichage

| Événement SSE | Ce que le navigateur reçoit lors du diagnostic mesuré |
| --- | --- |
| status | L’état du calcul, de la préparation au contrôle du texte. |
| sources | Les passages cités par la réponse finale. |
| token | Le texte contrôlé en un seul envoi, sans brouillon public. |
| done | L’identifiant du tour, le classement et les temps du serveur après enregistrement. |

Le protocole sait aussi transmettre un brouillon si un moteur en produit un. Pour le diagnostic testé, le navigateur affiche une progression avant le premier texte. Un ancien test attendait l’apparition d’un brouillon et a expiré après 180 secondes. Le contrôle complémentaire a vérifié l’ordre réel des événements, le contenu affiché et l’historique PostgreSQL.

## Que se passe-t-il quand le technicien interrompt une demande ?

Pendant une réponse, une seconde demande et une suppression concurrente de la même conversation renvoient HTTP 409. L’essai applicatif a vérifié l’arrêt pendant le chargement puis pendant la génération. Aucun des deux essais n’a ajouté de tour incomplet. Après le second arrêt, Python a signalé le nettoyage d’un sémaphore. Cette observation seule ne démontre pas une fuite persistante.

PostgreSQL conserve les tours terminés, leurs paramètres et leurs citations. Le navigateur conserve notamment des identifiants de session et les mesures locales. La suppression confirmée d’une conversation de test a laissé l’autre intacte.

> Contrat, app/api/routes/chat.py et app/repositories/history.py. Essai applicatif isolé, docs/benchmarks/deployment-en/application.html.

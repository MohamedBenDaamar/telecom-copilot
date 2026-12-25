# Chapitre 7 · Diagnostiquer un échec de livraison dans le navigateur

## 7.1 Le parcours du technicien

L’écran d’accueil propose quatre points de départ, dont la comparaison entre 30003 et 30007. Sélectionner une suggestion remplit la zone de saisie. Le technicien peut reformuler la question et choisir le nombre de passages, la catégorie ou le code avant l’envoi. Laisser le code vide permet de confronter les deux diagnostics. Le menu conserve aussi les quatre fiches synthétiques de la première séance, accessibles même lorsque le moteur de génération est arrêté.

L’interface utilise Next.js 14, React, TypeScript et Tailwind. Sur ordinateur, la navigation bleu nuit reste à gauche de l’échange et les sources s’ouvrent à droite. Sur un écran étroit, les deux volets se superposent à la conversation à la demande. Les [captures annotées](../../../README.md) proviennent du frontend de production sous Docker, dans Chrome à 1 440 × 900 et 390 × 844 pixels.

## 7.2 De la question à la preuve

Le navigateur transmet la question par POST à FastAPI avec fetch-event-source. Le serveur limite les origines autorisées à localhost et 127.0.0.1 sur le port du frontend. Le lien direct permet de propager l’interruption de la requête sans relais supplémentaire. Cette configuration locale ne fournit pas d’authentification.

Le technicien voit la recherche, le chargement du modèle et la génération accompagnée de la vérification. Le chronomètre indique le temps écoulé. La proposition brute reste sur le serveur. Une fois la validation de M5 terminée, chaque marqueur cliquable ouvre le titre, le code, la section, le texte exact et le lien d’origine. Le navigateur affiche le score normalisé du passage et calcule la moyenne des passages cités. Une seconde utilisation de C2 dans le texte ne lui donne pas de poids supplémentaire.

Dans la [comparaison observée](../../benchmarks/m6-final/sources.png), C1 et C3 documentent la disponibilité du téléphone et la vérification du signal pour 30003. C2 et C4 concernent le filtrage et la conformité de l’usage pour 30007. La moyenne de 90,35 % décrit le classement dans la recherche hybride. Elle ne mesure ni la fidélité des affirmations ni la correction du français. Le texte affiché conserve notamment le terme « inreachable » produit par le modèle. La question météo a déclenché une abstention malgré cinq extraits retrouvés. Aucun score de citation n’est affiché dans ce cas.

## 7.3 Quel délai perçoit l’utilisateur ?

Deux exécutions ont utilisé le Mac M4 de 16 Gio, le cache disque local, Qwen3-4B quantifié sur quatre bits et les 239 passages de Qdrant. Chaque calcul démarre dans son propre processus. La question et les cinq places de recherche sont identiques dans les deux essais.

| Mesure | Premier essai | Confirmation |
|---|---:|---:|
| Premier contenu interne depuis le début de la génération | 2,937 s | 2,454 s |
| Génération complète | 18,853 s | 17,944 s |
| Contrôle des propositions | 7,767 s | 7,485 s |
| Premier fragment public reçu depuis l’envoi | 32,715 s | 31,673 s |
| Fin reçue depuis l’envoi | 32,739 s | 31,692 s |

Le premier contenu brut est inclus dans la durée de génération. Les temps du navigateur comprennent aussi la recherche, le lancement et le chargement du moteur. Ils mesurent la réception des événements, sans chronométrer le rendu physique de l’écran. Dans la confirmation, 19 ms seulement séparent le premier fragment public de la fin. Le technicien attend donc l’essentiel du temps avant de pouvoir lire la réponse. Cette attente dépasse largement le repère de 800 ms. Deux répétitions ne permettent pas de conclure sur la latence habituelle. [Premier reçu](../../benchmarks/m6/receipt.json) · [Confirmation](../../benchmarks/m6-final/receipt.json)

## 7.4 Arrêt et reprise

Lors de la confirmation mobile, le technicien a demandé quatre passages de la catégorie Destination pour 30003. Pendant la génération, le clic sur **Arrêter** a déclenché AbortController. Le journal associe la même requête à la déconnexion et à la sortie par signal 9 du processus 52753. Le test a constaté cette sortie 170 ms après le début du clic, sondage compris. L’historique relu en base ne contenait que la comparaison précédente.

PostgreSQL conserve les tours terminés. Le navigateur enregistre les identifiants des conversations de ce profil, les premières lignes de titre et les mesures de réception. Après actualisation, il relit la réponse et les passages par UUID. La comparaison et ses quatre citations ont été rétablies à l’identique. Un autre navigateur ne dispose pas automatiquement de ces identifiants.

Le client désactive les reconnexions automatiques afin d’éviter un second calcul ou une seconde écriture. Le [contrôle des pannes](../../benchmarks/m6/errors.json) couvre un paramètre refusé, le moteur arrêté et trois perturbations de transport injectées. Pour chaque erreur, le navigateur a signalé le problème en français et envoyé une seule requête. Le [protocole de recette](../../testing/M6.md) distingue les essais réels des incidents injectés.

## 7.5 Contrôle des quatre suggestions

Une demande sur le filtrage 30007 a produit une abstention après 15,90 s côté navigateur. La trace affichée ne donne pas le motif interne de ce refus. Le premier essai navigateur avait validé une réponse complète pour la comparaison 30003 et 30007. Il restait à vérifier les trois autres suggestions jusqu’à la réception d’une réponse citée.

Le [rejeu local](../../benchmarks/m6-starters-retrieval.json) utilise les 239 passages de l’instantané, les vecteurs E5 normalisés, le calcul direct des similarités cosinus, BM25 et RRF, avec cinq passages sans filtre. Dans le classement initial, la définition de 30007 et le contrôle de conformité sont absents des cinq premiers passages. La recherche par code privilégie désormais les débuts des sections demandées pour un incident isolé comme pour une comparaison. Pour 30007, la définition arrive au premier rang et la vérification des politiques au deuxième. Pour 30003, le premier passage contient le contrôle de l’alimentation du téléphone et du signal. La dernière suggestion nomme maintenant les codes 30005 et 30006 car la formulation initiale échouait au contrôle de pertinence.

Les quatre propositions passent le contrôle de pertinence hors ligne. Le [test des quatre boutons](../../../tests/browser_starters.cjs) exige une réponse par suggestion, avec les codes cités et une seule requête par clic sur Envoyer. La vérification des quatre réponses avec Qdrant et le moteur natif reste à effectuer. Le contrôle hors ligne porte uniquement sur les passages transmis au modèle.

# Chapitre 7 · Diagnostiquer un échec de livraison dans le navigateur

Une question hors périmètre peut déclencher une recherche Web après accord de l’utilisateur. Le modèle local synthétise les extraits et l’interface sépare ces liens des fiches Twilio. Les essais ont simulé le réseau et le modèle. [Protocole](../../testing/Web.md)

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

Les quatre propositions passent le contrôle de pertinence hors ligne. Le [test des quatre boutons](../../../tests/browser_starters.cjs) exige une réponse par suggestion, avec les codes cités et une seule requête par clic sur Envoyer. Ce contrôle initial portait uniquement sur les passages transmis au modèle.

### 7.5.1 Pourquoi 30007 a été refusé

Trois tours antérieurs conservés dans PostgreSQL pour cette question portent le motif `unsupported_claim`. Un essai utilisait cinq passages et deux en utilisaient douze. Les propositions brutes historiques n’étaient pas enregistrées. Le rejeu du récupérateur de `1fbee62` avec le même modèle et le même index a reproduit le motif aux deux profondeurs. Il ne permet pas d’attribuer une formulation exacte au tour signalé.

Avec [cinq passages](../../benchmarks/m6-starters/pre-fix-30007-5.json), Qwen attribue le blocage à un classement comme spam ou à un contenu jugé contestable. Le passage C1, à la position 676 dans la description, renvoie à des articles complémentaires. Il ne soutient pas ces affirmations. Avec [douze passages](../../benchmarks/m6-starters/pre-fix-30007-12.json), le modèle présente comme constatée une cause seulement possible en C4. Augmenter la profondeur ne suffisait donc pas.

### 7.5.2 Ce que mesurent les essais des boutons

Le [premier passage navigateur](../../benchmarks/m6-starters/starter-live.json) après reprise de `fdcd03f` a donné trois réponses et une abstention. L’inspection des [propositions et des passages](../../benchmarks/m6-starters/initial-diagnostics.json) a montré pourquoi la présence des bons codes ne suffit pas.

- La comparaison 30003 et 30007 a pris 33,36 s et contenait un terme anglais mal formé.
- La question sur le téléphone a pris 17,25 s. La première vérification était justifiée. Le modèle ajoutait que le numéro ne pouvait pas recevoir de SMS, en citant une hypothèse.
- La question 30007 a pris 18,31 s. Le diagnostic était cité, mais le conseil de contacter le support omettait la condition de conformité préalable des messages.
- La comparaison 30005 et 30006 a pris 44,67 s et a été refusée pour `incomplete_comparison`. La proposition réduisait la seconde situation à un opérateur inaccessible et perdait la condition liée au numéro court. Un rejeu de diagnostic de 30007 était simultané pendant une partie de cet essai.

La génération utilise désormais les débuts des sections pertinentes pour les demandes générales portant sur des codes explicites. Une définition et une première vérification ont des fonctions différentes. Le modèle reçoit des phrases extraites des passages, avec les identifiants initiaux. Les conditions explicites sont conservées. Pour distinguer deux situations, une même proposition structurée peut réunir les deux diagnostics et leurs contrôles. Chaque affirmation reste liée à un seul passage. Le texte français corrigé est soumis aux contrôles habituels sur les passages complets avant diffusion. Les réponses proposées pour la relecture humaine ne sont pas utilisées.

### 7.5.3 Confirmation sur douze demandes

Les quatre boutons ont été testés chacun trois fois dans Chrome avec un nouvel UUID par demande, cinq passages sans filtre et Qwen3-4B sur le Mac. Les [douze mesures par question](../../testing/M6-starters.md) distinguent le premier contenu interne, le premier fragment validé et la fin de réponse dans le navigateur. Chaque cellule du tableau indique la durée complète en secondes.

| Suggestion | Série 1 | Série 2 | Série 3 | Passages cités par réponse |
|---|---:|---:|---:|---:|
| Comparer 30003 et 30007 | 21,936 | 21,426 | 22,640 | 4 |
| Téléphone injoignable | 11,581 | 12,388 | 11,689 | 1 |
| Filtrage 30007 | 11,538 | 11,613 | 12,082 | 2 |
| Destination 30005 et 30006 | 25,242 | 26,666 | 26,948 | 4 |

Les douze demandes ont produit douze réponses, sans abstention ni second envoi. Les réponses et leurs citations sont identiques d’une série à l’autre pour chaque suggestion. Les 33 occurrences de passages cités ont été rapprochées de l’instantané Twilio par identifiant et texte exact. Dans la question sur le téléphone, trois passages non cités changent d’ordre entre la recherche hors ligne et Qdrant. Le passage utilisé pour vérifier l’alimentation et le signal reste premier. [Rangs observés](../../benchmarks/m6-starters/ranks.json)

Pour 30007, le message a été filtré par Twilio ou par l’opérateur. Le modèle conserve cette incertitude et recommande de vérifier la conformité de l’usage. Pour 30005, il indique que le numéro est inconnu et peut ne plus exister. Pour 30006, il distingue la ligne fixe du cas où le numéro court ne peut pas atteindre l’opérateur de destination. Les contrôles portent respectivement sur le format E.164 et le type de ligne.

Les délais restent supérieurs au repère de 800 ms. Le français conserve des lourdeurs et une alternance de registre. Les trois répétitions de quatre questions ciblées mesurent la stabilité de ce parcours. Elles ne permettent pas d’estimer la qualité générale et ne remplacent ni les décisions humaines ni les mesures Ragas du chapitre 5.

### Évolution de l’interface après M9

La nouvelle page place la saisie avant les quatre suggestions. Le champ de recherche restreint la liste des conversations aux titres enregistrés dans ce navigateur. Il n’envoie pas la requête de recherche à PostgreSQL. Les citations, le flux et les paramètres conservent le contrat de M5. L’[aperçu local](../../../output/preview/TelecomCopilot.html) propose trois vues statiques issues des composants React, avec la réponse et les temps archivés de M6. Le bouton Mobile réduit la largeur à 390 pixels.

La compilation Next.js et le contrôle TypeScript ont réussi. Le [test du composant](../../../tests/workspace_dom.cjs) a vérifié la recherche dans les titres, les quatre suggestions, le rejet d’un filtre invalide, l’ouverture des citations, le passage à une abstention et l’arrêt d’une requête simulée. Le test ne mesure ni le rendu physique ni l’arrêt du processus MLX. Les captures de M6 et M8 restent les témoins des versions testées à ces étapes. Une nouvelle vérification visuelle en navigateur reste à faire.

### Essai local du catalogue complet et des relances

Les quatre suggestions demeurent des points de départ. Le panneau Fiches Twilio expose désormais les 34 fiches réparties en six catégories, avec résumé français, extrait anglais et lien d’origine. Une consultation directe n’affiche pas de pourcentage. Le score de recherche reste visible pour les diagnostics classés. Les messages distinguent les codes absents, les conflits de filtres, les comparaisons partielles et les refus de justification. Une sélection paginée permet de poursuivre la consultation.

Le test React a vérifié la recherche sans accent, la pagination, la restauration des filtres et la suppression après confirmation sur un transport simulé. Les contrôles des services distinguent la présence du moteur, de la base et de l’index. La [recette de cette révision](../../testing/Dialogue-contextuel.md) sépare ces contrôles des essais antérieurs dans Chrome. Le rendu et l’annulation effective sur le Mac restent à confirmer pour cette version.

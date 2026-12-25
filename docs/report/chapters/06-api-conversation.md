# Chapitre 6 · Diffuser une réponse vérifiée et conserver ses sources

## 6.1 Du diagnostic à la réponse

Le technicien demande la différence entre les erreurs 30003 et 30007 et les contrôles à effectuer. Les deux premiers essais ont conduit à une abstention. La fusion des vingt premiers résultats, puis la sélection de cinq extraits en privilégiant les sections demandées, ont chacune laissé passer une proposition que le contrôle de support a rejetée. L’inspection du classement a montré que les instructions d’escalade arrivaient avant les premières vérifications. [Essais refusés](../../benchmarks/m5_comparison_trials.json)

Pour une comparaison explicite, lorsque le nombre de places le permet et qu’aucun filtre ne fixe un code unique, le service lance la recherche hybride pour chaque code. Il alterne les résultats et donne la priorité au premier extrait disponible des sections pertinentes. Pour les autres requêtes, il conserve l’ordre de fusion RRF. Dans les deux parcours, la catégorie et le code éventuels s’appliquent aux recherches lexicale et vectorielle. Le score de fusion est divisé par son maximum théorique de 2/61. Ce score renseigne sur le classement du passage, sans estimer la probabilité de vérité de la réponse.

Dans l’essai concurrent, quatre passages ont étayé la comparaison. Pour 30003, le modèle évoque un téléphone indisponible sur le réseau et propose de vérifier son alimentation et le signal. Pour 30007, il indique un filtrage possible par Twilio ou l’opérateur et recommande de contrôler la conformité de l’usage aux politiques de messagerie. Chaque code est associé à une description et à une solution. La formulation conserve des défauts, dont « inreachable » et l’alternance entre tutoiement et vouvoiement. Cet essai unique ne démontre pas une amélioration générale. Les trois critères de M4 restent ouverts.

## 6.2 Ce que le technicien reçoit

FastAPI accepte la question par POST sur `/api/v1/chat/stream`. Pydantic v2 valide le corps avant la recherche. Le serveur assigne un UUID de session si nécessaire et un UUID de requête à chaque tour. Un corps invalide produit HTTP 422. Si le moteur local est inaccessible à l’ouverture, l’API renvoie HTTP 500 avec un message générique. Une fois les en-têtes envoyés, une panne donne un événement terminal `error`.

La bibliothèque sse-starlette transmet les événements `status` pendant le travail. Qwen3-4B produit sa proposition dans un processus natif. Le moteur conserve le texte brut jusqu’au contrôle de la pertinence, des assertions, des codes, des citations et de la complétude. Le backend vérifie encore les liens entre les marqueurs, les codes et les URL. Il envoie alors `sources`, puis le texte validé par fragments `token`. Une réponse refusée utilise une liste vide et une phrase d’abstention fixe. La question sur la météo a déclenché ce parcours malgré cinq passages retrouvés, avant tout appel au modèle.

Cette mise en mémoire tampon retarde le premier mot visible. Pour la comparaison, le premier statut a été reçu en 62 ms. Le premier contenu brut a pris 3,573 s à partir du début de la génération. Le premier fragment visible est arrivé après 42,302 s et la fin du flux après 42,312 s depuis le lancement côté client. L’écart entre les deux derniers instants montre que la diffusion du texte validé est très brève. La majeure partie de l’attente précède l’affichage. Les durées incluent ici le démarrage des processus, le chargement des poids locaux et la concurrence, contrairement aux mesures à chaud du chapitre 5. [Chronométrage détaillé](../../testing/M5.md)

## 6.3 Concurrence et interruption

Le backend Docker communique par une connexion dédiée avec le moteur MLX sur le Mac. Deux processus de calcul au maximum s’exécutent simultanément sur les 16 Gio de mémoire unifiée. Le reste attend une place. Pendant les deux générations, la sonde de vie a répondu en 12,276 ms. Le premier diagnostic a fini en 31,238 s et la comparaison en 42,312 s. Ces mesures portent sur une paire de requêtes. Elles ne caractérisent pas le débit en forte charge.

Une interruption du flux ferme la connexion avec le moteur. Le superviseur retire la tâche en attente ou tue le processus actif, attend sa terminaison puis libère la place. Pour l’essai d’annulation, le journal relie la déconnexion au processus 48145 en génération puis à sa sortie par signal 9. L’arrêt du calcul est ainsi observable indépendamment de l’arrêt de l’affichage. [Trace des événements et du processus](../../benchmarks/m5_local.json)

## 6.4 Historique et limites

Après émission du texte, une transaction asynchrone SQLAlchemy et asyncpg conserve la question, les paramètres, la réponse ou l’abstention, ainsi que les passages cités. L’événement `done` suit la validation de la transaction. Si la connexion se coupe après la validation en base, le tour peut exister même si le client n’a pas reçu cet événement. Le client peut le retrouver par son UUID dans `GET /api/v1/sessions/{session_id}/history`. Les tours suivent l’ordre d’insertion, qui peut différer de l’ordre de lancement.

Après redémarrage de PostgreSQL et du backend, les trois tours et leurs six citations sont restés identiques. La session interrompue pendant le calcul est restée vide. [Contrôle de persistance](../../benchmarks/m5_restart.json)

La session sert au regroupement des échanges. Le modèle reçoit seulement la question courante et ses preuves. La configuration locale exige encore le moteur natif sur le Mac. Le déploiement autonome et le bouton d’arrêt dans le navigateur devront être vérifiés aux jalons correspondants.

## Audit de la formulation des questions

Sur la révision publiée le 25 décembre, une description correcte a été fournie directement au filtre de pertinence pour chacun des 34 codes. « Que signifie le code … ? » autorise la génération 34 fois. « C’est quoi … ? » et « Explique … » ne l’autorisent jamais. Dans ces deux cas, le refus précède le chargement de Qwen. L’[audit du dialogue](../../testing/Audit-dialogue.md) détaille les sept formulations, les codes absents et la distinction entre quatre exemples visibles et 34 fiches disponibles. Ce contrôle isolé ne mesure pas l’exactitude des réponses du modèle.

Pour chacune des 561 paires de codes, les deux descriptions ont ensuite été présentées au filtre. « Quelle différence entre … et … ? » n’a déclenché aucune autorisation de génération. En ajoutant « et que dois-je vérifier dans chaque cas ? », les 561 demandes passent. Le [rejeu complémentaire](../../benchmarks/audit-dialogue-replay.json) reproduit aussi la sélection sur les 30 questions candidates et examine 46 formulations libres. Le classement emploie E5, BM25 et une recherche cosinus exacte sur les 239 passages, sans génération nouvelle. Le résultat met en évidence la sensibilité à la formulation que les répétitions des quatre suggestions ne mesurent pas.

## 6.5 Expérience de dialogue contextuel après l’audit

J’ai séparé la consultation exacte du diagnostic. Pour deux codes donnés seuls, le serveur présente les définitions issues du catalogue et relie chacune à sa description originale. Un code absent déclenche une indication de couverture. Lorsque seule une définition est disponible, la comparaison est marquée partielle. Sur les 561 paires possibles sous la forme « code vs code », les deux références attendues ont été restituées dans l’ordre. Les 34 codes seuls, trois codes absents et 34 comparaisons mixtes portent le total à [632 contrôles structurels](../../benchmarks/dialogue-lookup.json).

Pour une formulation libre, le modèle local doit sélectionner une opération documentaire. Le serveur vérifie les paramètres, limite la mémoire aux trois derniers tours de la session et recherche de nouvelles preuves. Une demande simultanée sur la même session reçoit le statut 409. La reformulation aide à classer les passages sans servir de preuve. Les tests isolés contrôlent la résolution des références et le rejet des citations altérées. L’[essai avec Qwen sur les conversations réservées](../../testing/Dialogue-contextuel.md) reste nécessaire pour mesurer la compréhension et le délai réel.

### 6.6 Vérification sur des formulations libres

Au premier essai du dialogue contextuel, trois demandes de liste suscitaient la même question de clarification. Une comparaison entre deux codes était interprétée comme une quantité. J’ai confié au serveur la distinction entre un volume et un code, puis utilisé E5 pour rapprocher les demandes de navigation des descriptions des fonctions. Une demande incertaine reste soumise au planificateur.

Lors du [nouvel essai dans le navigateur](../../testing/Dialogue-contextuel.md), les trois demandes ont chacune donné cinq définitions sourcées en 1,53 à 1,97 s. La page suivante a fourni cinq autres fiches. La comparaison a retrouvé le téléphone injoignable pour 30003 et le filtrage pour 30007 avec un contrôle pour chaque code et quatre citations. Elle a pris 31,61 s et conserve une alternance de registre en français. Ce résultat concerne ces demandes précises. Il ne permet ni d’estimer la qualité générale ni de valider les objectifs de M4.

## Évolution du protocole en V2

Les temps ci-dessus décrivent M5. Le protocole V2 transmet désormais les fragments provisoires du modèle. Le navigateur les identifie comme brouillon et les retire si le flux échoue. L’événement de correction remplace le brouillon lorsque le texte validé diffère. Le test asynchrone interrompt la lecture entre deux fragments puis vérifie le remplacement et la persistance du résultat final. La [recette](../../testing/V2.md) distingue cette vérification logicielle de la démonstration native encore nécessaire.

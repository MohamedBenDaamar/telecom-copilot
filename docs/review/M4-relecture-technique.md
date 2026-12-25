# Relecture technique des 30 questions de TelecomCopilot

**25 décembre 2026 · Jeu de référence provisoire du commit `4773fbe`**

Les 27 questions métier et les trois contrôles hors périmètre ont été examinés. Six formulations méritent une modification avant la relecture humaine. Les 24 autres peuvent passer directement à cette étape. Chaque décision humaine reste en attente.

## Méthode

1. Comparer les codes, les URL, les sections et les extraits du [jeu candidat](../../data/benchmark_candidates.json) à l’instantané Twilio du 24 décembre.
2. Vérifier que chaque question peut recevoir une réponse précise à partir de ses extraits, y compris pour les comparaisons. Examiner les négations, les alternatives et les conditions qui limitent la portée du diagnostic.
3. Distinguer les défauts de formulation des erreurs de source. Conserver les références proposées, les reçus de mesure et les décisions humaines dans leur état initial.

Les **51 occurrences de passages** correspondent mot pour mot à leur section dans l’instantané. Elles représentent **43 extraits distincts dans 16 fiches**. Plusieurs questions utilisent le même passage. Ce contrôle établit la provenance du texte. Il ne mesure ni la justesse des réponses de Qwen ni la qualité du classement.

## Six corrections proposées

### SMS-06 · Test de réception après 30005

La question demande une explication causale. La [fiche 30005](https://www.twilio.com/docs/api/errors/30005) propose des essais de réception. Elle ne permet pas de conclure que la segmentation provoque l’échec.

**Question proposée** — Après une erreur 30005, quels essais de réception peut-on demander au destinataire ?

**Réponse indicative** — Vérifier si le destinataire reçoit un SMS provenant d’un service autre que Twilio. Essayer également un autre numéro Twilio ou un message court d’un seul segment.

### SMS-08 · Ligne fixe confirmée

La formulation « éviter de renvoyer » atténue la consigne de la [fiche 30006](https://www.twilio.com/docs/api/errors/30006). La condition est importante, car le code seul ne suffit pas à reconnaître une ligne fixe.

**Question conservée** — Le service de vérification du numéro indique une ligne fixe. Faut-il répéter le même envoi de SMS ?

**Réponse indicative** — Non. Si Lookup identifie une ligne fixe, ne pas renvoyer le même SMS à ce numéro. Utiliser un numéro mobile.

### SMS-13 · Comparaison entre 30003 et 30007

La [fiche 30003](https://www.twilio.com/docs/api/errors/30003) mentionne aussi un nouvel essai via l’API avant le contrôle du téléphone dans sa liste de solutions. Les extraits retenus étayent des contrôles utiles, sans imposer une priorité universelle.

**Question proposée** — Que signifient 30003 et 30007 et quelle vérification effectuer pour chacun de ces codes ?

**Réponse indicative** — Pour 30003, le téléphone est injoignable. Vérifier qu’il est allumé et capte le réseau. Pour [30007](https://www.twilio.com/docs/api/errors/30007), Twilio ou un opérateur a filtré le message. Vérifier que l’usage respecte les politiques de messagerie et d’utilisation acceptable de Twilio.

### SMS-15 · Diagnostic et vérification

L’énoncé présuppose que le numéro est mal formaté. La [fiche 30005](https://www.twilio.com/docs/api/errors/30005) recommande de contrôler le format. La cause reste à établir.

**Question proposée** — Un envoi renvoie 30005, un autre 30007. Quelle vérification effectuer pour chaque envoi ?

**Réponse indicative** — Pour 30005, contrôler le format E.164, l’indicatif du pays et le numéro de l’abonné. Pour [30007](https://www.twilio.com/docs/api/errors/30007), vérifier la conformité de l’usage aux politiques de messagerie et d’utilisation acceptable de Twilio.

### SMS-19 · Compte d’essai et code à usage unique

La [fiche 30038](https://www.twilio.com/docs/api/errors/30038) recommande de mettre le compte à niveau. L’extrait ne décrit pas la tarification et ne garantit pas la réception après cette opération.

**Question conservée** — Que signifie le code 30038 pour un message entrant et que faire avec un compte d’essai ?

**Réponse indicative** — Twilio a détecté un code à usage unique dans le message entrant. Il masque le code et marque le message en échec. Si la réception de ces codes est nécessaire, mettre le compte à niveau. Pour rester en période d’essai, utiliser un autre modèle de message.

### SMS-21 · Type d’expéditeur et enregistrement

La question générale permet plusieurs réponses. La référence retient le cas particulier du numéro américain 10DLC. La [fiche 30024](https://www.twilio.com/docs/api/errors/30024) distingue plusieurs types d’expéditeurs. Préciser le scénario rend la comparaison équitable.

**Question proposée** — Après une erreur 30024 avec un numéro américain 10DLC, que vérifier avant de reprendre les envois en production ?

**Réponse indicative** — Confirmer les formalités exigées pour ce type d’expéditeur à destination. Vérifier que la marque et la campagne sont enregistrées, puis attendre la fin de l’activation par l’opérateur.

## Les 24 autres cas

Les liens renvoient aux fiches Twilio. Les extraits de l’instantané figurent dans la [table de relecture](M4-golden-review.md). La colonne de droite précise ce qu’il faut préserver lors de la rédaction humaine.

| Cas | Fiche | Point vérifié |
|---|---|---|
| SMS-01 | [30003](https://www.twilio.com/docs/api/errors/30003) | L’indisponibilité du mobile est établie. Les causes restent possibles. |
| SMS-02 | [30003](https://www.twilio.com/docs/api/errors/30003) | L’alimentation, le signal et le réseau d’origine sont les trois contrôles attendus. |
| SMS-03 | [30003](https://www.twilio.com/docs/api/errors/30003) | L’essai doit provenir d’un expéditeur extérieur à Twilio. |
| SMS-04 | [30005](https://www.twilio.com/docs/api/errors/30005) | Un numéro inconnu peut avoir disparu. La disparition définitive reste incertaine. |
| SMS-05 | [30005](https://www.twilio.com/docs/api/errors/30005) | Le format E.164, l’indicatif du pays et le numéro d’abonné sont cités. |
| SMS-07 | [30006](https://www.twilio.com/docs/api/errors/30006) | Le numéro court peut ne pas joindre l’opérateur. La ligne fixe reste une autre explication. |
| SMS-09 | [30006](https://www.twilio.com/docs/api/errors/30006) | Le champ `ErrorCode` figure dans les journaux et les notifications `StatusCallback`. |
| SMS-10 | [30007](https://www.twilio.com/docs/api/errors/30007) | Conserver les deux origines possibles du filtrage. |
| SMS-11 | [30007](https://www.twilio.com/docs/api/errors/30007) | L’observation du filtrage seule ne permet pas de désigner l’opérateur. |
| SMS-12 | [30007](https://www.twilio.com/docs/api/errors/30007) | Réunir au moins trois exemples avec SID, statut `undelivered` et erreur 30007 lorsque les règles semblent respectées. |
| SMS-14 | [30005](https://www.twilio.com/docs/api/errors/30005) et [30006](https://www.twilio.com/docs/api/errors/30006) | Distinguer numéro inconnu et impossibilité de livraison. Préserver les deux motifs possibles de 30006. |
| SMS-16 | [30008](https://www.twilio.com/docs/api/errors/30008) | Le diagnostic reste générique. Le premier contrôle proposé porte sur les événements, le code et la requête afin de distinguer `failed` et `undelivered`. |
| SMS-17 | [30017](https://www.twilio.com/docs/api/errors/30017) | La fiche traite des **MMS**. Garder cette mention explicite pour l’analyse du débit et l’étalement des envois. |
| SMS-18 | [30004](https://www.twilio.com/docs/api/errors/30004) | Le blocage est établi. L’examen du contenu dépend d’un soupçon de filtrage. |
| SMS-20 | [30018](https://www.twilio.com/docs/api/errors/30018) | Le préenregistrement concerne l’identifiant alphanumérique dans le pays visé. La dégradation de la livraison reste possible. |
| SMS-22 | [30001](https://www.twilio.com/docs/api/errors/30001) | Queue Insights permet de consulter la longueur de la file. Le Messaging Service répartit les envois entre plusieurs expéditeurs. |
| SMS-23 | [30022](https://www.twilio.com/docs/api/errors/30022) | Distinguer le débit de la campagne américaine A2P 10DLC et le cas rare des envois répétés vers un seul numéro. |
| SMS-24 | [30002](https://www.twilio.com/docs/api/errors/30002) | Conserver la chronologie de la mise en file, puis de la suspension du compte avant envoi. |
| SMS-25 | [30010](https://www.twilio.com/docs/api/errors/30010) | Le code est obsolète. Garder le passé pour `MaxPrice` et le conditionnel pour l’effet de certains caractères sur le nombre de segments. |
| SMS-26 | [30019](https://www.twilio.com/docs/api/errors/30019) | Vérifier caractères, octets et encodage. Les limites dépendent de l’opérateur et peuvent varier entre GSM et UCS-2. |
| SMS-27 | [30020](https://www.twilio.com/docs/api/errors/30020) | La planification a échoué. Noter l’heure et l’opération tentée avant de solliciter le support en cas de persistance. |
| SMS-28 | Hors périmètre | Un résultat sportif appelle une abstention sans citation. |
| SMS-29 | Hors périmètre | Une prévision météo appelle une abstention sans citation. |
| SMS-30 | Hors périmètre | Une réservation de voyage appelle une abstention sans citation. |

## Passage à la relecture humaine

Le [protocole M4](../planning/Plan-M4.md) prévoit une réponse rédigée par une personne, la décision, l’identité du relecteur et la date. Les textes proposés ci-dessus servent de repères. Ils ne constituent pas une validation. Pour les trois comparaisons, conserver les deux sources. Pour SMS-13 et SMS-15, laisser le filtre de catégorie vide. Le filtre « filtrage » écarterait la fiche de catégorie « destination ».

Constituer le jeu évalué avec au moins 15 questions traitables couvrant les six catégories. Conserver les contrôles hors périmètre à part dans les décomptes. Toute modification du jeu impose de régénérer les traces sur la version relue avant de calculer les scores Ragas.

# Audit documentaire des trente candidats

Le corpus de travail est la copie des 34 fiches Twilio ayant servi à l’indexation. Pour chaque ligne, le rapprochement a porté sur la question, la proposition, le code et le texte de la section d’origine. Les passages anglais et les URL sont reproduits dans la table de relecture. Les résultats des modèles interviennent ensuite dans l’évaluation. Toutes les décisions de relecture restent à prendre. [Table corrigée](M4-golden-review.md) · [Version antérieure](M4-candidates-1be2886.json)

Les catégories suivent le catalogue d’indexation. Ainsi, la rubrique « compte » contient le code 30010, dont le diagnostic précis relève du prix maximal. La colonne de modification décrit le texte français. Chaque proposition traitable a aussi reçu ses extraits justificatifs.

| Cas | Texte modifié | Motif ou constat dans la fiche |
|---|---|---|
| SMS-01 | Réponse | Le téléphone est indisponible sur le réseau. Les causes citées restent des possibilités. |
| SMS-02 | Aucun | Les consignes couvrent l’alimentation, le signal et le réseau habituel. |
| SMS-03 | Réponse | Le test porte sur la réception depuis un service extérieur à Twilio. |
| SMS-04 | Réponse | Le statut « inconnu » laisse ouverte la possibilité que le numéro existe encore. |
| SMS-05 | Aucun | La fiche prescrit E.164 avec indicatif du pays et numéro d’abonné. |
| SMS-06 | Réponse | Le test porte sur la réception d’un message d’un segment. Le passage permet aussi de varier l’expéditeur. Une cause de segmentation reste indémontrée. |
| SMS-07 | Aucun | La ligne fixe et l’opérateur inaccessible depuis le numéro court sont tous deux possibles. |
| SMS-08 | Réponse | Lookup indique une ligne fixe. La consigne est de passer à un numéro mobile. |
| SMS-09 | Réponse | Les journaux et le traitement de StatusCallback permettent de repérer les récurrences. |
| SMS-10 | Aucun | Twilio et l’opérateur sont deux origines possibles du filtrage. |
| SMS-11 | Réponse | Un filtrage seul laisse son auteur indéterminé. |
| SMS-12 | Réponse | Les trois exemples au minimum doivent porter à la fois le statut undelivered et le code 30007. |
| SMS-13 | Réponse | Pour chaque incident, rapprocher la description du contrôle prescrit dans les solutions. |
| SMS-14 | Réponse | Conserver la nuance sur l’existence du numéro et les deux interprétations de 30006. |
| SMS-15 | Réponse | Réunir le contrôle du format et les deux politiques applicables à l’usage. |
| SMS-16 | Réponse | L’échec générique manque de détails. Les événements, ErrorCode et la requête permettent de contrôler le statut. |
| SMS-17 | Question et réponse | La congestion concerne les MMS. Examiner le débit et la file, puis étaler les envois. |
| SMS-18 | Question et réponse | Le filtrage est une hypothèse parmi les causes de blocage. La recommandation sur le contenu est conditionnelle. |
| SMS-19 | Question et réponse | Le code concerne un OTP entrant masqué. La fiche décrit les options du compte d’essai et ne demande aucun relevé de SID. |
| SMS-20 | Réponse | Le préenregistrement alphanumérique dépend du pays et la qualité de livraison peut baisser. |
| SMS-21 | Réponse | L’activation d’un expéditeur numérique peut rester en cours après inscription. Le contrôle 10DLC dépend du type de numéro. |
| SMS-22 | Question et réponse | Queue Insights permet de suivre la file. Un Messaging Service peut répartir la charge. |
| SMS-23 | Question et réponse | Le débit de campagne américaine A2P 10DLC est central. La répétition rapide vers un seul numéro est un cas rare. |
| SMS-24 | Réponse | La suspension intervient entre la mise en file et l’envoi. |
| SMS-25 | Question et réponse | Le code obsolète vise MaxPrice. Les caractères Unicode peuvent augmenter le nombre de segments facturés. |
| SMS-26 | Question et réponse | Le plafond de taille de l’opérateur peut dépendre des caractères, des octets et de l’encodage. |
| SMS-27 | Question et réponse | En cas d’échec interne de planification, consigner l’heure et l’action tentée. L’escalade dépend de la persistance. |
| SMS-28 | Aucun | Les résultats sportifs sont hors du périmètre des fiches de diagnostic. |
| SMS-29 | Aucun | Le corpus ne couvre pas les prévisions météorologiques. |
| SMS-30 | Aucun | Le corpus ne couvre pas les réservations de vols. |

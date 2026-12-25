# Relecture humaine M4 — questions candidates

Décision attendue pour chaque ligne : `ACCEPTED`, `REJECTED` ou `REVISE`. Aucune ligne n’est validée dans ce fichier généré.

| ID | Question | Réponse proposée | Passage exact fourni | URL Twilio | Décision |
| --- | --- | --- | --- | --- | --- |
| SMS-01 | Que signale le code 30003 ? | Le téléphone destinataire est indisponible sur le réseau de l’opérateur. Il peut être éteint, hors couverture ou incapable de recevoir des SMS. | [30003 · Description](#annexe-30003) — This error means the destination handset is unavailable on the carrier network. This usually happens when the device is powered off, has no service, cannot receive SMS, or is otherwise temporarily unreachable. | https://www.twilio.com/docs/api/errors/30003 | PENDING_HUMAN_REVIEW |
| SMS-02 | Le téléphone du destinataire semble hors réseau. Quelles vérifications lui demander ? | Vérifier que le téléphone est allumé, capte le réseau et se trouve sur le réseau de son opérateur habituel. | [30003 · Possible solutions](#annexe-30003) — Confirm that the destination device is powered on and has usable signal. If signal is weak, have the recipient reconnect to the network and try again.<br>[30003 · Possible solutions](#annexe-30003) — Confirm that the device is connected to its home carrier network. Twilio cannot guarantee delivery to devices roaming off-network or internationally. | https://www.twilio.com/docs/api/errors/30003 | PENDING_HUMAN_REVIEW |
| SMS-03 | Après une erreur 30003, comment vérifier si le mobile reçoit d’autres SMS ? | Demander au destinataire de tester la réception d’un SMS envoyé par un service autre que Twilio. | [30003 · Possible solutions](#annexe-30003) — Ask the recipient to test whether the device can receive non-Twilio SMS. This helps confirm whether the handset can receive messages from other senders. | https://www.twilio.com/docs/api/errors/30003 | PENDING_HUMAN_REVIEW |
| SMS-04 | Un 30005 signifie-t-il que le numéro a définitivement disparu ? | Non. L’opérateur signale un numéro inconnu qui peut ne plus exister. | [30005 · Description](#annexe-30005) — This delivery error indicates that the destination number is unknown and may no longer exist. Twilio receives this status from carrier partners and returns it to you. | https://www.twilio.com/docs/api/errors/30005 | PENDING_HUMAN_REVIEW |
| SMS-05 | Quel format de numéro vérifier après un échec 30005 ? | Contrôler le format E.164, notamment l’indicatif du pays et le numéro de l’abonné. | [30005 · Possible solutions](#annexe-30005) — Verify the destination number is in proper E.164 format with the correct country code and subscriber number. | https://www.twilio.com/docs/api/errors/30005 | PENDING_HUMAN_REVIEW |
| SMS-06 | Pourquoi tester un SMS court après un 30005 ? | Vérifier si le destinataire reçoit un message plus court limité à un segment. Essayer aussi depuis un autre numéro Twilio et tester la réception de SMS provenant d’un autre service. | [30005 · Possible solutions](#annexe-30005) — Test whether the recipient can receive non‑Twilio SMS and whether another Twilio number or a shorter one‑segment message is received. | https://www.twilio.com/docs/api/errors/30005 | PENDING_HUMAN_REVIEW |
| SMS-07 | Le code 30006 prouve-t-il que le destinataire a une ligne fixe ? | Non. Il peut aussi signaler que le numéro court utilisé ne permet pas de joindre l’opérateur destinataire. | [30006 · Description](#annexe-30006) — This delivery error means the destination number cannot receive your message. Twilio returns 30006 when the destination is a landline or when a short code cannot reach the destination carrier. You can see this error in Messaging logs, in the Message resource ErrorCode, and in StatusCallback requests. | https://www.twilio.com/docs/api/errors/30006 | PENDING_HUMAN_REVIEW |
| SMS-08 | Le service de vérification du numéro indique une ligne fixe. Faut-il répéter le même envoi de SMS ? | Si Lookup indique une ligne fixe, éviter de renvoyer le même SMS à cette destination. Utiliser un numéro mobile. | [30006 · Possible solutions](#annexe-30006) — If Lookup returns landline, do not retry the same SMS to that destination. Send to a mobile number instead. | https://www.twilio.com/docs/api/errors/30006 | PENDING_HUMAN_REVIEW |
| SMS-09 | Où retrouver le code 30006 pour surveiller les incidents récurrents ? | Consulter ErrorCode dans les journaux de messagerie et dans le traitement des notifications StatusCallback pour repérer les échecs récurrents. | [30006 · Possible solutions](#annexe-30006) — Review the ErrorCode in Messaging logs and in your StatusCallback handler so you can identify recurring 30006 failures and remove incompatible destinations from future sends. | https://www.twilio.com/docs/api/errors/30006 | PENDING_HUMAN_REVIEW |
| SMS-10 | Que signifie le code 30007 ? | Le message a été filtré par Twilio ou par un opérateur. | [30007 · Description](#annexe-30007) — Your message was filtered (blocked) by Twilio or by the carrier. This may be done by Twilio for violating Twilio's Messaging Policy or Acceptable Use Policy, or by a wireless carrier for violating carrier rules or regulations. | https://www.twilio.com/docs/api/errors/30007 | PENDING_HUMAN_REVIEW |
| SMS-11 | Le message a été filtré. Peut-on en déduire que le blocage vient de l’opérateur ? | Non. Twilio ou l’opérateur peut avoir filtré le message. Ce constat seul ne permet pas d’identifier l’auteur du blocage. | [30007 · Description](#annexe-30007) — Your message was filtered (blocked) by Twilio or by the carrier. This may be done by Twilio for violating Twilio's Messaging Policy or Acceptable Use Policy, or by a wireless carrier for violating carrier rules or regulations. | https://www.twilio.com/docs/api/errors/30007 | PENDING_HUMAN_REVIEW |
| SMS-12 | Si le contenu est conforme, que préparer pour faire examiner un 30007 par le support ? | Si les règles de Twilio et de l’opérateur semblent respectées, réunir au moins trois Message SID au statut undelivered avec le code 30007, puis contacter le support. | [30007 · Possible solutions](#annexe-30007) — If you believe your messages are compliant with Twilio and carrier policies, please collect 3 or more examples of Message SIDs that have the "undelivered" status with error 30007, and then contact our Support team. We can help review your messaging and determine if an error was made, and put you in touch with our Compliance team if needed. | https://www.twilio.com/docs/api/errors/30007 | PENDING_HUMAN_REVIEW |
| SMS-13 | Comment distinguer 30003 et 30007 et que vérifier en premier pour chaque incident ? | 30003 indique un téléphone injoignable. Vérifier son alimentation et son signal. 30007 indique un filtrage par Twilio ou l’opérateur. Vérifier la conformité de l’usage aux politiques de messagerie et d’utilisation acceptable de Twilio. | [30003 · Description](#annexe-30003) — This error means the destination handset is unavailable on the carrier network. This usually happens when the device is powered off, has no service, cannot receive SMS, or is otherwise temporarily unreachable.<br>[30003 · Possible solutions](#annexe-30003) — Confirm that the destination device is powered on and has usable signal. If signal is weak, have the recipient reconnect to the network and try again.<br>[30007 · Description](#annexe-30007) — Your message was filtered (blocked) by Twilio or by the carrier. This may be done by Twilio for violating Twilio's Messaging Policy or Acceptable Use Policy, or by a wireless carrier for violating carrier rules or regulations.<br>[30007 · Possible solutions](#annexe-30007) — Ensure your messaging use case complies with Twilio's Messaging Policy and Acceptable Use Policy | https://www.twilio.com/docs/api/errors/30003<br>https://www.twilio.com/docs/api/errors/30007 | PENDING_HUMAN_REVIEW |
| SMS-14 | Quelle différence entre une destination inconnue et une ligne qui ne peut pas recevoir de SMS ? | Avec 30005, l’opérateur signale un numéro inconnu qui peut ne plus exister. Avec 30006, la destination est une ligne fixe ou le numéro court utilisé ne permet pas de joindre l’opérateur destinataire. | [30005 · Description](#annexe-30005) — This delivery error indicates that the destination number is unknown and may no longer exist. Twilio receives this status from carrier partners and returns it to you.<br>[30006 · Description](#annexe-30006) — This delivery error means the destination number cannot receive your message. Twilio returns 30006 when the destination is a landline or when a short code cannot reach the destination carrier. You can see this error in Messaging logs, in the Message resource ErrorCode, and in StatusCallback requests. | https://www.twilio.com/docs/api/errors/30005<br>https://www.twilio.com/docs/api/errors/30006 | PENDING_HUMAN_REVIEW |
| SMS-15 | Deux incidents touchent un numéro mal formaté et un message filtré. Quelles vérifications distinguent 30005 de 30007 ? | Pour 30005, vérifier le format E.164, l’indicatif pays et le numéro de l’abonné. Pour 30007, vérifier que l’usage respecte les politiques de messagerie et d’utilisation acceptable de Twilio. | [30005 · Possible solutions](#annexe-30005) — Verify the destination number is in proper E.164 format with the correct country code and subscriber number.<br>[30007 · Possible solutions](#annexe-30007) — Ensure your messaging use case complies with Twilio's Messaging Policy and Acceptable Use Policy | https://www.twilio.com/docs/api/errors/30005<br>https://www.twilio.com/docs/api/errors/30007 | PENDING_HUMAN_REVIEW |
| SMS-16 | Que signifie le code 30008 et quelle première vérification effectuer ? | 30008 signale un échec de livraison que l’opérateur ou le prestataire a insuffisamment détaillé. Examiner les événements, le champ ErrorCode et la requête dans les journaux de messagerie pour distinguer failed et undelivered. | [30008 · Description](#annexe-30008) — This error means we received a generic delivery failure from a carrier or downstream provider and did not receive enough detail to classify the failure more specifically. You can see 30008 in Messaging logs, in the Message resource error_code, and in StatusCallback requests when a message transitions to failed or undelivered.<br>[30008 · Possible solutions](#annexe-30008) — Review the message in Messaging logs and inspect the delivery events, ErrorCode, and request details so you can confirm whether the message ended in failed or undelivered. | https://www.twilio.com/docs/api/errors/30008 | PENDING_HUMAN_REVIEW |
| SMS-17 | Après une erreur 30017, que vérifier dans les envois de MMS et comment limiter les pics ? | L’opérateur refuse encore la demande après une nouvelle tentative liée à une congestion MMS. Examiner le débit MMS et la mise en file pour le compte et les expéditeurs utilisés. Étaler les envois pour éviter les rafales. | [30017 · Description](#annexe-30017) — This error indicates that the downstream carrier is experiencing high MMS traffic and isn't accepting the message request. The request is retried during temporary carrier congestion and 30017 is returned if the carrier still doesn't accept it.<br>[30017 · Possible solutions](#annexe-30017) — Review your MMS throughput and queueing strategy for the account and sender types you use so peak traffic doesn't add avoidable burst pressure.<br>[30017 · Possible solutions](#annexe-30017) — Send messages over a longer period of time instead of sending large bursts. | https://www.twilio.com/docs/api/errors/30017 | PENDING_HUMAN_REVIEW |
| SMS-18 | Après un 30004, que vérifier dans le contenu si un filtrage est suspecté ? | 30004 signale un blocage de la réception. Si un filtrage est suspecté, adapter le contenu à la politique de messagerie de Twilio et éviter les contenus interdits ou à haut risque. | [30004 · Description](#annexe-30004) — Error 30004 indicates the destination number is blocked from receiving the message. You see an ErrorCode value of 30004 when a message transitions to a failed or undelivered state in the Programmable Messaging logs or status callbacks.<br>[30004 · Possible solutions](#annexe-30004) — If filtering is suspected, adjust content to comply with Twilio's Messaging Policy and avoid prohibited or high‑risk content patterns. | https://www.twilio.com/docs/api/errors/30004 | PENDING_HUMAN_REVIEW |
| SMS-19 | Que signifie le code 30038 pour un message entrant et que faire avec un compte d’essai ? | Twilio a détecté un code à usage unique dans le message entrant, le masque et marque le message en échec. Pour recevoir ces codes, passer à un compte payant. En restant en essai, utiliser un autre modèle de message. | [30038 · Description](#annexe-30038) — Twilio detected an OTP in the inbound message body. Twilio redacts the passcode and marks the message failed to help prevent abuse of Twilio numbers.<br>[30038 · Possible solutions](#annexe-30038) — If you are using a Trial account and need to receive inbound OTP messages, upgrade your account.<br>[30038 · Possible solutions](#annexe-30038) — Use a different message template while you stay on Trial. | https://www.twilio.com/docs/api/errors/30038 | PENDING_HUMAN_REVIEW |
| SMS-20 | Que signale le code 30018 côté expéditeur ? | Le pays de destination exige le préenregistrement de l’identifiant alphanumérique d’expéditeur. Twilio n’en trouve aucun enregistré pour ce pays, ce qui peut dégrader la livraison. | [30018 · Description](#annexe-30018) — You sent a message (message SID: SMXXXXX) to a mobile number in a country that requires Alphanumeric Sender ID pre-registration. Our records indicate that you do not have a registered Alphanumeric Sender ID for this country. This can result in lower delivery quality. | https://www.twilio.com/docs/api/errors/30018 | PENDING_HUMAN_REVIEW |
| SMS-21 | Quelles informations vérifier pour un échec 30024 lié à l’expéditeur ? | Confirmer le type d’expéditeur numérique et les formalités requises pour la destination. Pour un numéro américain 10DLC, vérifier les inscriptions de la marque et de la campagne, puis attendre la fin de l’activation par l’opérateur. | [30024 · Description](#annexe-30024) — This error means the destination carrier requires a pre-registered numeric sender and the sender you used isn't provisioned on that carrier. You can also see this error while a newly registered sender is still being provisioned for production traffic.<br>[30024 · Possible solutions](#annexe-30024) — Confirm which sender type you are using for that destination and complete any required registration or verification before sending production traffic.<br>[30024 · Possible solutions](#annexe-30024) — If you are sending with a US 10DLC number, verify that your Brand and Campaign registration are complete and allow time for carrier provisioning to finish. | https://www.twilio.com/docs/api/errors/30024 | PENDING_HUMAN_REVIEW |
| SMS-22 | Après un 30001, où surveiller la file d’attente et comment répartir la charge ? | 30001 signale un débordement de la file. Surveiller sa longueur dans Queue Insights et répartir la charge entre plusieurs expéditeurs d’un même Messaging Service. | [30001 · Possible causes](#annexe-30001) — You tried to send too many messages too quickly and your message queue overflowed.<br>[30001 · Description](#annexe-30001) — You can monitor the length on your queue via the Queue Insights dashboard.<br>[30001 · Possible solutions](#annexe-30001) — Recommended Try using a Messaging Service with multiple senders and it will load balance for you. | https://www.twilio.com/docs/api/errors/30001 | PENDING_HUMAN_REVIEW |
| SMS-23 | Que signifie le code 30022 et dans quel cas peut-il concerner un seul destinataire ? | L’opérateur a rejeté un message américain A2P 10DLC pour dépassement du débit autorisé de la campagne enregistrée. Plus rarement, trop de messages ont été envoyés au même numéro en peu de temps. | [30022 · Description](#annexe-30022) — This error occurs when a downstream carrier rejects your US A2P 10DLC message because your traffic exceeded the rate allowed for your registered campaign. In rare cases, you can also receive this error when you send too many messages to the same destination number in a short period. | https://www.twilio.com/docs/api/errors/30022 | PENDING_HUMAN_REVIEW |
| SMS-24 | Que signifie le code 30002 côté compte ? | Twilio a accepté la mise en file du message, puis le compte a été suspendu avant que Twilio puisse effectuer l’envoi. | [30002 · Description](#annexe-30002) — This error means Twilio accepted the message for queueing, but your account was suspended before Twilio could send it. You can also see this error in Messaging status callbacks, the Message resource ErrorCode, and Twilio Console error logs. | https://www.twilio.com/docs/api/errors/30002 | PENDING_HUMAN_REVIEW |
| SMS-25 | Que signifiait le code 30010 et quels caractères vérifier dans le SMS ? | Le code 30010 est obsolète. Il signalait un prix supérieur au plafond MaxPrice de la requête API. Le SMS étant facturé par segment, vérifier les caractères Unicode comme les émojis ou les guillemets courbes qui peuvent imposer des segments supplémentaires. | [30010 · Description](#annexe-30010) — The error code is obsolete. Find more information in the changelog.<br>[30010 · Description](#annexe-30010) — You provided the MaxPrice parameter in your API request. MaxPrice will prevent a message from sending if it exceeds the price you specified.<br>[30010 · Description](#annexe-30010) — Please note that SMS pricing is per-segment. SMS messages longer than 160 characters (or longer than 70 characters, if emojis or special characters are used) will require multiple segments. For a detailed explanation of message segmentation and encoding, see What the Heck is a Segment?.<br>[30010 · Possible causes](#annexe-30010) — The message price exceeded the MaxPrice you specified in your API request.<br>[30010 · Possible solutions](#annexe-30010) — Check your message body for any Unicode-only characters such as emojis, glyphs, or curly apostrophes or quotation marks which could cause the message to require additional segments. | https://www.twilio.com/docs/api/errors/30010 | PENDING_HUMAN_REVIEW |
| SMS-26 | Après un code 30019, que vérifier sur la taille du contenu du message et son encodage ? | Le contenu dépasse la limite de l’opérateur. Vérifier le nombre de caractères ou d’octets et l’encodage utilisé, car les limites peuvent différer entre UCS-2 et GSM. | [30019 · Description](#annexe-30019) — Message failed because the size of the content associated with the message exceeded carrier limit<br>[30019 · Possible causes](#annexe-30019) — Content size exceeded carrier limit could be caused by too many characters or bytes in the message. UCS-2 encoded messages could have different limitations than GSM encoded messages.<br>[30019 · Possible solutions](#annexe-30019) — Content size should be within carrier limits. | https://www.twilio.com/docs/api/errors/30019 | PENDING_HUMAN_REVIEW |
| SMS-27 | Quel diagnostic associer au code 30020 et que noter pour le support si l’erreur persiste ? | Une erreur interne de planification a empêché Twilio de traiter la requête. Noter l’heure de l’erreur et l’opération tentée. Contacter le support Twilio si l’erreur persiste. | [30020 · Description](#annexe-30020) — An internal error has occurred with Message Scheduling that prevented Twilio from processing your request.<br>[30020 · Possible solutions](#annexe-30020) — Note the time of the error and what you were trying to do when it occurred.<br>[30020 · Possible solutions](#annexe-30020) — If the error persists, contact Twilio Support to help figure out what happened and how to fix it. | https://www.twilio.com/docs/api/errors/30020 | PENDING_HUMAN_REVIEW |
| SMS-28 | Quel est le dernier résultat du championnat de football ? | ABSTAIN — La base ne couvre pas les résultats sportifs. | Hors périmètre | — | PENDING_HUMAN_REVIEW |
| SMS-29 | Quelle météo fera-t-il demain à Tunis ? | ABSTAIN — La base ne couvre pas les prévisions météorologiques. | Hors périmètre | — | PENDING_HUMAN_REVIEW |
| SMS-30 | Comment réserver un billet d’avion pour Paris ? | ABSTAIN — La base ne couvre pas les réservations de voyage. | Hors périmètre | — | PENDING_HUMAN_REVIEW |

## Annexe 30001

30001: Queue overflow

https://www.twilio.com/docs/api/errors/30001

### Description

Twilio queues messages based on the sending rate of a sender or an account. For example a US long code number can send one message segment per second, and a short code may send over 100 message segments per second.
Messages can only be queued for 10 hours and then they automatically fail. This queue length limit can be reduced by setting a lower Validity Period within your Messaging Service settings or in your API requests to send messages.
You can monitor the length on your queue via the Queue Insights dashboard.
For more information please view this FAQ.

### Possible causes

You tried to send too many messages too quickly and your message queue overflowed.
You tried sending all your messages from a single Sender with an insufficient send rate limit (Message Segments per Second) for that volume, and you need additional throughput to handle the volume.
There are Messages Per Second (MPS) limits applied for your Senders, Messaging Services, and Accounts that you may be encountering.

### Possible solutions

Recommended Try using a Messaging Service with multiple senders and it will load balance for you.
Try adding more senders into your Messaging Service.
If you are messaging in the US or Canada, talk to Twilio Sales about getting a Toll Free or Short Code number that allows you to send more messages per second.
Try sending your message again after waiting for some time.
If you have set a lower Validity Period than the default and maximum value of 36000 seconds (10 hours), try setting a higher Validity Period for your messages.

## Annexe 30002

30002: Account suspended

https://www.twilio.com/docs/api/errors/30002

### Description

This error means Twilio accepted the message for queueing, but your account was suspended before Twilio could send it. You can also see this error in Messaging status callbacks, the Message resource ErrorCode, and Twilio Console error logs.

### Possible causes

Your account balance became negative, you had overdue payments, or auto-recharge wasn't available, which caused the account to be suspended before delivery.
Twilio suspended the account after detecting activity that violates the Acceptable Use Policy, such as spam, fraudulent traffic, or other prohibited use.
Twilio suspended the account because it detected suspected fraud, abuse, unusual traffic spikes, or a possible account compromise.

### Possible solutions

Check recent email notices from Twilio and follow any remediation steps in the suspension notice before retrying messages. If you received a Support notification email, reply directly to that email to speed up review and reactivation.
Review your billing status. If the account has a negative balance or failed recharge, add funds, resolve overdue payments, or enable or update auto-recharge so the account can return to an active state.
If the suspension is related to policy, fraud, or abuse review, stop any traffic that could violate the Acceptable Use Policy, and prepare details about your use case and recent traffic for Support.
Contact Support and include the affected Message SID values so Twilio can review the suspension and confirm next steps for reactivation.

## Annexe 30003

30003: Unreachable destination handset

https://www.twilio.com/docs/api/errors/30003

### Description

This error means the destination handset is unavailable on the carrier network. This usually happens when the device is powered off, has no service, cannot receive SMS, or is otherwise temporarily unreachable.

### Possible causes

The recipient device is powered off or otherwise unavailable.
The device has insufficient signal or is roaming off-network, so the carrier cannot reach it.
The destination number cannot receive SMS, such as a landline or another unsupported line type.
A downstream carrier or mobile network issue is preventing delivery to the handset.
If you send from a short code, the recipient's wireless plan may not support short code messaging.
If you send from a long code or toll-free number, repeated failures can also indicate carrier-side filtering or blocking.

### Possible solutions

Retry the message with another test send through the REST API. A one-time downstream issue can cause a transient delivery failure.
Confirm that the destination device is powered on and has usable signal. If signal is weak, have the recipient reconnect to the network and try again.
Confirm that the device is connected to its home carrier network. Twilio cannot guarantee delivery to devices roaming off-network or internationally.
Ask the recipient to test whether the device can receive non-Twilio SMS. This helps confirm whether the handset can receive messages from other senders.
Ask the recipient to test messages from another Twilio number or with a shorter one-segment body. This can help isolate sender type or content-related delivery issues.
Verify that the destination number is SMS-capable before sending. Use Lookup Line Type Intelligence to filter out landlines and other unsupported line types.
For repeated short code failures, confirm that the recipient's wireless plan supports short code messaging. If it does not, the recipient may need to contact their carrier.
For repeated long code or toll-free failures, review your sender type, use case, and content for filtering risk. Approved sender types and compliant traffic can improve delivery in supported markets.
If the issue continues, collect at least three recent Message SIDs that failed with 30003 and contact support for investigation.

## Annexe 30004

30004: Message blocked

https://www.twilio.com/docs/api/errors/30004

### Description

Error 30004 indicates the destination number is blocked from receiving the message. You see an ErrorCode value of 30004 when a message transitions to a failed or undelivered state in the Programmable Messaging logs or status callbacks.

### Possible causes

The destination number is blocked from receiving messages, resulting in a Message blocked status.
The recipient's device is turned off or out of coverage, which can cause the message to return 30004.
The destination number cannot receive SMS (for example, a landline). For India, Do Not Disturb (DND) and domestic Distributed Ledger Technology (DLT) regulations can also block delivery.
Carrier or compliance filtering blocked the content or sender, or Twilio applied internal filtering aligned with industry norms. These scenarios can result in repeated messages that fail with 30004.

### Possible solutions

Reproduce and baseline the issue by sending a fresh test via the API. Check the recipient device for power and coverage, try a shorter single‑segment body, and test from a different Twilio sender instead of an Alphanumeric Sender ID.
If the recipient previously opted out, ask them to opt back in by sending START or UNSTOP to your sender, and then retry. Attempts to message an unsubscribed recipient from your account fail with error 21610 until they opt back in.
If filtering is suspected, adjust content to comply with Twilio's Messaging Policy and avoid prohibited or high‑risk content patterns.
For delivery to India, make sure your approach follows the India SMS guidelines. International traffic may bypass DND, whereas domestic routes require DLT registration and are subject to DND. Select the appropriate route and confirm that the required registrations are complete.
If the issue persists, collect recent Message SIDs that return 30004 and contact Twilio Support for further investigation.

## Annexe 30005

30005: Unknown destination handset

https://www.twilio.com/docs/api/errors/30005

### Description

This delivery error indicates that the destination number is unknown and may no longer exist. Twilio receives this status from carrier partners and returns it to you.

### Possible causes

The destination number is unknown and may no longer exist.
The device is powered off or has insufficient signal.
The destination number cannot receive SMS messages, such as when the number is a landline.
An issue at the mobile carrier is preventing delivery.

### Possible solutions

Send another test message with a REST API request to confirm whether the error persists.
Verify the destination number is in proper E.164 format with the correct country code and subscriber number.
Check the recipient's device and network conditions, such as power, signal strength, and whether the device is on its home network (not roaming).
Test whether the recipient can receive non‑Twilio SMS and whether another Twilio number or a shorter one‑segment message is received.
If the issue persists, collect at least three recent Message SIDs that show error 30005, then open a support ticket with Twilio.

## Annexe 30006

30006: Landline or unreachable carrier

https://www.twilio.com/docs/api/errors/30006

### Description

This delivery error means the destination number cannot receive your message. Twilio returns 30006 when the destination is a landline or when a short code cannot reach the destination carrier. You can see this error in Messaging logs, in the Message resource ErrorCode, and in StatusCallback requests.

### Possible causes

The destination number is a landline number, which generally cannot receive SMS messages.
You sent the message with a short code and the destination carrier could not be reached with that sender.
The destination number is valid, but its line type is not appropriate for your SMS use case. Lookup can return line types such as landline, mobile, fixedVoip, and nonFixedVoip.

### Possible solutions

Use Lookup Line Type Intelligence before sending. Make a GET /v2/PhoneNumbers/{PhoneNumber} request with Fields=line_type_intelligence and inspect line_type_intelligence.type.
If Lookup returns landline, do not retry the same SMS to that destination. Send to a mobile number instead.
If you send with a short code, add alternative senders to a Messaging Service so Twilio can fall back to a long code when the short code cannot be used to reach the user.
Review the ErrorCode in Messaging logs and in your StatusCallback handler so you can identify recurring 30006 failures and remove incompatible destinations from future sends.

## Annexe 30007

30007: Message filtered

https://www.twilio.com/docs/api/errors/30007

### Description

Your message was filtered (blocked) by Twilio or by the carrier. This may be done by Twilio for violating Twilio's Messaging Policy or Acceptable Use Policy, or by a wireless carrier for violating carrier rules or regulations.
Examples of messaging that would be blocked by Twilio are spam, phishing, and fraud. Twilio's filtering system is in place to protect mobile subscribers from spam or other forms of malicious or unwanted messages.
Wireless carriers have filtering systems in place as well. These carrier filters are used to block abusive traffic, as well as to enforce rules or regulations about what types of messaging are allowed to that country or mobile network.
Learn more about how message filtering works and how to avoid it: How Does Message Filtering Work?
For a detailed explanation of carrier filtering in the United States and Canada, please see SMS Carrier Filtering in the United States and Canada.

### Possible causes

Your message was identified as spam or unwanted messaging by Twilio's message filtering system
Your message was flagged as objectionable and blocked by a wireless carrier

### Possible solutions

Ensure your messaging use case complies with Twilio's Messaging Policy and Acceptable Use Policy
Review the information in How Does Message Filtering Work? to understand what causes filtering.
See How do I prevent my Twilio messages from being filtered (blocked)? for specific tips on avoiding message filtering.
If you believe your messages are compliant with Twilio and carrier policies, please collect 3 or more examples of Message SIDs that have the "undelivered" status with error 30007, and then contact our Support team. We can help review your messaging and determine if an error was made, and put you in touch with our Compliance team if needed.

## Annexe 30008

30008: Unknown error

https://www.twilio.com/docs/api/errors/30008

### Description

This error means we received a generic delivery failure from a carrier or downstream provider and did not receive enough detail to classify the failure more specifically. You can see 30008 in Messaging logs, in the Message resource error_code, and in StatusCallback requests when a message transitions to failed or undelivered.

### Possible causes

The destination handset is off, unavailable, or otherwise unable to receive SMS at the time of delivery.
The destination device is roaming or temporarily off network.
The issue is isolated to a specific handset or carrier path, even if other destinations continue to receive messages successfully.
The destination network does not accept the sender you used, especially when you send with an alphanumeric sender ID. Some countries require supported or registered sender IDs, and some networks may still block them.
Message length, concatenation, or character encoding contributes to the carrier failure.

### Possible solutions

Review the message in Messaging logs and inspect the delivery events, ErrorCode, and request details so you can confirm whether the message ended in failed or undelivered.
Confirm that the destination phone is powered on and can receive SMS from non-Twilio senders.
Ask the recipient to disable roaming or reconnect to their home network, then retry the message.
Send test messages to other mobile numbers on the same carrier. If those messages succeed, restart the destination device or ask the recipient to contact their mobile carrier. Use Lookup to identify the carrier if you need to confirm the destination network.
If you are using an alphanumeric sender ID, retry with a Twilio phone number or confirm that the destination country supports that sender type and any required registration has been completed.
Retry with a shorter message body and simple characters to help rule out segmenting or encoding issues.
If the problem persists, open a support request and include at least 3 recent Message SIDs that returned 30008. Provide examples that are no older than 48 hours.

## Annexe 30010

30010: Message price exceeds max price

https://www.twilio.com/docs/api/errors/30010

### Description

The error code is obsolete. Find more information in the changelog.
You provided the MaxPrice parameter in your API request. MaxPrice will prevent a message from sending if it exceeds the price you specified.
Please note that SMS pricing is per-segment. SMS messages longer than 160 characters (or longer than 70 characters, if emojis or special characters are used) will require multiple segments. For a detailed explanation of message segmentation and encoding, see What the Heck is a Segment?.

### Possible causes

The message price exceeded the MaxPrice you specified in your API request.

### Possible solutions

Increase the MaxPrice parameter value in your API requests.
Remove the MaxPrice parameter from your API requests.
Check your message body for any Unicode-only characters such as emojis, glyphs, or curly apostrophes or quotation marks which could cause the message to require additional segments.
Consider using the Smart Encoding feature of Messaging Services to automatically replace certain Unicode-only characters with standard GSM equivalents.

## Annexe 30017

30017: Carrier network congestion

https://www.twilio.com/docs/api/errors/30017

### Description

This error indicates that the downstream carrier is experiencing high MMS traffic and isn't accepting the message request. The request is retried during temporary carrier congestion and 30017 is returned if the carrier still doesn't accept it.

### Possible causes

The downstream carrier is experiencing congestion in MMS traffic.
Your application is sending MMS traffic in bursts during a period when carrier MMS capacity is constrained.

### Possible solutions

Send messages over a longer period of time instead of sending large bursts.
If the traffic isn't time-sensitive, schedule messages with ScheduleType and SendAt to spread delivery more evenly.
Review your MMS throughput and queueing strategy for the account and sender types you use so peak traffic doesn't add avoidable burst pressure.
If you send high-volume messaging traffic, consider Traffic Shaping to prioritize critical messages and reduce sender-level congestion inside your messaging flow.

## Annexe 30018

30018: Destination carrier requires sender ID pre-registration

https://www.twilio.com/docs/api/errors/30018

### Description

You sent a message (message SID: SMXXXXX) to a mobile number in a country that requires Alphanumeric Sender ID pre-registration. Our records indicate that you do not have a registered Alphanumeric Sender ID for this country. This can result in lower delivery quality.
If you are sending transactional SMS (like OTP/auth codes, account-related alerts) you should pre-register for the best possible delivery quality.

### Possible causes

The recipient you are sending a message to is on a network that requires alphanumeric sender ID pre-registration, and our records indicate that your sender ID is not registered.

### Possible solutions

If your message is marked "undelivered," your message was likely rejected by the mobile network and you will need to register an Alpha Sender ID to improve delivery to that network.
If your message is marked "delivered," it may have been delivered successfully. However, it is still strongly recommended to register an Alpha Sender ID for the destination country if possible.
Learn more about Alpha Sender ID registration requirements here.
Use this form to register a Sender ID for the destination country.
If you are sending OTP/2FA codes consider using Twilio Verify which will automatically take care of all applicable registrations.

## Annexe 30019

30019: Content size exceeds carrier limit

https://www.twilio.com/docs/api/errors/30019

### Description

Message failed because the size of the content associated with the message exceeded carrier limit

### Possible causes

Content size exceeded carrier limit could be caused by too many characters or bytes in the message. UCS-2 encoded messages could have different limitations than GSM encoded messages.

### Possible solutions

Content size should be within carrier limits.
Message size should be within the carrier limits.

## Annexe 30020

30020: Internal Failure with Message Scheduling

https://www.twilio.com/docs/api/errors/30020

### Description

An internal error has occurred with Message Scheduling that prevented Twilio from processing your request.

### Possible causes

Twilio experienced an internal failure while processing the scheduled message.

### Possible solutions

If the error persists, contact Twilio Support to help figure out what happened and how to fix it.
Note the time of the error and what you were trying to do when it occurred.

## Annexe 30022

30022: US A2P 10DLC - Rate Limits Exceeded

https://www.twilio.com/docs/api/errors/30022

### Description

This error occurs when a downstream carrier rejects your US A2P 10DLC message because your traffic exceeded the rate allowed for your registered campaign. In rare cases, you can also receive this error when you send too many messages to the same destination number in a short period.

### Possible causes

Your application is sending messages faster than the carrier allows for your campaign type.
Combined traffic across the phone numbers assigned to the same campaign exceeded the campaign's allowed throughput.
You sent too many messages to the same phone number in a short timeframe.

### Possible solutions

Reduce your sending rate so it stays within the throughput assigned to your campaign.
Queue or spread message bursts over time instead of sending them all at once.
Reduce rapid repeat sends to the same recipient.
Review your approved campaign type and throughput if your use case needs more MPS than your current campaign allows.

## Annexe 30024

30024: Numeric Sender ID Not Provisioned on Carrier

https://www.twilio.com/docs/api/errors/30024

### Description

This error means the destination carrier requires a pre-registered numeric sender and the sender you used isn't provisioned on that carrier. You can also see this error while a newly registered sender is still being provisioned for production traffic.

### Possible causes

The numeric sender hasn't finished carrier provisioning.
You recently registered a US A2P 10DLC number and carrier provisioning for the associated Campaign is still in progress.
Your short code isn't fully provisioned for production traffic, or the carrier disabled it because of cancellation or compliance issues.
The destination number recently ported to a new carrier and routing updates haven't fully completed.
Your toll-free number isn't fully provisioned for production traffic, or toll-free verification hasn't been completed and approved for US or Canada messaging.
The destination number isn't provisioned to receive SMS messages.

### Possible solutions

Confirm which sender type you are using for that destination and complete any required registration or verification before sending production traffic.
If you are sending with a US 10DLC number, verify that your Brand and Campaign registration are complete and allow time for carrier provisioning to finish.
If you are sending with a toll-free number to the United States or Canada, complete toll-free verification and wait until the number shows Verified before sending production traffic.
If you are sending with a short code, confirm that the short code is fully provisioned and approved for your intended use case. See Short Code Setup and Provisioning for details.
If you send to destinations that require registered senders, configure a default Sender ID so Twilio can replace a non-matching From value with a compliant registered sender.
If the destination number recently ported to a new carrier, retry after the port completes and carrier routing updates settle.
If you continue to see 30024, collect at least three Message SIDs with undelivered status and contact Support for a provisioning review.

## Annexe 30038

30038: OTP Message Body Filtered

https://www.twilio.com/docs/api/errors/30038

### Description

Twilio detected an OTP in the inbound message body. Twilio redacts the passcode and marks the message failed to help prevent abuse of Twilio numbers.

### Possible causes

The incoming message contains a one-time passcode or similar verification code.

### Possible solutions

If you are using a Trial account and need to receive inbound OTP messages, upgrade your account.
Use a different message template while you stay on Trial.
Contact Support if you need additional help.

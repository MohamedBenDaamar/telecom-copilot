# Relecture humaine M4 — questions candidates

Décision attendue pour chaque ligne : `ACCEPTED`, `REJECTED` ou `REVISE`. Aucune ligne n’est validée dans ce fichier généré.

| ID | Question | Réponse proposée | Passage exact fourni | URL Twilio | Décision |
| --- | --- | --- | --- | --- | --- |
| SMS-01 | Que signale le code 30003 ? | Le réseau ne parvient pas à joindre le téléphone destinataire. La cause exacte reste à vérifier. | [30003](#annexe-30003) | https://www.twilio.com/docs/api/errors/30003 | PENDING_HUMAN_REVIEW |
| SMS-02 | Le téléphone du destinataire semble hors réseau. Quelles vérifications lui demander ? | Vérifier que le téléphone est allumé, capte le réseau et se trouve sur le réseau de son opérateur habituel. | [30003](#annexe-30003) | https://www.twilio.com/docs/api/errors/30003 | PENDING_HUMAN_REVIEW |
| SMS-03 | Après une erreur 30003, comment vérifier si le mobile reçoit d’autres SMS ? | Demander au destinataire de vérifier la réception de messages provenant d’un autre service que Twilio. | [30003](#annexe-30003) | https://www.twilio.com/docs/api/errors/30003 | PENDING_HUMAN_REVIEW |
| SMS-04 | Un 30005 signifie-t-il que le numéro a définitivement disparu ? | L’opérateur indique une destination inconnue. Le numéro peut avoir disparu, mais ce seul retour ne permet pas de l’affirmer. | [30005](#annexe-30005) | https://www.twilio.com/docs/api/errors/30005 | PENDING_HUMAN_REVIEW |
| SMS-05 | Quel format de numéro vérifier après un échec 30005 ? | Contrôler le format E.164, notamment l’indicatif du pays et le numéro de l’abonné. | [30005](#annexe-30005) | https://www.twilio.com/docs/api/errors/30005 | PENDING_HUMAN_REVIEW |
| SMS-06 | Pourquoi tester un SMS court après un 30005 ? | Un essai sur un seul segment ou depuis un autre numéro permet de comparer les conditions de livraison. | [30005](#annexe-30005) | https://www.twilio.com/docs/api/errors/30005 | PENDING_HUMAN_REVIEW |
| SMS-07 | Le code 30006 prouve-t-il que le destinataire a une ligne fixe ? | Non. Il peut aussi signaler que le numéro court utilisé ne permet pas de joindre l’opérateur destinataire. | [30006](#annexe-30006) | https://www.twilio.com/docs/api/errors/30006 | PENDING_HUMAN_REVIEW |
| SMS-08 | Le service de vérification du numéro indique une ligne fixe. Faut-il répéter le même envoi de SMS ? | Éviter de renvoyer le même SMS à cette ligne et demander un numéro mobile. | [30006](#annexe-30006) | https://www.twilio.com/docs/api/errors/30006 | PENDING_HUMAN_REVIEW |
| SMS-09 | Où retrouver le code 30006 pour surveiller les incidents récurrents ? | Examiner le champ ErrorCode dans les journaux de messagerie ou les notifications StatusCallback. | [30006](#annexe-30006) | https://www.twilio.com/docs/api/errors/30006 | PENDING_HUMAN_REVIEW |
| SMS-10 | Que signifie le code 30007 ? | Le message a été filtré par Twilio ou par un opérateur. | [30007](#annexe-30007) | https://www.twilio.com/docs/api/errors/30007 | PENDING_HUMAN_REVIEW |
| SMS-11 | Le message a été filtré. Peut-on en déduire que le blocage vient de l’opérateur ? | Non. Twilio peut également filtrer le message. Le code seul ne permet pas d’attribuer le blocage. | [30007](#annexe-30007) | https://www.twilio.com/docs/api/errors/30007 | PENDING_HUMAN_REVIEW |
| SMS-12 | Si le contenu est conforme, que préparer pour faire examiner un 30007 par le support ? | Rassembler au moins trois identifiants de messages au statut undelivered associés au code 30007, puis contacter le support. | [30007](#annexe-30007) | https://www.twilio.com/docs/api/errors/30007 | PENDING_HUMAN_REVIEW |
| SMS-13 | Comment distinguer 30003 et 30007 et que vérifier en premier pour chaque incident ? | Pour 30003, vérifier la disponibilité du mobile et son réseau. Pour 30007, examiner le filtrage et la conformité du message aux règles de messagerie. | [30003](#annexe-30003), [30007](#annexe-30007) | https://www.twilio.com/docs/api/errors/30003<br>https://www.twilio.com/docs/api/errors/30007 | PENDING_HUMAN_REVIEW |
| SMS-14 | Quelle différence entre une destination inconnue et une ligne qui ne peut pas recevoir de SMS ? | 30005 désigne une destination signalée comme inconnue. 30006 inclut le cas d’une ligne fixe ou d’un opérateur inaccessible depuis un numéro court. | [30005](#annexe-30005), [30006](#annexe-30006) | https://www.twilio.com/docs/api/errors/30005<br>https://www.twilio.com/docs/api/errors/30006 | PENDING_HUMAN_REVIEW |
| SMS-15 | Deux incidents touchent un numéro mal formaté et un message filtré. Quelles vérifications distinguent 30005 de 30007 ? | En cas de 30005, vérifier le numéro au format E.164. Pour 30007, examiner les règles de messagerie susceptibles d’expliquer le filtrage. | [30005](#annexe-30005), [30007](#annexe-30007) | https://www.twilio.com/docs/api/errors/30005<br>https://www.twilio.com/docs/api/errors/30007 | PENDING_HUMAN_REVIEW |
| SMS-16 | Que signifie le code 30008 et quelle première vérification effectuer ? | Vérifier la destination et les conditions de livraison signalées par la fiche Twilio avant de renvoyer le message. | [30008](#annexe-30008) | https://www.twilio.com/docs/api/errors/30008 | PENDING_HUMAN_REVIEW |
| SMS-17 | Quelle vérification associer au code 30017 ? | Consulter la cause et les vérifications indiquées dans la fiche Twilio du code 30017 avant de conclure sur la destination. | [30017](#annexe-30017) | https://www.twilio.com/docs/api/errors/30017 | PENDING_HUMAN_REVIEW |
| SMS-18 | Que vérifier quand un message est rejeté par les règles de filtrage avec le code 30004 ? | Examiner le contenu, les règles de filtrage et les informations d’erreur de la fiche Twilio avant une nouvelle tentative. | [30004](#annexe-30004) | https://www.twilio.com/docs/api/errors/30004 | PENDING_HUMAN_REVIEW |
| SMS-19 | Que documenter pour diagnostiquer un code 30038 ? | Conserver le code, les identifiants de message et le contenu utile à l’examen de la fiche de filtrage Twilio. | [30038](#annexe-30038) | https://www.twilio.com/docs/api/errors/30038 | PENDING_HUMAN_REVIEW |
| SMS-20 | Que signale le code 30018 côté expéditeur ? | La fiche Twilio du code 30018 doit être consultée pour distinguer le problème de l’expéditeur des problèmes de destination. | [30018](#annexe-30018) | https://www.twilio.com/docs/api/errors/30018 | PENDING_HUMAN_REVIEW |
| SMS-21 | Quelles informations vérifier pour un échec 30024 lié à l’expéditeur ? | Vérifier les informations et les conditions d’envoi de l’expéditeur décrites dans la fiche Twilio du code 30024. | [30024](#annexe-30024) | https://www.twilio.com/docs/api/errors/30024 | PENDING_HUMAN_REVIEW |
| SMS-22 | Que vérifier lorsque la capacité d’envoi est signalée par le code 30001 ? | Contrôler la capacité d’envoi et les limites décrites dans la fiche Twilio du code 30001. | [30001](#annexe-30001) | https://www.twilio.com/docs/api/errors/30001 | PENDING_HUMAN_REVIEW |
| SMS-23 | Comment distinguer le problème de capacité 30022 d’un problème de destination ? | Commencer par vérifier la capacité mentionnée par la fiche 30022, puis séparer ce diagnostic des codes qui décrivent une destination. | [30022](#annexe-30022) | https://www.twilio.com/docs/api/errors/30022 | PENDING_HUMAN_REVIEW |
| SMS-24 | Que signifie le code 30002 côté compte ? | Consulter la fiche Twilio 30002 et vérifier l’état du compte avant de conclure sur la livraison du SMS. | [30002](#annexe-30002) | https://www.twilio.com/docs/api/errors/30002 | PENDING_HUMAN_REVIEW |
| SMS-25 | Quelles vérifications lancer pour un code 30010 lié au compte ? | Vérifier les paramètres et l’état du compte indiqués dans la fiche Twilio du code 30010. | [30010](#annexe-30010) | https://www.twilio.com/docs/api/errors/30010 | PENDING_HUMAN_REVIEW |
| SMS-26 | Que vérifier dans la fiche du message après un code 30019 ? | Examiner les éléments du message et les conditions signalées par la fiche Twilio du code 30019. | [30019](#annexe-30019) | https://www.twilio.com/docs/api/errors/30019 | PENDING_HUMAN_REVIEW |
| SMS-27 | Quel diagnostic associer au code 30020 et quelles preuves conserver ? | Conserver le code, l’identifiant du message et les éléments utiles indiqués par la fiche Twilio du code 30020. | [30020](#annexe-30020) | https://www.twilio.com/docs/api/errors/30020 | PENDING_HUMAN_REVIEW |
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

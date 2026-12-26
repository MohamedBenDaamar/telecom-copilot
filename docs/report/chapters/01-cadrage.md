# 1. Diagnostiquer un échec de livraison SMS

Un technicien de premier niveau reçoit deux tickets. Dans les deux cas, le destinataire indique que le SMS n’est jamais arrivé. Le premier ticket mentionne 30003, le second 30007. La plainte est la même, mais la première vérification change. Une réponse utile doit identifier cette différence, conserver l’incertitude du diagnostic et permettre de vérifier le conseil dans la documentation.

## Deux codes, deux décisions

| Code Twilio | Ce que le code indique | Premier contrôle documenté |
| --- | --- | --- |
| 30003 | Le téléphone du destinataire est indisponible sur le réseau de l’opérateur. | Vérifier que le téléphone est allumé et reçoit un signal suffisant. |
| 30007 | Twilio ou l’opérateur a filtré le message. Le code seul ne permet pas d’identifier lequel. | Vérifier la conformité de l’usage aux règles de messagerie applicables. |

Pour le second ticket, le contrôle de conformité aide à examiner les causes possibles. Il ne confirme pas à lui seul le sort d’un envoi précis. Cette distinction entre ce que l’on observe et ce que l’on recommande sert de fil conducteur à l’évaluation.

## Périmètre de la solution

twilioCopilot aide le support à consulter une sélection de fiches Twilio en anglais. L’interface et les exemples sont en anglais. Le moteur vise la langue de la question et utilise l’anglais si la détection échoue. Le système n’a accès ni au compte du client ni à ses journaux de livraison. Il n’envoie aucun message. Le technicien conserve la responsabilité du diagnostic et des actions sur le réseau.

J’ai cherché à déterminer dans quelles conditions le système retrouve les instructions utiles et les restitue avec une citation vérifiable. Pour y répondre, je distingue le classement des fiches, la sélection des extraits et le sens de la réponse finale.

> Twilio, fiches 30003 et 30007, sections Description et Possible solutions. Instantané du 24 décembre 2026, deployment/twilio.json.

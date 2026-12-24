# 1. Diagnostic documentaire des échecs de livraison de SMS

## 1.1 Problème métier

Lorsqu’un client signale qu’un SMS n’est jamais arrivé, le technicien de support dispose parfois d’un code d’erreur et parfois d’une simple description du symptôme. Dans les deux situations, il doit choisir la première vérification utile et expliquer sa décision.

Chez Twilio, le code [30003](https://www.twilio.com/docs/api/errors/30003) désigne un téléphone que le réseau ne parvient pas à joindre. Le technicien peut commencer par vérifier le signal et la disponibilité du mobile. Le code [30007](https://www.twilio.com/docs/api/errors/30007) indique un filtrage. Il oriente l’analyse vers les règles de messagerie. Le code seul ne permet pas d’attribuer ce filtrage à un intervenant précis.

Cette distinction motive la question étudiée dans ce projet. Comment retrouver les passages pertinents à partir d’un code exact ou d’une description libre, puis justifier chaque conseil par un extrait vérifiable ?

## 1.2 Périmètre et données

TelecomCopilot s’adresse au support technique de premier niveau. Le périmètre initial comprend quatre fiches publiques de Twilio. Aux deux incidents précédents s’ajoutent la [destination inconnue, 30005](https://www.twilio.com/docs/api/errors/30005), et la [ligne fixe ou l’opérateur inaccessible, 30006](https://www.twilio.com/docs/api/errors/30006). La cible de départ est de vingt passages distincts pour l’étape de classement. Le nombre de passages effectivement exploitables sera mesuré après ingestion.

Le système vise à proposer des vérifications documentées. Il ne consulte aucun compte client et ne déclenche aucun envoi. Cette limite permet de travailler sans conserver de numéro personnel ni de contenu de message. Elle exclut aussi toute conclusion définitive sur un incident individuel en l’absence de journaux.

## 1.3 Hypothèse et protocole

L’hypothèse de travail est que la combinaison d’une recherche lexicale sur les codes et d’une recherche sémantique sur les symptômes améliore le classement des sources utiles. Le protocole prévoit de comparer une recherche vectorielle seule, une fusion de rangs avec BM25, puis un reclassement des résultats par un Cross-Encoder. La comparaison portera sur les mêmes questions et les mêmes sources attendues.

Pour chaque question, le protocole mesure la présence des documents attendus parmi les cinq premiers passages, la fidélité de la réponse aux extraits, sa pertinence et le délai observé par l’utilisateur. Une réponse qui évoque deux incidents doit renvoyer aux deux fiches correspondantes. Lorsque les sources ne suffisent pas, l’assistant doit indiquer ce qui reste indéterminé.

La première série de quinze questions en français sert à préparer la revue humaine. Son périmètre restreint et la répétition de certains codes limitent la portée des conclusions. Les essais devront distinguer les requêtes contenant un code des descriptions libres, notamment lorsque les documents sources sont rédigés en anglais.

## 1.4 Sélection des sources et limites de l’évaluation

À partir des quatre incidents pilotes, la sélection a été élargie à 34 fiches du [dictionnaire des erreurs Twilio](https://www.twilio.com/docs/api/errors). Le classement ci-dessous regroupe les incidents selon le premier axe de diagnostic à explorer.

| Axe | Fiches sélectionnées |
|---|---:|
| Identification et enregistrement de l’expéditeur | 10 |
| Capacité, débit et quotas | 6 |
| Contenu, planification et validité du message | 6 |
| Destination et réseau | 5 |
| Filtrage et blocage | 4 |
| Compte et limites d’envoi | 3 |
| **Total** | **34** |

Les quinze questions proposées citent seulement quatre fiches de deux familles. Par exemple, une réponse correcte sur le filtrage ne permet pas de conclure que le système sait expliquer un dépassement de quota. Avant de publier un score global, il faudra diversifier les questions et les faire relire. Le catalogue mesure le nombre de sources sélectionnées. Le volume de texte et le nombre de passages distincts seront mesurés à l’ingestion.

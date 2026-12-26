# 5. Comment une réponse obtient ses citations

Le moteur distingue la demande de catalogue, le diagnostic et la clarification. Il masque les données sensibles reconnues avant de planifier la réponse. Pour une recherche, il peut reformuler la demande en anglais. Le serveur contrôle les identifiants, les filtres et les références aux tours antérieurs.

## Une vérification en deux temps

Qwen3-4B associe chaque phrase à un ou plusieurs passages. Une phrase qui compare deux codes doit citer des passages couvrant chacun des deux. Le serveur vérifie les identifiants. Le modèle juge ensuite si les extraits justifient ensemble toute la phrase. Une affirmation sans appui est retirée avec les références devenues inutiles.

Le modèle examine aussi la réponse restante dans son ensemble. Il vérifie qu’elle couvre les sujets demandés et documentés. Le serveur autorise au plus une nouvelle tentative. Faute de réponse complète, il peut s’abstenir. Le contrôle du sens peut se tromper, même lorsque le code et le lien sont valides.

## Les quatre cas à revoir

| Cas | Situation initiale | Information attendue | Résultat | Source |
| --- | --- | --- | --- | --- |
| SMS-04 | Refus | Numéro inconnu | Reprise | 30005 |
| SMS-09 | Refus | Journaux et suivi | Reprise | 30006 |
| SMS-13 | Deux codes incomplets | Signal et règles | Reprise | 30003, 30007 |
| SMS-15 | Deux codes incomplets | Format et règles | Reprise | 30005, 30007 |

Pour SMS-04 et SMS-09, les preuves figuraient déjà dans la sélection. Pour SMS-13 et SMS-15, des instructions manquaient dans les passages retenus. Le dernier essai reproduit les quatre réponses du test ciblé et leurs sources. La comparaison de sens retrouve les points demandés par le relecteur.

> Contrôle des affirmations et de la réponse, app/generation.py et app/inference/conversation.py. Traces des quatre cas, docs/benchmarks/sms-en, fichiers Retest et Checkpoint.

# 5.1. Que mesurent les 27 questions en anglais ?

Chaque question démarre sans historique. Le modèle reçoit la demande et au plus cinq extraits. Les réponses attendues et les avis du relecteur restent hors de ses entrées. Ces chiffres précèdent la correction des citations multiples.

| Indicateur | Première série | Dernière série |
| --- | ---: | ---: |
| Réponses techniques | 22 sur 27 | 26 sur 27 |
| Abstentions | 4 | 0 |
| Réponses générales | 1 | 1 |
| Extraits attendus retrouvés en entier | 40 sur 53 | 43 sur 53 |
| Fidélité Ragas sur les réponses notées | 0,437 sur 21 | 0,562 sur 26 |
| Fidélité sur les 21 mêmes questions | 0,437 | 0,494 |

## Avis du relecteur et mesure automatique

Le premier fichier contient 23 avis « Correct » et quatre demandes de révision. Le relecteur a accepté la clôture après la reprise des quatre cas. Cette décision porte sur la phase. Le dossier ne contient pas 27 nouveaux verdicts individuels sur les dernières réponses. SMS-08, classé correct au départ, reçoit encore un message général sans recherche.

Ragas 0.2.15 utilise Qwen2.5-3B pour décomposer une réponse et vérifier ses affirmations face à tous les passages retenus. Sa moyenne reste sous la cible de 0,85. Le juge a atteint sa limite de sortie deux fois sur l’ancienne réponse SMS-22. Les moyennes excluent ce résultat absent. Sur SMS-05, il a transformé un conseil de vérification en diagnostic. Sur SMS-24, il a accepté des causes possibles présentées comme certaines.

Les deux premières campagnes françaises ont obtenu 13 puis 17 réponses et une fidélité de 0,519 puis 0,353. Les questions et les consignes ont changé depuis. Ces valeurs ne mesurent pas une progression directe vers le résultat anglais.

> Traces et jugements par affirmation, docs/benchmarks/sms-en/TelecomCopilot-SMS-Checkpoint.json. Historique français, docs/testing/Dialogue-audit.md.

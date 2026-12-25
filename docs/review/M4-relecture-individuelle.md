# Relecture individuelle du 25 décembre 2026

Mohamed BEN DAAMAR a enregistré 30 acceptations. La copie de la révision 171 est conservée hors du dépôt dans `data/cache/review/M4-decisions-r171.json`. Les 27 références SMS ont été extraites sans réécriture dans [le jeu de référence](../../data/benchmark_golden.json). La comparaison avec la sauvegarde a porté sur les identifiants, les textes, le relecteur, la date et la décision. Les questions et passages proviennent du jeu candidat. Les données d’évaluation restent hors des images et de l’index de diagnostic.

| Destination | Filtrage | Expéditeur | Capacité | Compte | Message |
|---|---|---|---|---|---|
| 12 | 7 | 2 | 2 | 2 | 2 |

Les contrôles de structure et le lecteur Ragas acceptent 27 questions distinctes et trois cas multisources. Empreinte canonique du jeu selon scripts.ragas_eval.fingerprint : `2ab132bffd2219ee4b9e80d71ad2e71ddd252c4a770dabe6f3aa023683cf282f`.

## Limites avant interprétation

L’acceptation constate une relecture. Elle ne garantit pas que chacune des affirmations soit déductible du corpus. Exemples repérés avant toute mesure sur ce jeu :

- SMS-03 et SMS-06. Le premier texte omet le test depuis un autre service. Le second attribue au test court une capacité à identifier la cause que l’extrait ne démontre pas.
- SMS-02 et SMS-14. Les références ajoutent respectivement 30005 et 21635 aux codes des passages fournis.
- SMS-16, SMS-19, SMS-21, SMS-23, SMS-25 et SMS-27. Il manque respectivement la vérification dans les journaux, la conduite à tenir en essai, les contrôles d’enregistrement, le cas d’un seul destinataire, les caractères à vérifier et les informations à transmettre au support.
- Le contrôle porte sur un échantillon de points de vigilance. Une référence trop large peut pénaliser un contexte exact. Une référence incomplète peut masquer une omission. Toute correction devra être réapprouvée et suivie d’une nouvelle mesure.

## Questions extérieures au corpus

Les réponses SMS-28 à SMS-30 expriment une attente de service général sur le football, la météo et les voyages. Ces trois décisions sont conservées dans la sauvegarde. Elles ne décrivent pas des refus attendus. Elles ne peuvent donc pas servir de références de refus ou de vérités établies par Twilio. Le taux de refus reste non mesuré sur ce jeu. La recherche Web dispose de son propre contrôle, distinct du parcours SMS.

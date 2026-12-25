# Découverte des fiches SMS Twilio

## Objectif et périmètre

Remplacer la sélection manuelle pour les nouvelles collectes. Conserver le jeu évalué, ses 27 questions et son alias pendant la qualification. Le périmètre est le diagnostic d’envoi et de réception de SMS, y compris les prérequis de consentement, d’expéditeur et de capacité. Le dictionnaire comprend aussi des avertissements et d’autres produits.

## Étapes et critères de réception

1. Lire le [dictionnaire Markdown](https://www.twilio.com/docs/api/errors.md). Vérifier toutes les lignes, les liens, les doublons et la fin du fichier. Comparer la présélection aux sources historiques sans les utiliser pour décider des ajouts.
2. Proposer une lecture exhaustive et une présélection économique. Collecter les articles à partir de codes validés, avec reprise, limitation du débit et traçabilité des échecs. Distinguer les preuves SMS des cas ambigus et des autres canaux.
3. Produire un instantané candidat et un manifeste des décisions. Réutiliser le découpage, l’encodeur et les contrôles Qdrant. Interdire tout changement de l’alias actif et bloquer l’indexation si la collecte est incomplète.
4. Tester sur le dictionnaire réel, sur un échantillon d’articles et sur des données synthétiques, notamment les codes hors de la série 300xx. Documenter les limites, les mesures et les conditions de promotion dans le rapport. Aucun score de la campagne historique ne vaut pour le nouvel index.

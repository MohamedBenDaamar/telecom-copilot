# Recette du dialogue en conditions réelles

## Plan de correction du 25 décembre 2026

La version 25bdbb8 a démarré dans le profil isolé. Le service signale PostgreSQL, Qdrant, le moteur et l’index disponibles. Le navigateur reçoit un brouillon de comparaison sans marqueurs valides puis une abstention. Une demande générale en anglais abrégé renvoie cinq fiches de la seule famille Message.

1. Exiger une indication explicite dans la question avant de limiter les familles. Respecter les filtres manuels et la pagination.
2. Pour les comparaisons, présenter séparément les extraits de sens et de contrôle. Lier les phrases aux identifiants des passages donnés au modèle. Conserver la vérification sémantique, la couverture et la correction du brouillon.
3. Rejouer les deux demandes réelles et une autre paire dans le navigateur. Distinguer la recette de la mesure Ragas.

## Observations dans le navigateur

Le profil telecom-dialogue utilise 34 fiches et 239 passages. Le service sur le port 18000 a indiqué que PostgreSQL, Qdrant, le moteur et l’index étaient prêts. Les observations suivantes proviennent de l’interface sur le port 13000 pendant les corrections successives, avec cinq passages par défaut. Il s’agit de contrôles ciblés, sans estimation du taux de réussite général.

| Demande | Résultat observé |
|---|---|
| what r the diff codes err ? | Cinq titres avec citations, de 30001 à 30005. Le bouton de suite annonce 29 fiches restantes. |
| j e voudrere avoir tous les code erreur de twilio idiot | Même première page sans filtre de famille implicite. |
| Quelle différence entre 30003 et 30007 et que dois-je vérifier dans chaque cas ? | Deux réponses finales successives avec quatre citations chacune. Description et contrôle du téléphone pour 30003 (C3, C2), filtrage et contrôle des règles pour 30007 (C5, C4). Vérification du panneau des sources. |
| Quelle différence entre 30005 et 30006 ? | Quatre citations. Le modèle distingue un numéro inconnu d’une destination qui ne peut pas recevoir le message. Formulation du contrôle du type de ligne maladroite. |
| Liste des codes Twilio, puis « Et le troisième, ça veut dire quoi ? » | Le dernier essai reprend 30003 et cite la description C3. Un test hors ligne modifie l’ordre et vérifie que le troisième élément change. |

## Interprétation et limites

Les essais intermédiaires ont révélé une clarification inutile, une abstention de génération, une comparaison jugée incomplète et plusieurs retraits de brouillons après un renvoi ordinal. Un brouillon sans citation a été observé lors du renvoi. Le motif interne de chaque échec n’a pas été enregistré.

Le plan reste proposé par le modèle. Des règles bornent les filtres de famille, les demandes de liste et les positions dans la dernière page. Pour une définition ou une comparaison structurée, le serveur associe chaque phrase produite à son passage de départ. Les contrôles portent sur les codes, les sources, le sens et les éléments demandés. Aucun texte de diagnostic n’est associé à un numéro dans le code.

Le français reste perfectible, notamment « Cet erreur ». La pertinence BGE moyenne affichée pour la comparaison 30003 / 30007 est de 0,62 %. Cette transformation des scores bruts ne mesure pas l’exactitude. Les extraits retenus peuvent être moins bien classés pour couvrir les deux codes et les sections nécessaires.

La suite locale a donné 248 réussites et trois tests facultatifs ignorés en 3,71 s, avec 92,23 % de couverture. Le seuil de trois secondes est dépassé sur cet essai. Ruff, le formatage, mypy, les contrôles du catalogue et du périmètre ont réussi. Le contrôle des associations a vérifié 632 cas avec plans fournis. La revue humaine et les mesures Ragas restent ouvertes.

## Correction des demandes de sens et de contrôle pour un code

Le bouton de suggestion construit une question pour chaque fiche. La question sur 30024 a abouti à un refus malgré une description et des consignes dans l’index. Le message affiché correspond au contrôle des actions. Le détail du brouillon retiré est inconnu.

1. Reproduire le défaut de sélection sur une question qui demande le sens et les vérifications pour un seul code.
2. Appliquer les mêmes garanties de couverture que pour plusieurs codes. Conserver les filtres, le budget, la provenance et le contrôle des affirmations.
3. Contrôler les 34 suggestions sur les passages indexés, puis vérifier la réponse à 30024 dans le navigateur. Distinguer les essais avec modèles simulés et réels.

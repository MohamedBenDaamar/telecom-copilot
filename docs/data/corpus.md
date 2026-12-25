# Sélection des sources pour le diagnostic SMS

## Objectif et critères de sélection

Préparer un catalogue de 30 à 50 fiches distinctes issues du [dictionnaire Twilio](https://www.twilio.com/docs/api/errors). Vérifier pour chaque référence que le code de la page correspond au code prévu. Couvrir les six familles retenues et toutes les sources des quinze cas candidats. Exclure les erreurs réservées à la voix, au MMS ou au RCS.

## Protocole de collecte

Enregistrer l’URL canonique, la date et la section d’origine. Extraire les descriptions, causes et pistes de résolution. Retirer la navigation et les doublons. Préserver les codes en clair pour la recherche lexicale. Viser 150 à 300 passages utiles, sans dupliquer les textes pour atteindre ce volume. Si les fiches sont courtes, élargir aux guides de diagnostic et de suivi des statuts.

Réserver les questions et les réponses de référence à l’évaluation. Comparer les codes proches, les descriptions sans code et les questions à deux sources. Conserver aussi des questions hors périmètre pour tester le refus de conclure. Aucun journal client ne fait partie du corpus.

## Contrôle du catalogue

Le 24 décembre 2026, les 34 références sélectionnées ont été comparées aux codes des pages Twilio. La fiche 30020 indique son code dans le corps de la page. Certaines pages indexées peuvent être anciennes. Recontrôler chaque URL au moment de l’ingestion.

Le fichier [sources.csv](../../data/sources.csv) répertorie les adresses des fiches. Il ne contient ni le texte des pages ni des passages indexés. Exécuter `python3.12 scripts/check_catalog.py` pour vérifier hors ligne les identifiants, catégories et références du jeu de questions. Ce contrôle ne teste pas la disponibilité des sites distants.

## Instantané de référence

L’[essai d’indexation](../testing/M2.md) a traité 34 articles et 102 sections. Les 239 passages du découpage retenu couvrent le volume visé. Le collecteur stocke les textes dans le cache local. Le dépôt contient le catalogue, les scripts et les [mesures avec empreinte](../benchmarks/m2.json). L’empreinte permet de détecter un changement de corpus. Pour rejouer exactement les mêmes textes après une modification du site, conserver le volume de cache de l’exécution d’origine.

## Distribution de la démonstration M8

Le profil de production fournit séparément l’[instantané normalisé des fiches Twilio](../../deployment/twilio.json) pour figer les sources de la démonstration. Chaque fiche conserve son code, ses sections et son URL. L’empreinte des documents correspond à M2. Les textes provenant du dictionnaire Twilio sont en anglais. Leur date de collecte figure dans le fichier. Cet instantané ne suit pas automatiquement les modifications du site. La collecte de développement et ses caches restent indépendants.

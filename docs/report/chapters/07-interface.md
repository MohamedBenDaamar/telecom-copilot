# 7. Vérifier le conseil dans la fiche Twilio

SMS-13 demande la signification de 30003 et de 30007 ainsi que le premier contrôle à réaliser pour chaque erreur. Sur la pile de production isolée, le navigateur a reçu une réponse technique accompagnée de cinq citations distinctes.

![Réponse et sources dans Chromium](../../benchmarks/deployment-en/branded/first.png)
Figure 1. Comparaison SMS-13 du 26 décembre 2026. Le volet de droite permet de lire les passages.

## Des citations que le technicien peut ouvrir

Pour 30003, C1 décrit le téléphone indisponible et C4 conseille de vérifier l’alimentation et le signal. Pour 30007, C3 décrit le filtrage et C5 demande de vérifier les règles de messagerie. C2 apporte une cause possible pour 30003.

Le test ouvre chaque citation, compare le texte à celui de Qdrant et vérifie l’adresse Twilio. Le pourcentage affiché exprime la pertinence que BGE attribue au passage. Il ne représente ni la probabilité d’une cause ni la justesse du diagnostic. La lecture de la source reste nécessaire.

> Capture, réponse et extraits, docs/benchmarks/deployment-en/branded/first.png et first.json. Vérification dans Chromium, tests/release_check.cjs.

# 7.1. Une comparaison sensible à la formulation

Deux phrases en anglais demandent le sens des mêmes codes et les premiers contrôles. Le bouton « Compare two codes » envoie la première. Le cas SMS-13 précise que deux envois ont échoué et demande les vérifications pour chacun.

## Résultats avant le changement de nom

| Parcours | Citations | Observation |
| --- | ---: | --- |
| Application isolée, bouton de comparaison | 4 | Réponse complète en 65,07 s. |
| Production isolée, même bouton | 0 | Deux abstentions sur deux essais malgré cinq passages à chaque fois. |
| Production isolée, SMS-13 | 5 | Premier texte à 62,11 s. Fin du tour à 62,14 s. |

La série de production a utilisé une collection reconstruite dans un volume distinct. Le même bouton a fonctionné sur l’installation applicative précédente. Les essais ne permettent pas d’attribuer l’écart à une seule cause. Les deux abstentions de production portent le motif interne « empty_generation ».

## Temps d’attente et portée du résultat

Pour SMS-13, la réponse complète arrive presque en même temps que le premier texte, car la vérification précède la publication. Les 62,14 secondes décrivent ce tour précis. Elles ne constituent ni une moyenne ni une garantie de service. Le repère de 800 ms pour le premier contenu visible reste hors d’atteinte sur cet exemple.

Les 27 questions anglaises mesurent le moteur seul. Leur durée médiane de 32,68 secondes exclut le trajet complet dans le navigateur. Une comparaison directe mélangerait des demandes et des mesures différentes.

> Résultats du bouton, docs/benchmarks/deployment-en/starter.json et application.html. Mesures Chromium, first.json. Médiane du moteur, bilan Checkpoint.

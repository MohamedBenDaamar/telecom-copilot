# 7. Vérifier le conseil dans la fiche Twilio

Le bouton « Compare two codes » demande la différence entre 30003 et 30007 et les contrôles à effectuer. Le moteur 287e16c a répondu en 36,46 s. Les cinq passages retenus étaient les mêmes, dans le même ordre, que lors de l’abstention sur d212350.

![Réponse et sources dans Chromium](../../benchmarks/multi-source/first.png)
Figure 1. Essai du 26 décembre 2026. La première phrase renvoie à deux fiches distinctes.

## Quatre citations pour trois phrases

C1 explique l’indisponibilité du téléphone et C2 le filtrage. C3 recommande de vérifier l’alimentation et le signal. C2 et C5 orientent le technicien vers les règles de messagerie. Le test a ouvert les quatre liens et comparé les extraits aux contenus de Qdrant.

Le motif du filtrage reste incertain. La réponse présente une infraction comme acquise alors que la fiche 30007 ne donne que des possibilités. Le pourcentage affiché indique la pertinence du passage estimée par BGE. Il ne confirme aucune cause.

> Capture et données dans docs/benchmarks/multi-source, fichiers first.png et first.json. Méthode et limites, docs/testing/Citations-multiples.md.

# 7.1. Une comparaison sensible à la formulation

Deux phrases en anglais demandent le sens des mêmes codes et les premiers contrôles. Le bouton « Compare two codes » propose la première. Le cas SMS-13 précise que deux envois ont échoué et demande les vérifications pour chacun.

## Résultats avant le changement de nom

| Parcours | Citations | Observation |
| --- | ---: | --- |
| Application isolée, bouton de comparaison | 4 | Réponse complète en 65,07 s. |
| Production isolée, même bouton | 0 | Deux abstentions sur deux essais malgré cinq passages à chaque fois. |
| Production isolée, SMS-13 | 5 | Premier texte à 62,11 s. Fin du tour à 62,14 s. |

Sur une collection reconstruite, le bouton a produit deux abstentions avec le motif interne « empty_generation ». Ces essais ne permettent pas d’isoler la cause.

## Nouvelle vérification du bouton

Sur d212350, le moteur refusait une phrase associant deux codes à une seule source. Le premier correctif 0d7ad54 a permis plusieurs références mais le modèle oubliait un sujet. Sur 287e16c, il rédige la phrase avant de choisir ses références. Les 95 tests ciblés ont réussi. Seule la question du bouton a été rejouée en direct.

## Temps d’attente et portée du résultat

Sur SMS-13, le premier texte contrôlé arrive presque à la fin du tour, bien au-delà du repère de 800 ms. Ce délai correspond à un seul essai.

La médiane de 32,68 s sur les 27 questions anglaises exclut le trajet dans le navigateur.

> Résultats du bouton, docs/benchmarks/deployment-en/starter.json et application.html. Mesures Chromium, first.json. Médiane du moteur, bilan Checkpoint.

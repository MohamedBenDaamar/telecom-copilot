# Questions générales et recherche Web

Le moteur de diagnostic conserve son corpus fermé. L’option de recherche externe est disponible sur le profil de démonstration du Mac et désactivée par défaut. Aucune clé payante n’est requise. Les mesures SMS n’activent jamais cette option.

## Activer le profil

Arrêter uniquement le processus du terminal de dialogue avec Ctrl+C. Depuis la racine du dépôt, avec Docker et les modèles locaux déjà préparés, lancer :

```bash
bash scripts/try_dialogue.sh --web
```

Attendre le message de démarrage du moteur, ouvrir [la conversation locale](http://127.0.0.1:13000/) puis actualiser la page. Sur une question que le plan classe hors périmètre, vérifier le texte avant de choisir « Chercher sur le Web ». Les moteurs sollicités par SearXNG reçoivent la question et peuvent la conserver. Éviter toute donnée personnelle. Les filtres de confidentialité ne reconnaissent pas tous les secrets.

Pour revenir à la version locale, interrompre le moteur avec Ctrl+C, lancer `bash scripts/try_dialogue.sh --web --stop` puis `bash scripts/try_dialogue.sh`. Les volumes sont conservés.

## Circulation des données

Le serveur compare la question au tour enregistré et contrôle que celui-ci est hors périmètre. Il refuse les demandes modifiées, les identifiants absents, les diagnostics et certaines entrées sensibles. Il envoie la question seule au service SearXNG sur le réseau Compose. Aucun port de recherche n’est publié. Les résultats HTTPS distincts sont limités à cinq extraits. Les pages cibles ne sont pas téléchargées.

Le moteur local propose une réponse et les numéros des extraits utilisés. Une seconde passe du même modèle contrôle les affirmations et leur adéquation temporelle. Cette vérification peut se tromper, notamment sur les dates relatives. Le serveur associe les renvois aux URL reçues. Si la synthèse est rejetée, l’interface conserve les liens disponibles. Une panne déclenche un message de service. La réponse externe est temporaire et ne rejoint ni l’index ni l’historique des diagnostics.

## Contrôles locaux du 25 décembre 2026

La configuration Compose a été validée avec et sans l’option. La suite Python a donné 265 réussites et trois tests facultatifs ignorés en 2,38 s, avec 92,50 % de couverture. Ruff, le formatage, mypy, TypeScript, la compilation Next.js et les interactions jsdom ont réussi. Le transport de recherche et les sorties du modèle ont été simulés. Le test d’interface vérifie l’absence de requête avant le clic puis l’affichage de la réponse et du lien.

La recette réseau reste à faire. Sur une question de météo, contrôler la ville, la date et la source. Pour un championnat indéterminé, ne pas conclure sans précision. Pour un itinéraire, ne pas présenter une réservation comme effectuée. Vérifier aussi qu’un diagnostic reste dans Twilio. La disponibilité des moteurs varie. Le profil facultatif utilise l’image courante de SearXNG, dont la version exacte reste à fixer après essai.

Documentation du fournisseur — [API de recherche](https://docs.searxng.org/dev/search_api.html) et [installation par conteneur](https://docs.searxng.org/admin/installation-docker.html).

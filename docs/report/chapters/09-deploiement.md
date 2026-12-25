# 9. Déploiement et reprise après interruption

## 9.1. Architecture livrée

La démonstration repose sur un Mac Apple Silicon de 16 Gio. Le navigateur accède à Next.js sur le port 3000 et à FastAPI sur le port 8000. PostgreSQL conserve les échanges et Qdrant les passages documentaires dans deux volumes persistants distincts. Un cinquième conteneur prépare l’index puis se termine.

La recherche et la génération d’une réponse nécessitent aussi un processus natif. L’API rejoint ce moteur via `host.docker.internal:18768`. Le moteur interroge l’index à travers le port local 16333, combine la recherche dense et BM25, puis utilise Qwen sur Metal. Les contrôles de citation et de support factuel précèdent la diffusion des fragments. Un processus enfant par requête permet l’arrêt d’une génération en cours.

Cette architecture impose deux conditions pour reproduire la démonstration. Le Mac doit pouvoir exécuter MLX et Docker Desktop doit permettre la communication entre l’hôte et les conteneurs. Les poids doivent être préparés sur la machine de destination. **Compose seul ne fournit pas un service de conversation autonome.** Les ports sont limités à la boucle locale. Un accès partagé sur Internet demanderait notamment une authentification et une protection des échanges.

## 9.2. Construire à partir des mêmes sources

La recette utilise une archive Git de la révision `1006eee`, sans configuration privée ni données générées localement. Le projet Compose de test disposait de volumes neufs. La préparation crée un mot de passe PostgreSQL propre à l’installation. Les images du frontend et du backend séparent les outils de construction des fichiers nécessaires à l’exécution. Les cinq services ont été contrôlés sous l’UID 10001.

Le fichier de production conserve les 34 fiches Twilio normalisées, leur provenance et la date de collecte. Le contrôle de l’empreinte documentaire empêche de mélanger deux éditions du corpus. Les 239 passages sont reconstruits avec le découpage retenu au chapitre 3. L’indexeur vérifie les identifiants et les contenus avant de publier l’alias. Le moteur du Mac reçoit le même texte et la même révision d’E5. Les questions de référence n’entrent pas dans cet index.

Docker affiche **278 Mo pour le backend**, sous le plafond de 350 Mo, et 258 Mo pour le frontend. Le conteneur ponctuel d’indexation occupe 514 Mo selon la même commande. Le modèle Qwen représente à lui seul 2 263 022 417 octets. Le fichier de poids E5 ajoute 118 308 185 octets. Ces 2,38 Go sont distincts des images. Le premier téléchargement exige donc plus d’espace que ne le suggère la taille de l’API.

## 9.3. Démarrage et usage des ressources

Les bases doivent répondre aux sondes avant le lancement des opérations qui en dépendent. L’API attend la fin réussie de l’indexation. Sa sonde de disponibilité vérifie PostgreSQL, Qdrant, le nom de la collection publiée, le nombre de points et la réponse du moteur natif. Celui-ci charge les modèles et les exerce avant d’ouvrir son port. Le frontend démarre lorsque le backend est prêt.

Sur l’installation de recette, l’API et la page d’accueil répondaient **85,280 s** après le lancement de la construction. Les quatre services permanents étaient sains après **90,796 s**. L’indexation proprement dite a pris environ 2,78 s. La préparation du moteur avait déjà eu lieu. Docker disposait de couches en cache et les poids Qwen étaient présents sur le Mac. La durée d’une installation incluant tous les téléchargements reste inconnue.

Deux lectures des compteurs Docker donnent environ 198 Mio au repos et 222 Mio pendant la génération pour les quatre conteneurs permanents réunis. L’essentiel du calcul du modèle se déroule hors de Docker. Pendant le court échantillonnage, le processus enfant a atteint environ 419 Mio de mémoire résidente observée. La mémoire utilisée par Metal et le pic de toute la requête restent à mesurer séparément.

## 9.4. Vérifier une consultation et son interruption

Le navigateur a demandé la différence entre les erreurs 30003 et 30007. La réponse distingue l’indisponibilité du téléphone et le filtrage du message. Pour chaque code, la description et un passage de dépannage sont accessibles. Le test a comparé les quatre extraits, leurs liens et leur contenu enregistré avec les sources. La conversation a été restaurée après actualisation.

Le premier fragment brut est apparu environ 1,43 s après le début de la génération. Le premier fragment visible est arrivé 15,79 s après l’envoi et la réponse complète après **15,80 s**. La recherche, le chargement et la vérification contribuent à ce délai. La progression informe le technicien pendant l’attente. La cible de 800 ms demeure hors d’atteinte sur cet essai.

Lors de la deuxième question, le clic sur Arrêter a provoqué une déconnexion puis la terminaison du processus enfant, observée après **172 ms**. Le tour interrompu n’a laissé aucune réponse partielle. Une question sur la météo, posée dans une nouvelle session, a conduit à une abstention sans citation malgré cinq passages retrouvés.

## 9.5. Persistance et dépendance externe

Après redémarrage des quatre services permanents, les réponses HTTP étaient disponibles en 1,736 s et les sondes Docker étaient saines en 6,184 s. Les empreintes des deux historiques et des 239 passages étaient identiques avant toute nouvelle indexation. Le contrôle a donné le même résultat après remplacement des deux conteneurs de stockage, puis après une seconde ingestion.

L’arrêt du moteur natif a permis de distinguer la vie du processus de la disponibilité du service. L’API a continué à répondre 200 sur `/health`, tandis que `/ready` a renvoyé 503 en désignant le moteur indisponible. Une demande de conversation a reçu une erreur 500 générique. La relance hors ligne du moteur a rétabli le service.

La [recette et les journaux](../../testing/M8.md) documentent les versions, les mesures et le protocole de reproduction. Les critères M8-01 et M8-02 sont satisfaits pour le déploiement hybride local. Les références humaines et la qualité de génération restent à évaluer dans M4. Kubernetes demeure une extension optionnelle.

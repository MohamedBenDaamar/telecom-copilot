# Audit du dialogue SMS · 25 décembre 2026

**Conclusion.** Un utilisateur peut demander la définition d’un code couvert et recevoir un refus avant même que le modèle soit chargé. Le navigateur présente ce refus comme un manque de preuves. L’interface de consultation masque aussi 30 des 34 fiches.

## Ce qui a été mesuré

Sur le contenu de `27f8ab5`, lancer `python -m scripts.audit_dialogue` depuis la racine. Le [relevé](../benchmarks/audit-dialogue.json) isole la fonction `relevant` et confirme l’absence de tentative de génération dans `answer_trace` quand cette fonction refuse. Pour chaque code disponible, le test fournit directement la description correspondante dans la [copie Twilio](../../deployment/twilio.json). Pour les demandes sans code reconnu, il fournit la description du filtrage. Les résultats ne mesurent ni le classement Qdrant ni la qualité de Qwen.

| Forme du message pour chaque code | Autorisations de génération sur 34 |
|---|---:|
| Numéro seul | 34 |
| Que signifie le code … ? | 34 |
| C'est quoi … ? | 0 |
| Explique … | 0 |
| Définition de … | 0 |
| Comment interpréter … ? | 0 |
| What does … mean? | 0 |

Ces 238 combinaisons constituent un test de sensibilité à la formulation. Elles ne représentent pas une distribution de questions réelles. Le succès des quatre suggestions reste une preuve spécifique à ces formulations.

## Points prioritaires

1. **Code manquant dans une comparaison.** Dans « Que signifie le code 30003 et le code 444 ? », seul 30003 est extrait. Dans « Mon SMS est bloqué avec le code 444 », le mot « bloqué » suffit à autoriser une proposition si un passage sur le filtrage est présenté. Le contrôle final pourrait donc omettre un code demandé. Ce test établit le risque sans prétendre avoir observé une réponse inventée. Identifier les codes demandés avant la recherche et expliciter tout code absent. Éviter de confondre une durée, un volume ou un numéro de téléphone avec un code.
2. **Périmètre local.** Le motif `3[0-9]{4}` dans [generation.py](../../app/generation.py) décrit les fiches retenues. Le [dictionnaire officiel](https://www.twilio.com/docs/api/errors) présente plusieurs familles, dont [21610](https://www.twilio.com/docs/api/errors/21610) pour la messagerie. Pour 444 et 30000, annoncer l’absence dans la sélection locale sans conclure à une inexistence chez Twilio. Le format du champ de filtre est distinct du texte libre.
3. **Refus indistincts.** Le [moteur](../../scripts/chat_worker.py) encode le message et interroge les index avant de tester sa pertinence. Le [validateur](../../app/schemas/chat.py) impose la même phrase à toute abstention et le [client](../../frontend/app/use-chat.ts) ne conserve pas le motif dans le résultat du flux. Un conflit de filtre, un code absent, une aide sur le produit et un échec de vérification factuelle appellent des réponses différentes. La mention « Preuves insuffisantes » doit rester réservée aux échecs de justification.
4. **Consultation du corpus.** La [page](../../frontend/app/page.tsx) appelle le point d’accès des quatre exemples de démarrage. Le [test navigateur](../../tests/browser_smoke.cjs) exigeait précisément quatre fiches. Séparer les quatre suggestions du catalogue consultable, rattacher chaque définition à sa source et tester les 34 entrées, le filtrage et l’état vide.
5. **Mémoire de dialogue.** L’identifiant de session sert à restaurer les tours. Aucun tour antérieur n’accompagne le message dans la requête d’inférence. « Et pour celui-là ? » ne comporte donc aucun référent exploitable. En cas d’ambiguïté, demander le code au lieu de deviner.
6. **Limites des mesures.** Les refus rapides observés ne permettent pas de déduire la vitesse du modèle. Le score affiché mesure le rang fusionné des passages. Il ne constitue pas une probabilité de réponse correcte. Le délai de 800 ms et les critères de M4 restent à vérifier séparément.

## Recette attendue

- « whats ur name ? » doit décrire TelecomCopilot et son périmètre, sans citation technique fictive.
- « is there the code 444 » doit expliquer le format de la sélection locale, puis demander le code du journal sans donnée personnelle.
- « L'erreur 30000 que ssignifie ? » doit exprimer l’absence de définition locale et proposer une piste de consultation.
- « quelle sont les erreur et leur difnision? » et sa version corrigée doivent donner accès aux définitions, avec des sources et la possibilité de choisir une fiche.
- Les demandes de diagnostic doivent conserver les contrôles de pertinence, de couverture, de citation et de support factuel. Les demandes hors domaine doivent rester sans diagnostic.

## Analyse de bout en bout

### 1. Formulations et sélection des preuves · priorité haute

Le [second relevé](../benchmarks/audit-dialogue-replay.json) couvre 46 demandes exploratoires et les 30 questions du projet. Le [script de rejeu](../../scripts/audit_dialogue_replay.py) utilise les 239 passages, E5 sur CPU, BM25 et le sélecteur de production. Une recherche cosinus exhaustive remplace Qdrant. Il n’y a ni nouvelle génération ni mesure de latence. Les colonnes `ranked` et `prompted` donnent les codes des passages retenus avant et après filtrage. Un tableau vide dans `prompted` indique que la génération ne démarrerait pas. Le nombre de résultats lexicaux est mesuré séparément, avant tout filtre.

| Demande | Observation | Conséquence |
|---|---|---|
| Quelles sont les causes de 30003 ? | Les cinq passages portent le bon code. Le filtre refuse. | L’accès aux causes dépend du vocabulaire. |
| Le compte est suspendu, que faire ? | 30002 arrive aux deux premiers rangs. Le filtre refuse. | « compte suspendu » et « compte est suspendu » sont traités différemment. |
| Mon message est trop long | 30044 arrive en tête. Le filtre refuse. | Une bonne correspondance ne déclenche même pas une clarification sur le type de compte. |
| L’expéditeur doit-il être enregistré ? | 30018 arrive en tête. Le filtre refuse. | Il manque un dialogue sur le pays et le type d’expéditeur. |
| Comparer 30003 et 21610 | Seul 30003 est identifié. Les cinq passages viennent de cette fiche. | Une moitié de la question peut disparaître avant le contrôle de complétude. |
| Comment vérifier l’envoi de 30003 SMS ? | La quantité devient un code. Le filtre autorise la génération. | Une demande de volume risque de devenir un diagnostic sans rapport. |
| Que signifie 30003 et 30000 ? | Les passages disponibles portent uniquement 30003. Tout est refusé. | Le système ne sait pas séparer la partie documentée de la partie inconnue. |
| Mon SMS est bloqué avec le code 444 | Le premier résultat est 30006. Cinq passages sont transmis sans reconnaître 444. | La génération pourrait proposer une explication pour un code que le corpus ne couvre pas. |
| Quel temps fait-il à Tunis ? | Des passages sont classés mais le filtre refuse. | Ce refus de diagnostic reste souhaitable. |

Sur les 46 formulations exploratoires, 12 passent le filtre. Ce total mêle cas légitimes, demandes hors périmètre et ambiguïtés intentionnelles. Il ne constitue ni un taux de bonnes réponses ni une mesure de satisfaction.

Un second contrôle fournit directement les deux descriptions pour toutes les paires distinctes de codes. Les 561 paires sont testées avec six formulations, soit 3 366 décisions. La question longue de démonstration passe 561 fois. Sa variante « Quelle différence entre … et … ? » et la forme « … vs … » échouent chacune 561 fois. « Comparer », « Compare » et « Comment distinguer » passent chacun 561 fois. Le terme « différence » est reconnu par [la sélection des sections](../../app/retrieval/hybrid.py) et le contrôle des comparaisons, mais ne suffit pas au filtre initial. Le mot « vérifier » dans la suggestion masque cette incohérence.

### 2. Fonctionnement conversationnel · priorité haute

- Le moteur charge un modèle Qwen3-4B Instruct quantifié existant. Le dépôt documente une indexation et une génération guidée par les sources. Aucune étape d’entraînement métier de Qwen n’apparaît dans ce parcours. Les quatre suggestions alimentent le champ de saisie. Elles ne correspondent pas à quatre réponses préenregistrées.
- Le [générateur](../../app/generation.py) demande des affirmations structurées en français. Le même modèle vérifie le soutien des phrases et la complétude de certaines comparaisons. La validation sémantique ne constitue donc pas une évaluation indépendante. Une consigne de réponse en français, une détection de langue phrase par phrase et plusieurs corrections de tournure coexistent. Elles n’assurent ni le respect du registre ni l’acceptation des requêtes en anglais.
- L’assistant ne dispose ni d’un outil de consultation des journaux d’un compte Twilio, ni d’un service d’envoi, ni d’une recherche web en direct. « Peux-tu vérifier le statut réel de mon SMS 30007 ? » passe pourtant le filtre. Il convient de distinguer ce que la documentation permet d’expliquer de ce qui exigerait un accès au compte. Aucun accès supplémentaire n’est requis pour cet audit.
- Le [contrat de réponse](../../app/schemas/chat.py) ne prévoit que réponse citée ou abstention fixe. Le client refuse même une réponse sans citation si elle n’est pas classée comme abstention. Il n’existe pas de représentation pour une présentation, une clarification, un inventaire ou une réponse partielle. Le statut d’une demande d’aide ne doit pas servir de dérogation à la justification des diagnostics.
- Le texte précédent n’est jamais envoyé au modèle. Trois relances courtes du relevé échouent. Une conversation restaurée à l’écran n’apporte donc aucun contexte à l’inférence. Pour une suite ambiguë, un comportement utile consisterait à reconnaître les options précédentes et à laisser le technicien préciser sa cible.

### 3. Filtres, catalogue et documents · priorité haute

Le [moteur](../../scripts/chat_worker.py) renvoie une liste vide sans recherche par code si le filtre impose 30003 à une demande sur 30007 ou si deux codes sont demandés avec un seul passage autorisé. Une catégorie contradictoire peut aussi exclure tous les résultats. Le filtre 30007 ne donne aucun référent au texte « Que signifie ce code ? ». Même avec une preuve 30007 fournie séparément, le filtre de pertinence échoue. Les quatre contrôles de filtre ont été réalisés avec la branche vectorielle neutralisée. Ils établissent le comportement de sélection et ne mesurent pas le rappel vectoriel.

Le [manifeste](../../data/sources.csv) et la [copie de production](../../deployment/twilio.json) concordent. La sélection couvre six catégories, mais la présentation « SMS sortants » mérite des nuances. La fiche 30017 décrit une congestion MMS, les fiches [30038](https://www.twilio.com/docs/api/errors/30038) et 30039 concernent la réception. [30010](https://www.twilio.com/docs/api/errors/30010) est obsolète. Les fiches 30025 et 30026 décrivent des seuils de consommation, 30045 un avertissement. Tous les résultats ne représentent donc pas une cause d’échec d’un SMS sortant. Le catalogue devrait différencier périmètre, sens du trafic, avertissement et erreur, et signaler les codes obsolètes.

Les contraintes de taille sont dispersées. Le [contrôle de disponibilité](../../app/storage.py) impose 239 passages en production. Le [script de déploiement](../../scripts/production.py) fixe la taille, l’empreinte et la collection. Ces contrôles protègent la reproductibilité. Tout élargissement demandera de versionner ces valeurs ensemble. Passer de quatre fiches visibles aux 34 existantes ne nécessite pas d’élargir le corpus.

### 4. Génération et évaluation · priorité haute

Le rejeu reproduit toutes les lignes du [relevé de sélection](../benchmarks/m4-chat-retrieval.json). Les 27 questions métier candidates passent le filtre et les trois contrôles sont refusés. Pourtant, les extraits attendus restent tous intacts pour 24 questions avant réduction et 17 après. Un raccourcissement peut suffire au sens, mais les cas SMS-09 et SMS-16 perdent une action précise. Les passages exacts ne constituent pas une mesure de justesse sémantique.

Dans la [campagne historique B](../benchmarks/m4_confirm_B.json), les 27 demandes métier ont atteint Qwen. Six des neuf abstentions concernent une affirmation insuffisamment étayée. Les trois autres motifs sont une première vérification absente, une comparaison incomplète et un code sans preuve. La [revue technique](M4-evaluation.md) qualifie huit réponses de complètes, huit de partielles et deux d’à corriger. Ces observations historiques n’évaluent pas la version actuelle du modèle en production. Les 12 réussites de démonstration couvrent quatre formulations répétées trois fois. La réponse 30007 ne prouve pas le filtrage d’un envoi particulier.

Les [tests du navigateur](../../tests/browser_sources.cjs) rejouent des événements archivés. Les contrôles restent utiles pour l’interface, mais aucun succès de la CI ne garantit que le modèle répond à une formulation nouvelle. Les critères M4 restent ouverts. Aucun changement de verdict humain, aucun nouveau score Ragas.

### 5. Délai, disponibilité et historique · priorité moyenne

- Chaque message entraîne un sous-processus, la préparation de l’encodeur, la lecture des points Qdrant et la reconstruction de BM25. Si la pertinence est acceptée, le processus charge aussi Qwen. Le traitement peut demander plusieurs générations successives et des vérifications par phrase. Le flux SSE donne des étapes de progression, puis transmet le texte validé en une rafale. Dans l’exemple signalé, seuls 50 ms séparent le premier fragment visible (32,86 s) de la fin (32,91 s). Aucun chronométrage nouveau ne répartit ces coûts.
- Le dernier groupe correspondant du journal local comporte quatre refus de pertinence successifs avec 5, 5, 0 et 5 passages, sans phase de chargement. Les textes ne figurent pas dans ce journal. La correspondance avec les quatre demandes est cohérente avec le rejeu et ne repose pas sur un rapprochement par identifiant. Aucun identifiant ni journal privé n’est joint.
- En développement, [Compose](../../docker-compose.yml) ne renseigne pas `CHAT_COLLECTION`. La sonde peut alors confirmer les deux bases sans tester le moteur natif ni le contenu de l’index. L’état affiché provient du chargement de la page. Une panne ultérieure peut donc laisser une indication périmée jusqu’au prochain chargement. La production active des contrôles supplémentaires.
- La moyenne affichée est une normalisation des rangs des passages cités. La précision avec deux décimales peut suggérer une confiance excessive malgré l’explication dans le volet Sources. Un score élevé peut accompagner une réponse incomplète.
- [PostgreSQL](../../app/repositories/history.py) conserve les questions, les réponses et les preuves. Le navigateur garde les identifiants et jusqu’à 90 caractères du premier message de chaque session. Le rappel de confidentialité ne masque pas les informations saisies. La restauration dépend du navigateur. Les filtres de la requête enregistrée ne sont pas réappliqués à la sélection d’une ancienne conversation. Aucun effacement ou délai de conservation par conversation n’apparaît dans le parcours inspecté. Maintenir l’usage local sur machine de confiance.

## Décisions proposées, sans mise en œuvre

1. Distinguer intention, objets demandés et ambiguïtés avant de choisir entre présentation, consultation, clarification, diagnostic documenté ou limite de capacité. Mesurer les cas mêlant codes valides, inconnus et quantités. Ne pas écrire une réponse spéciale par exemple.
2. Donner au dialogue un contexte limité et vérifiable, avec clarification si plusieurs codes ou sujets restent possibles. Éviter toute action externe implicite.
3. Rendre le catalogue complet consultable par catégorie, avec définitions et liens d’origine. Expliquer les filtres incompatibles et conserver les conditions pertinentes dans les extraits.
4. Refaire une recette indépendante sur des formulations inédites, y compris fautes, autres langues, relances et cas adverses. Comparer séparément orientation, rappel, réponse complète, abstention justifiée et délai visible. Maintenir les contrôles factuels.
5. Mesurer la part du démarrage, du classement, de la génération et de la validation avant toute optimisation. Vérifier l’arrêt, la concurrence et la fraîcheur des statuts.

Pour reproduire le relevé, utiliser l’environnement natif du projet avec les fichiers E5 en cache dans `data/cache`. Lancer `python -m scripts.audit_dialogue_replay` et comparer la sortie au JSON archivé. `python -m scripts.eval_recorded` reproduit la revue historique. Le contrôle de disponibilité de Metal a échoué dans l’environnement d’audit. Aucune nouvelle réponse de Qwen n’est revendiquée.

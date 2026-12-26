# Diagnostic SMS par validation sémantique

Le point d’entrée du diagnostic est `scripts.chat_worker.infer`. Les modèles locaux MLX et CPU suivent le même parcours. Les données de référence et les verdicts des évaluateurs restent hors du moteur de conversation.

## Du message à la réponse

1. Le modèle reçoit la demande après masquage des données sensibles. Il choisit une opération, propose une requête de recherche et peut indiquer une référence à un échange précédent ou des quantités. Les filtres de catégorie et les quantités proposés doivent s’appuyer sur des fragments présents dans le message. Le serveur vérifie les identifiants, le périmètre du catalogue, la pagination et les filtres demandés.
2. Le moteur combine les résultats de la recherche vectorielle et de BM25, puis BGE classe les candidats. Pour une comparaison, BGE évalue les passages de chaque document séparément à partir de la question et du titre de la fiche. Les scores des passages déterminent l’ordre des sections dans chaque document. Le moteur répartit les places entre les codes en alternant les documents. Il privilégie le début de chaque section lorsqu’il figure parmi les candidats, puis complète la sélection par ordre de pertinence. Aucun intitulé de section ne déclenche un traitement particulier. Le classement BGE et les passages finalement sélectionnés sont enregistrés séparément. La reformulation anglaise du modèle sert uniquement à la recherche. Le module langdetect détermine la langue à partir du message original masqué. Si la détection échoue, le modèle répond en anglais. Les consignes de rédaction et les exemples de l’interface sont en anglais. Les messages d’abstention sont disponibles en anglais et en français.
3. Le modèle reçoit tous les passages sélectionnés. Quand une fin de phrase tronquée est répétée dans le passage voisin, le moteur évite de présenter deux fois ce fragment. Le passage d’origine reste consultable. Chaque affirmation doit indiquer un passage précis. Le code vérifie le format, la présence des sources et la concordance des identifiants. Une citation inconnue entraîne le rejet de la proposition.
4. Le modèle juge le sens de chaque affirmation à partir des seules sources citées. Si une affirmation échoue, le système la retire avec les citations devenues inutiles. Le modèle évalue ensuite la réponse restante dans son ensemble, même quand toutes les affirmations ont passé le premier contrôle. Il compare la question et la réponse aux extraits récupérés pour borner son appréciation aux éléments demandés et documentés. Une information présente uniquement dans les extraits ne compte pas comme une réponse. Seul un verdict `COMPLETE` non tronqué autorise la publication.
5. Le serveur exige une validation explicite et complète. Il autorise au plus une nouvelle proposition après un échec de validation. Quand il manque un sujet, la nouvelle tentative reçoit la liste des codes manquants et uniquement les affirmations déjà justifiées du brouillon. Tous les contrôles sont répétés. Les réponses sans preuve exploitable restent des abstentions. L’API contrôle les liens entre citations, classement et corpus avant publication. Les brouillons de diagnostic ne sont pas diffusés.

La clarification et l’aide utilisent uniquement les informations du service et la langue demandée. Elles n’ont pas accès au texte de l’incident pour proposer un dépannage.

## Interprétation des mesures

Le nombre de réponses mesure la couverture. Un jugement positif du modèle ne garantit ni la justesse technique ni la qualité du français. La même famille de modèles rédige et contrôle les phrases. Une erreur de compréhension, un extrait tronqué ou une mauvaise sélection peuvent produire une réponse incorrecte ou une abstention injustifiée. Une revue humaine doit comparer la réponse, la question et les passages cités.

Les scripts `scripts/m4_legacy.py`, `scripts/legacy_chat.py` et `scripts/legacy_ranking.py` isolent les anciennes expériences M4. Les tests de ces expériences conservent leur comportement historique. Le worker ne les importe pas. Les campagnes historiques et leurs mesures Ragas restent inchangées.

## Comparaison linguistique

Le jeu [SMS en anglais](../../data/benchmark_sms_revised_en.json) reprend les 27 cas du [jeu en français](../../data/benchmark_sms_revised.json). Chaque paire conserve l’identifiant, les codes présents ou absents dans la question, les sources et les extraits. Les références traduites restent en attente de revue humaine.

Pour chaque cas, envoyer uniquement la question au worker, avec un historique vide et `top_k=5`. Comparer les statuts et les passages par identifiant, puis évaluer chaque réponse séparément. La langue des questions et celle des consignes de génération changent entre les deux séries. Cette comparaison ne permet donc pas de mesurer séparément leur effet.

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
3. **Refus indistincts.** Le [moteur](../../scripts/chat_worker.py) encode le message et interroge les index avant de tester sa pertinence. Le [validateur](../../app/chat_models.py) impose la même phrase à toute abstention et le [client](../../frontend/app/use-chat.ts) ne conserve pas le motif dans le résultat du flux. Un conflit de filtre, un code absent, une aide sur le produit et un échec de vérification factuelle appellent des réponses différentes. La mention « Preuves insuffisantes » doit rester réservée aux échecs de justification.
4. **Consultation du corpus.** La [page](../../frontend/app/page.tsx) appelle le point d’accès des quatre exemples de démarrage. Le [test navigateur](../../tests/browser_smoke.cjs) exigeait précisément quatre fiches. Séparer les quatre suggestions du catalogue consultable, rattacher chaque définition à sa source et tester les 34 entrées, le filtrage et l’état vide.
5. **Mémoire de dialogue.** L’identifiant de session sert à restaurer les tours. Aucun tour antérieur n’accompagne le message dans la requête d’inférence. « Et pour celui-là ? » ne comporte donc aucun référent exploitable. En cas d’ambiguïté, demander le code au lieu de deviner.
6. **Limites des mesures.** Les refus rapides observés ne permettent pas de déduire la vitesse du modèle. Le score affiché mesure le rang fusionné des passages. Il ne constitue pas une probabilité de réponse correcte. Le délai de 800 ms et les critères de M4 restent à vérifier séparément.

## Recette attendue

- « whats ur name ? » doit décrire TelecomCopilot et son périmètre, sans citation technique fictive.
- « is there the code 444 » doit expliquer le format de la sélection locale, puis demander le code du journal sans donnée personnelle.
- « L'erreur 30000 que ssignifie ? » doit exprimer l’absence de définition locale et proposer une piste de consultation.
- « quelle sont les erreur et leur difnision? » et sa version corrigée doivent donner accès aux définitions, avec des sources et la possibilité de choisir une fiche.
- Les demandes de diagnostic doivent conserver les contrôles de pertinence, de couverture, de citation et de support factuel. Les demandes hors domaine doivent rester sans diagnostic.

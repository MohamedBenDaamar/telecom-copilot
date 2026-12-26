# twilioCopilot · Discours court

Mohamed BEN DAAMAR · Environ deux minutes · Un passage par diapositive

## 01 · Le point de départ

Bonjour, je suis Mohamed Ben Daamar. Quand un client dit que son SMS n’est pas arrivé, que faut-il vérifier en premier ? C’est la question qui m’a donné l’idée de twilioCopilot.

## 02 · Deux SMS, deux pistes

Avec le code 30003, je vérifie si le téléphone est allumé et capte le réseau. Avec le code 30007, le message a été filtré. Je vérifie donc les règles de messagerie.

## 03 · La recherche documentaire

J’ai découpé 34 fiches Twilio en 239 passages. L’assistant recherche à la fois les mots exacts et le sens de la question. Le modèle Qwen rédige ensuite une réponse avec ses sources.

## 04 · Le classement

Lors des premiers essais, le moteur trouvait parfois la bonne fiche pour un code et oubliait l’autre. Le moteur répartit désormais les passages entre les codes à comparer.

## 05 · La relecture

La relecture a signalé quatre cas. Deux réponses avaient été bloquées malgré les preuves disponibles. Pour les deux autres, il manquait des passages utiles.

## 06 · Les résultats

Sur 27 questions, le moteur a fourni 26 réponses techniques. La fidélité aux sources reste sous l’objectif fixé. Il faut donc encore vérifier les réponses.

## 07 · Les citations

Ici, une même phrase cite les deux fiches. Le technicien peut ouvrir chacune d’elles. Pour 30007, le filtrage est certain, mais sa cause exacte reste inconnue.

## 08 · Le temps d’attente

Sur cet exemple, le premier texte est apparu après 36 secondes. Réduire ce délai reste une priorité.

## 09 · Le déploiement

L’application fonctionne avec Docker et le modèle tourne sur mon Mac. Après un redémarrage, j’ai retrouvé la conversation testée et toutes ses citations.

## 10 · La démonstration

Pour conclure, twilioCopilot guide les premières vérifications du technicien. Je vais maintenant vous montrer comment passer du code d’erreur au passage qui justifie le conseil.

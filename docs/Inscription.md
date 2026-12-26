# Inscription au projet fédérateur de 3e année, Polytec

## Intitulé du sujet

twilioCopilot : assistant de diagnostic des échecs de livraison de SMS Twilio par recherche documentaire et génération augmentée (RAG)

## Description succincte du projet

Lorsqu’un SMS échoue, le support doit interpréter le code Twilio et retrouver les vérifications adaptées. twilioCopilot permet de poser une question ou de comparer deux erreurs en langage naturel. L’application propose une explication et des contrôles à effectuer, avec les extraits et les liens vers les fiches officielles. Elle peut s’abstenir si elle ne parvient pas à justifier sa réponse.

## Problématique à résoudre

Comment aider un technicien à identifier les premières vérifications utiles à partir d’un symptôme ou d’un code Twilio, sans confondre une cause possible avec un diagnostic confirmé, et lui permettre de vérifier chaque conseil dans la documentation ?

## Approche technique envisagée / Modèles utilisés

Le système combine une recherche sémantique avec multilingual-E5-small et une recherche lexicale BM25. Il fusionne les classements par RRF, puis utilise BGE-reranker-base pour sélectionner les passages utiles. Qwen3-4B Instruct s’exécute en local avec MLX pour formuler et vérifier les réponses. L’application associe Next.js, FastAPI, Qdrant et PostgreSQL. L’évaluation combine une relecture humaine et des mesures de fidélité avec Ragas.

## Dataset envisagé (nom et/ou lien)

Corpus documentaire SMS Twilio, extrait du dictionnaire officiel des erreurs et avertissements. L’instantané du 24 décembre 2026 comprend 34 fiches en anglais réparties en six catégories et découpées en 239 passages. Un jeu distinct de 27 questions sert à l’évaluation.

https://www.twilio.com/docs/api/errors.md

## Lien du dépôt GitHub / GitLab

https://github.com/MohamedBenDaamar/telecom-copilot

## État actuel du dépôt

Code déjà disponible

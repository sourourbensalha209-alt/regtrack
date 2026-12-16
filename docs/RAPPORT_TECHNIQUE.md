# Rapport technique — RegTrack

## Problématique et périmètre
Recherche réglementaire en français avec traçabilité et comparaison historique. Corpus : RGPD 2016, proposition AI Act 2021 et règlement AI Act 2024. Les propositions sont exclues des recherches ordinaires. Le statut « en vigueur » ne signifie pas que toutes les obligations sont déjà applicables.

## Conception
Les HTML EUR-Lex sont découpés selon les subdivisions ELI lorsque disponibles, sinon par en-têtes. Les métadonnées conservent CELEX, loi, version, date, statut, langue, article et position. Les chunks chevauchants sont indexés dans Qdrant par embeddings multilingues et BM25. La fusion hybride est suivie d'un cross-encoder et d'une déduplication par article. Le LLM reçoit des extraits numérotés ; une réponse sans citation valide est remplacée par une abstention. Le graphe LangGraph route vers recherche ou comparaison. MCP expose les outils via stdio ; le client optionnel relie le graphe au serveur. FastAPI sert une interface HTML existante enrichie, sans imposer une deuxième interface.

## Comparaison
Récupération paginée des chunks, vérification des positions, suppression du chevauchement, comparaison des unités textuelles par multiensemble et similarité de caractères normalisés. Le résumé génératif est distinct du diff. Les renumérotations sont prises en charge par un second numéro explicite, sans prétendre à un alignement juridique automatique.

## Protocole expérimental
100 questions proposées, avec loi, version, articles attendus et référence. Deux membres doivent relire indépendamment les annotations, résoudre les désaccords et figer le jeu avant les essais. Recall@k = proportion des articles attendus retrouvés ; Hit@k = au moins un attendu retrouvé ; MRR = moyenne de l'inverse du rang du premier attendu. Comparer les variantes sur le même jeu et la même collection. Pour le découpage et les embeddings, reconstruire une collection dédiée par configuration. Le juge LLM évalue fidélité et pertinence ; publier les effectifs et erreurs, et vérifier manuellement un échantillon. Ne pas assimiler validité syntaxique des citations à exactitude juridique.

## Résultats disponibles
Ingestion locale : 99 + 113 + 85 articles, 666 chunks. 15 tests locaux réussis. Aucun résultat de retrieval ou de génération nouveau n'a été mesuré ; compléter après exécution. Les anciens résultats sont conservés dans benchmark/historical.

## Limites et sécurité
Corpus non consolidé, annexes exclues, extraction HTML dépendante de la structure, absence de validation juridique, modèle externe et limites de débit. Les questions peuvent être transmises au fournisseur LLM : ne pas saisir de données personnelles sensibles. Démonstration locale uniquement. Clés dans .env exclues de Git. Le benchmark est à valider humainement ; Docker, CI et intégration MCP restent à tester.

## Résultats observés sur le poste Windows

Benchmark de recherche communiqué par l'utilisateur (100 questions, avant la dernière mise à jour) :

| Méthode | Hit@1 | Hit@3 | Hit@5 | MRR |
|---|---:|---:|---:|---:|
| Dense | 52 % | 75 % | 82 % | 0,642 |
| Sparse | 44 % | 69 % | 78 % | 0,575 |
| Hybride | 56 % | 80 % | 88 % | 0,692 |
| Hybride + reranking | 87 % | 98 % | 98 % | 0,92 |

Recall@5 final : 97,67 %. Ces scores mesurent la recherche, pas la justesse juridique des réponses. Les annotations restent à valider humainement. 20 tests automatisés ont réussi sur Windows après le premier correctif de latence. Une réponse RGPD art. 33 a été obtenue dans l'interface. Le gain de latence est qualitatif, non chronométré. L'évaluation de génération a été interrompue par Groq 429 : aucun score complet disponible. La nouvelle méthode conjointe doit être testée. Le test MCP réel et la compatibilité finale des dépendances restent à confirmer.

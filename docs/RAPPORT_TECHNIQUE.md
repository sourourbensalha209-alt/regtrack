# Rapport technique — RegTrack

Projet AI Engineering (ING-5-J-SDIA) · M. Nadjib Bendaoud  
Groupe : à renseigner.

## 1. Problématique et périmètre

Les textes réglementaires européens sont volumineux et structurés en articles. RegTrack permet de retrouver les passages pertinents, de générer une réponse sourcée et d'examiner les différences entre deux versions. Le corpus français comprend le RGPD (2016), la proposition AI Act (2021) et le règlement final AI Act (2024) : 297 articles, 666 chunks pour la configuration A. Les propositions sont exclues des recherches ordinaires. Le statut « en vigueur » ne signifie pas que toutes les obligations sont déjà applicables.

## 2. Conception et flux de données

Les HTML EUR-Lex sont découpés selon les subdivisions ELI lorsque disponibles, sinon par en-têtes. Les métadonnées conservent CELEX, loi, version, date, statut, langue, article et position. Les chunks chevauchants sont indexés dans Qdrant par embeddings multilingues et BM25. La fusion hybride est suivie d'un cross-encoder et d'une déduplication par article.

Le LLM reçoit des extraits numérotés ; le système vérifie les références numériques et applique une abstention en l'absence de citation valide. LangGraph route vers la recherche ou la comparaison. FastAPI sert une interface HTML et le moteur de recherche est partagé avec le service MCP. Le client MCP offre un chemin optionnel pour les comparaisons LangGraph. Le serveur expose cinq outils pour l'accès réglementaire ; quatre sont couverts par la démonstration exécutée.

## 3. Comparaison historique

Récupération paginée des chunks, vérification des positions, suppression du chevauchement, comparaison des unités textuelles par multiensemble et similarité de caractères normalisés. Le résumé génératif est distinct du diff. Les renumérotations sont prises en charge par un second numéro explicite, sans prétendre à un alignement juridique automatique.

## 4. Protocole expérimental

Les 100 questions proposées comportent loi, version, articles attendus et référence. Deux membres devraient relire indépendamment les annotations, arbitrer les désaccords et figer le jeu ; cette validation humaine complète n'est pas attestée.

- Hit@k : proportion des questions pour lesquelles au moins un article attendu apparaît dans les k premiers résultats.
- Recall@k : moyenne de la proportion d'articles attendus retrouvés.
- MRR : moyenne de l'inverse du rang du premier article attendu, avec zéro en l'absence de résultat attendu.
- Temps moyen : mesures de recherche sur le poste Windows, chargement à froid inclus.

Les variantes sont comparées sur les mêmes 100 questions. Pour le découpage et les embeddings, des collections différentes évitent de mélanger les vecteurs incompatibles. A/B/C utilisent MiniLM multilingue ; D utilise E5-small avec les préfixes adaptés. Le reranking est employé dans les quatre cas.

La fidélité et la pertinence de la génération sont estimées par un juge LLM distinct du générateur. La méthode conjointe joint-v2 attribue les deux scores. L'exactitude des citations est mesurée par rapport aux étiquettes d'articles attendus. Il est nécessaire de publier les effectifs, d'examiner les cas d'échec et de valider manuellement les réponses.

## 5. Résultats observés

### 5.1 Comparaison des méthodes de récupération (100 questions)

| Méthode | Hit@1 | Hit@3 | Hit@5 | Recall@5 | MRR |
|---|---:|---:|---:|---:|---:|
| Dense | 52 % | 75 % | 82 % | 81,67 % | 0,6417 |
| Sparse | 44 % | 69 % | 78 % | 78,00 % | 0,5748 |
| Hybride | 56 % | 80 % | 88 % | 87,33 % | 0,6918 |
| Hybride + reranking | 87 % | 98 % | 98 % | 97,67 % | 0,9233 |

Sur le jeu évalué, la fusion améliore les résultats par rapport à chaque méthode seule. Le reranking améliore ensuite le Hit@1 de 31 points de pourcentage et le Recall@5 de environ 10,33 points.

### 5.2 Taille de découpage et modèle d'embedding (100 questions par cas)

| Cas | Embedding | Taille cible (car.) | Chunks | Hit@1 | Hit@3 | Hit@5 | Recall@5 | MRR | Temps moyen (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | MiniLM-L12-v2 | 1500 | 666 | 87 % | 98 % | 98 % | 97,67 % | 0,9233 | 6,485 |
| B | MiniLM-L12-v2 | 1000 | 1032 | 86 % | 95 % | 95 % | 95,00 % | 0,9050 | 5,374 |
| C | MiniLM-L12-v2 | 2000 | 522 | 89 % | 98 % | 98 % | 97,67 % | 0,9317 | 7,492 |
| D | multilingual-e5-small | 1500 | 666 | 86 % | 99 % | 99 % | 98,67 % | 0,9233 | 5,867 |

C classe le premier article attendu plus efficacement selon Hit@1 et MRR mais est plus lent ; D présente un meilleur Recall@5 et un temps moyen plus faible qu'A dans cet essai. D est une candidate à approfondir pour un RAG à cinq résultats. A reste la référence déployée dans l'application actuelle pour maintenir la cohérence des mesures de génération. L'écart de recall entre A et D est d'un point de pourcentage ; aucune significativité statistique ni supériorité générale n'est établie. Le choix futur devra être validé sur un jeu indépendant et sur la génération.

Les résultats détaillés et le tableau consolidé sont dans `benchmark/experiments/`. Le script `scripts/run_experiments.py` reproduit ces essais. Les corpus intermédiaires sont régénérables.

### 5.3 Génération : état au 16 décembre 2026

| Critère | Score | Effectif |
|---|---:|---:|
| Fidélité | 0,851 | 8 |
| Pertinence | 0,920 | 8 |
| Exactitude des citations | 0,938 | 8 |

Configuration A, générateur GPT-OSS-20B, juge GPT-OSS-120B, méthode joint-v2. Le lot de 10 a été interrompu par quota journalier Groq HTTP 429 après 8 évaluations complètes. Les mesures sont descriptives et ne doivent pas être généralisées aux 100 questions. Le lot de 5 terminé et celui de 10 partiel se recouvrent : ne pas les additionner ou moyenner. L'évaluation complète peut reprendre avec les checkpoints sans changer les modèles. Cette évaluation maison via un juge LLM externe n'est pas Ragas ni DeepEval.

### 5.4 Validation fonctionnelle

| Contrôle | Observation |
|---|---|
| Ingestion et indexation Qdrant | 297 articles, 666 points (A) |
| Pytest | 20 tests passés sous Windows (5,75 s au dernier contrôle communiqué) |
| GitHub Actions | 2 exécutions vertes observées sur f2cba8b et da753a5 |
| Dépendances | pip check sans conflit |
| Interface et API | Réponse sourcée RGPD art. 33 obtenue |
| Démonstration MCP | 4/4 : liste 0,01 s ; article 0,69 s ; recherche 10,32 s ; comparaison 5,36 s |
| Téléchargement officiel MCP | Non vérifié en direct |
| Docker intégral | Non vérifié |
| Génération sur 100 questions | Incomplète (quota du juge) |

## 6. Limites, sécurité et perspectives

Corpus historique non consolidé, annexes exclues, extraction HTML dépendante de la structure, absence de validation juridique, modèle externe et limites de débit. Les questions peuvent être transmises au fournisseur LLM : ne pas saisir de données personnelles sensibles. Démonstration locale uniquement ; clés dans .env exclues de Git.

Le benchmark requiert une relecture humaine. Les mêmes questions ayant servi à comparer les options, il est recommandé de réserver un jeu de validation indépendant. Le contrôle des citations n'est pas une preuve de fidélité sémantique. La comparaison lexicale a des limites face aux reformulations ; un mapping d'articles renumérotés pourrait être enrichi. La persistance de Qdrant doit être vérifiée après redémarrage. Les performances ne sont pas des garanties pour d'autres corpus ou matériels.

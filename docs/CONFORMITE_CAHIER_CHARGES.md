# Conformité aux modalités du projet AI Engineering

Enseignant : M. Nadjib Bendaoud. État établi d'après les modalités transmises par le professeur et les exécutions communiquées sur le poste Windows au 16 décembre 2026.

## Fonctionnalités obligatoires

| Exigence | Réalisation RegTrack | Preuve / emplacement | Statut |
|---|---|---|---|
| Gestion documentaire : RAG, métadonnées, citations et documentation | Corpus français EUR-Lex ; découpage par article ; dense + BM25 + cross-encoder ; citations et liens officiels | [ingest](../regtrack/ingest.py), [index](../regtrack/index.py), [search](../regtrack/search.py), [rag](../regtrack/rag.py), [README](../README.md) ; 297 articles et 666 points en référence | Intégré et testé |
| Tool Calling / MCP | Serveur FastMCP exposant cinq outils ; client MCP optionnel pour la comparaison LangGraph ; recherche via API locale | [serveur](../regtrack/mcp_server.py), [client](../regtrack/mcp_client.py), [démo](../scripts/mcp_client_demo.py) ; 4 appels de démonstration réussis sur 4 testés | Intégré ; téléchargement officiel non testé en direct |
| LangChain et/ou LangGraph | LangGraph : routage, réponse, comparaison et finalisation ; LangChain pour le RAG et l'accès aux modèles | [agent](../regtrack/agent.py), [rag](../regtrack/rag.py), [store](../regtrack/store.py) | Intégré et testé |
| Benchmarking : récupération | 100 questions ; méthodes dense, sparse, hybride et reranking ; quatre expériences de découpage/embeddings | [comparaison](../benchmark/experiments/comparison.md), [résultats A](../benchmark/experiments/A/results.json), [script](../scripts/run_experiments.py) ; meilleur Recall@5 observé : 98,67 % (D) | Exécuté ; annotations à confirmer humainement |
| Benchmarking : génération | Méthode conjointe joint-v2, juge LLM et exactitude des citations, checkpoint reprenable | [script](../regtrack/eval_generation.py), [résultat partiel](../benchmark/generation_results_partial_10.json) ; 8 questions évaluées : fidélité 85,1 %, pertinence 92 %, citations 93,8 % | Intégré, exécuté partiellement ; quota Groq |
| Interface web ou mobile | Interface HTML servie par FastAPI, question-réponse et comparaison des versions | [interface](../ui/index.html), [API](../regtrack/api.py) ; démonstration web observée | Intégré et testé localement |

Le fine-tuning et l'entraînement de petits modèles sont facultatifs selon le mail du professeur. RegTrack utilise des modèles préentraînés et ne déclare aucun entraînement réalisé. L'interface web satisfait le choix web ou mobile ; aucune application mobile supplémentaire n'est nécessaire. La grille repose sur les exigences du mail fourni, pas sur d'éventuelles exigences détaillées supplémentaires de la liste de projets jointe au mail.

## Livrables

| Livrable | État / action |
|---|---|
| Dépôt GitHub contenant du code documenté | Disponible : https://github.com/sourourbensalha209-alt/regtrack |
| Historique de commits | Historique conservé ; commits observés notamment f2cba8b, da753a5, 64256f6, 8eae724 et 352472b |
| Rapport technique | [Rapport Markdown](RAPPORT_TECHNIQUE.md) actualisé ; compléter les noms du groupe et produire la version finale de remise |
| Démonstration et présentation | Application locale opérationnelle ; préparer le support et répéter la démonstration |
| Diagrammes | [Conception](DIAGRAMMES_UML.md) ; complément documentaire, non imposé explicitement par le mail |

## Avant remise

- [ ] Compléter les noms des membres du groupe.
- [ ] Reprendre l'évaluation de génération au-delà des huit questions si le quota le permet ; sinon annoncer clairement la couverture réelle.
- [ ] Relire les annotations de référence et un échantillon des réponses générées.
- [ ] Relancer les contrôles qualité et vérifier la CI sur le dernier commit.
- [ ] Préparer et répéter une démonstration avec Qdrant et FastAPI actifs.
- [ ] Finaliser le rapport et le support de présentation.
- [ ] Vérifier que les fichiers locaux de secrets et les checkpoints ne sont pas publiés.

Le benchmark de récupération porte sur 100 questions. Le benchmark de génération demeure partiel à la date de cette grille ; il ne faut pas confondre les deux effectifs.

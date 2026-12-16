# RegTrack — Assistant réglementaire européen

Projet AI Engineering · M. Nadjib Bendaoud · Groupe : à renseigner.

RegTrack recherche des articles du RGPD et de l’AI Act, génère des réponses sourcées et compare la proposition de 2021 au règlement de 2024. Ce n’est pas un avis juridique. Le corpus est historique, non consolidé ; les dates d’application doivent être vérifiées.

## Démarrage Windows (PowerShell)

Dans le dossier extrait `regtrack` :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Renseigner une nouvelle clé Groq dans `.env`. Ne jamais la publier. Puis :

```powershell
docker compose up -d qdrant
python -m regtrack.ingest
python -m regtrack.index --recreate
python -m pytest -q
uvicorn regtrack.api:app --host 127.0.0.1 --port 8000
```

Ouvrir http://127.0.0.1:8000 ; documentation API : http://127.0.0.1:8000/docs. Le premier téléchargement des modèles nécessite Internet et peut prendre plusieurs minutes. `--recreate` supprime uniquement la collection configurée : utiliser une collection dédiée. Sans Docker, définir `QDRANT_PATH=qdrant_local` dans `.env` et ne pas lancer plusieurs processus simultanément.

## Architecture

```mermaid
flowchart TD
 UI[Interface HTML] --> API[FastAPI]
 API --> G[LangGraph: routage]
 G --> R[Recherche dense + BM25 + reranking]
 R --> Q[(Qdrant)]
 R --> L[Groq: réponse citée]
 G --> C[Comparaison des versions]
 C --> Q
 C --> L
 G -. option MCP .-> M[Serveur MCP stdio]
 M --> C
 M --> R
 M --> E[EUR-Lex]
 L --> V[Contrôle des citations]
 V --> UI
```

## Corpus

| Loi | Version | CELEX | Articles |
|---|---|---|---:|
| RGPD | 2016 | 32016R0679 | 99 |
| AI Act | 2024 | 32024R1689 | 113 |
| AI Act | 2021-proposition | 52021PC0206 | 85 |

Les trois HTML fournis sont inclus. Ingestion vérifiée : 297 articles, 666 chunks. `python -m regtrack.ingest --download` tente de récupérer les textes sur EUR-Lex ; si le site bloque, conserver les HTML locaux. Les annexes et considérants ne sont pas indexés.

## Démonstration

```powershell
python -m regtrack.agent "Quel est le délai de notification d'une violation de données ?"
python -m regtrack.versions "AI Act" 5 2021-proposition 2024
python -m regtrack.versions "AI Act" 52 2021-proposition 2024 --article-new 50 --no-summary
python scripts/mcp_client_demo.py
```

Pour faire passer les comparaisons LangGraph par le serveur MCP réel, utiliser Qdrant serveur (pas embarqué) puis `$env:REGTRACK_USE_MCP="1"` avant de lancer l'API. Le serveur expose cinq outils : liste du corpus, recherche, lecture d'article, comparaison, téléchargement officiel.

## Évaluation reproductible

```powershell
python -m regtrack.evaluate --limit 5 --retrieval-only
python -m regtrack.evaluate
```

La seconde commande compare dense, sparse, hybride sans reranking et hybride avec reranking, calcule Hit@k, Recall@k et MRR, évalue fidélité, pertinence et citations avec un juge LLM et met à jour ce README. Les 100 questions et références sont des propositions à valider manuellement par le groupe (`annotation_status`). Les résultats historiques sont archivés et ne constituent pas les scores de cette version. Aucun nouveau score RAG n'a été mesuré ici.

Pour une étude de découpage/embeddings, utiliser une collection distincte, changer `MAX_CHUNK_CHARS` ou `EMBEDDING_MODEL` dans `.env`, relancer ingestion/indexation puis évaluation ; archiver les résultats de chaque configuration. Ne pas mélanger les vecteurs de modèles différents. Le juge Groq est une alternative à Ragas/DeepEval, pas une exécution de ces bibliothèques.

## Docker intégral (option)

Après configuration `.env` : `docker compose --profile full up -d --build`, puis `docker compose exec app python -m regtrack.ingest` et `docker compose exec app python -m regtrack.index --recreate`. Cette voie n'a pas été exécutée ici.

## Validation et limites

15 tests locaux passés (ingestion, utilitaires, corpus, API avec agent simulé). Les tests LangGraph/MCP, l'indexation réelle, le benchmark et le navigateur restent à valider dans l'environnement cible. Le fichier requirements-lock.txt d'origine est conservé à titre historique ; requirements.txt est la configuration d'installation proposée, non verrouillée après résolution. Les citations numériques sont contrôlées syntaxiquement, pas une preuve de fidélité sémantique. La comparaison lexicale ne détecte pas toutes les reformulations ; les articles renumérotés doivent être choisis explicitement. Les données de référence nécessitent une relecture humaine. L'application est destinée à une démonstration locale, sans authentification ni garantie de disponibilité.

Voir `docs/RAPPORT_TECHNIQUE.md` et `docs/SOUTENANCE.md`.

## Validation finale

Voir [VALIDATION_FINALE.md](docs/VALIDATION_FINALE.md). Pour une installation existante, conserver .env et le stockage Qdrant ; ne pas remplacer le conteneur sans vérifier sa version et sauvegarder les données. Les versions épinglées sont proposées par le résolveur Windows, à confirmer par pip check et test réel.

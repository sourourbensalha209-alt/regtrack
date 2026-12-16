# RegTrack

**Assistant intelligent pour interroger des textes réglementaires européens (RGPD, AI Act), avec citations d'articles et suivi des versions.**

Projet de fin de cours – AI Engineering (ING-5-J-SDIA) – Enseignant : M. Nadjib Bendaoud

Groupe : _[noms des membres]_

> ⚠️ RegTrack est un outil d'aide à la lecture. Ses réponses ne constituent pas un avis juridique.

---

## Le problème

Les textes réglementaires sont longs, techniques et changent dans le temps. Trouver le bon article, comprendre ce qu'il dit et savoir quelle version s'applique prend du temps et mène facilement à des erreurs.

## La solution

On pose une question en langage naturel. RegTrack :
1. retrouve les articles pertinents (recherche hybride dense + BM25, puis reranking) ;
2. rédige une réponse **uniquement à partir de ces articles** ;
3. **cite la source exacte** (ex. « RGPD, art. 33 ») ;
4. peut **comparer deux versions** d'un même article (proposition 2021 vs texte final 2024 de l'AI Act).

## Corpus

| Texte | Version | Statut | CELEX |
|---|---|---|---|
| RGPD – Règlement (UE) 2016/679 | 2016 | en vigueur | 32016R0679 |
| AI Act – Règlement (UE) 2024/1689 | 2024 | en vigueur | 32024R1689 |
| AI Act – Proposition de la Commission | 2021-proposition | proposition | 52021PC0206 |

Source : [EUR-Lex](https://eur-lex.europa.eu), versions françaises.

## Installation

```bash
git clone <url-du-depot> && cd regtrack
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS : source .venv/bin/activate
pip install -r requirements-lock.txt
cp .env.example .env              # renseigner GROQ_API_KEY
docker compose up -d              # Qdrant 1.15.1 sur le port 6333
```

## Utilisation

```bash
python -m regtrack.ingest            # découpe les HTML de data/raw/ (ajouter --download pour EUR-Lex)
python -m regtrack.index --recreate  # indexation hybride dense + BM25 dans Qdrant
python -m regtrack.agent "Quel est le délai de notification d'une violation de données ?"
python -m regtrack.mcp_server        # serveur MCP (stdio), 5 outils
uvicorn regtrack.api:app --reload    # API + interface web
```

> EUR-Lex bloque parfois le téléchargement automatique (HTTP 202). Enregistrez alors les pages
> à la main dans `data/raw/` (voir le message affiché par `ingest`).

## Architecture

Question → agent LangGraph (`understand` → `answer` | `compare` → `finalize`) →
RAG hybride (dense + BM25 → reranking cross-encoder) ou comparaison de versions →
réponse avec citations + avertissement.

Outils MCP : `list_corpus`, `search_articles`, `get_article`,
`compare_article_versions`, `fetch_official_text`.

## Évaluation (une commande)

```bash
python -m regtrack.benchmark            # récupération : Hit@k, MRR
python -m regtrack.eval_generation      # fidélité, pertinence, exactitude des citations
```

| Métrique | Résultat |
|---|---|
| Questions | 24 (objectif : 100) |
| Hit@1 / Hit@3 / Hit@5 | 75 % / 100 % / 100 % |
| MRR | 0,875 |
| Comparaison AI Act | 6/6 articles retrouvés |
| Fidélité | 86 % |
| Pertinence | 84,3 % |
| Exactitude des citations | 87,1 % |

> Note : l'évaluation de génération a rencontré des limitations de débit
> Groq (HTTP 429). Les scores de fidélité et de pertinence sont calculés
> sur les évaluations du juge effectivement réussies ; leur effectif peut
> être inférieur à 24. L'exactitude des citations est évaluée sur les 24 questions.

## Limites

- Corpus limité à 3 textes en français.
- Comparaison de versions uniquement pour l'AI Act (2021 vs 2024) ; les renumérotations
  d'articles font retomber sur une recherche classique.
- Hit@1 à 75 % : le reranking ne place pas toujours le bon article en tête.
- Outil d'aide à la lecture, pas un avis juridique.

## Tests

```bash
pytest -q
```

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
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                # puis renseigner GROQ_API_KEY
docker compose up -d                                # lance Qdrant sur le port 6333
```

## Utilisation

```bash
python -m regtrack.ingest --download   # 1. télécharge et découpe les textes article par article
```

_(les étapes suivantes sont ajoutées au fil du projet)_

## Structure du dépôt

```
regtrack/
├── regtrack/          # code source
│   ├── config.py      # configuration centrale (modèles, collection, corpus)
│   └── ingest.py      # téléchargement EUR-Lex + découpage par article
├── data/
│   ├── raw/           # HTML téléchargés (non versionnés)
│   └── processed/     # articles.jsonl
├── benchmark/         # questions annotées et résultats
├── tests/             # tests unitaires (pytest)
└── docs/              # rapport technique, schémas
```

## Tests

```bash
pytest -q
```

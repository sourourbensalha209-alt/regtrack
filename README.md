# RegTrack — Assistant réglementaire européen

Projet AI Engineering · ING-5-J-SDIA · Enseignant : M. Nadjib Bendaoud  
Groupe : **à renseigner avant remise**.

RegTrack aide à rechercher des articles du RGPD et de l'AI Act, à formuler des réponses sourcées et à comparer la proposition de 2021 au règlement final de 2024. Il s'agit d'un outil d'aide à la lecture, non d'un avis juridique. Le corpus est historique et non consolidé ; les dates d'application doivent être vérifiées.

## Fonctionnalités

- Ingestion des textes français EUR-Lex, découpage par article avec chevauchement et métadonnées.
- Recherche dense, BM25, fusion hybride et reclassement par cross-encoder.
- Réponses RAG en français, citations d'articles et liens EUR-Lex.
- Agent LangGraph pour orienter les questions vers la recherche ou la comparaison.
- Comparaison de versions, y compris articles renumérotés lorsque le second numéro est indiqué, avec diff textuel et résumé optionnel.
- API FastAPI, interface web HTML et serveur MCP stdio à cinq outils.
- Évaluation de la récupération et de la génération, sauvegarde intermédiaire et expérimentations reproductibles.

## Installation et démarrage (Windows PowerShell)

Prérequis : Python 3.12, Git, Docker Desktop, accès Internet pour télécharger les modèles lors de la première installation, clé Groq pour les réponses génératives.

```powershell
git clone https://github.com/sourourbensalha209-alt/regtrack.git
cd regtrack
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
Copy-Item .env.example .env
notepad .env
```

Renseigner sa propre clé Groq dans `.env` ; ne jamais publier ce fichier. Dans un dossier déjà configuré, conserver son fichier `.env` existant.

```powershell
docker compose up -d qdrant
python -m regtrack.ingest
python -m regtrack.index --recreate
python -m pytest -q
python -m uvicorn regtrack.api:app --host 127.0.0.1 --port 8000
```

Ouvrir <http://127.0.0.1:8000> ; documentation interactive : <http://127.0.0.1:8000/docs>.

L'option `--recreate` détruit et reconstruit la collection configurée. Ne pas l'utiliser systématiquement à chaque démarrage : vérifier d'abord la collection et sa persistance. Sans Docker, définir `QDRANT_PATH=qdrant_local` dans `.env` et éviter les accès concurrents à cette base embarquée. La démonstration MCP intégrée a été validée avec Qdrant serveur.

Après téléchargement réussi des modèles, ces réglages facultatifs permettent de limiter les threads et d'utiliser le cache Hugging Face local :

```powershell
$env:OMP_NUM_THREADS="2"; $env:MKL_NUM_THREADS="2"; $env:RAYON_NUM_THREADS="2"; $env:TOKENIZERS_PARALLELISM="false"; $env:HF_HUB_OFFLINE="1"
```

Ne pas activer le mode hors ligne avant le premier téléchargement. Le préchauffage facultatif `REGTRACK_WARMUP=1` décale une partie du coût de chargement vers le démarrage de FastAPI.

## Architecture

```mermaid
flowchart TD
 U[Interface HTML] --> API[FastAPI]
 API --> G[Agent LangGraph]
 G --> R[Recherche hybride et reranking]
 R --> Q[(Qdrant)]
 R --> L[Groq : génération sourcée]
 G --> C[Comparaison des versions]
 C --> Q
 C -. résumé optionnel .-> L
 L --> V[Contrôle des citations]
 V --> API
 C --> API
 G -. comparaison MCP optionnelle .-> M[Serveur MCP stdio]
 M --> C
 M --> E[EUR-Lex]
 M -. recherche via FastAPI .-> API
```

La recherche dense utilise par défaut `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, la recherche sparse `Qdrant/bm25` et le reranking `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`. Le générateur et le juge employés pour l'évaluation de référence sont respectivement `openai/gpt-oss-20b` et `openai/gpt-oss-120b`.

## Corpus

| Texte | Version | CELEX | Articles |
|---|---|---|---:|
| RGPD | 2016 | 32016R0679 | 99 |
| AI Act (règlement final) | 2024 | 32024R1689 | 113 |
| AI Act (proposition) | 2021-proposition | 52021PC0206 | 85 |

Bilan d'ingestion : **297 articles, 666 chunks** dans la configuration de référence A. Les trois HTML sont inclus dans le dépôt. L'option `python -m regtrack.ingest --download` tente un téléchargement sur EUR-Lex ; conserver les HTML locaux si le site bloque l'accès. Les annexes et considérants ne sont pas indexés. La proposition de 2021 n'entre pas dans la recherche ordinaire des textes en vigueur.

## Démonstration

```powershell
python -m regtrack.agent "Quel est le délai de notification d'une violation de données ?"
python -m regtrack.versions "AI Act" 5 2021-proposition 2024
python -m regtrack.versions "AI Act" 52 2021-proposition 2024 --article-new 50 --no-summary
```

Pour le test MCP, garder Qdrant et FastAPI accessibles et lancer dans un autre terminal activé :

```powershell
python scripts/mcp_client_demo.py
```

Le serveur MCP expose `list_corpus`, `search_articles`, `get_article`, `compare_article_versions`, `fetch_official_text`. La démonstration Windows a réussi les quatre appels qu'elle teste ; le téléchargement officiel n'a pas été validé en direct. Pour activer le chemin optionnel de comparaison LangGraph via MCP, définir `REGTRACK_USE_MCP=1` avant de lancer FastAPI.

## Évaluation reproductible

### Recherche : dense, sparse, hybride et reranking

```powershell
python -m regtrack.evaluate --retrieval-only
```

Résultats observés sur 100 questions, configuration de référence A :

| Méthode | Hit@1 | Hit@3 | Hit@5 | Recall@5 | MRR |
|---|---:|---:|---:|---:|---:|
| Dense | 52 % | 75 % | 82 % | 81,67 % | 0,6417 |
| Sparse (BM25) | 44 % | 69 % | 78 % | 78,00 % | 0,5748 |
| Hybride | 56 % | 80 % | 88 % | 87,33 % | 0,6918 |
| Hybride + reranking | 87 % | 98 % | 98 % | 97,67 % | 0,9233 |

### Expérimentations de découpage et embeddings

```powershell
python -u scripts/run_experiments.py --cases A B C D --limit 100
```

Les cas utilisent des collections expérimentales distinctes ; ils ne remplacent pas la collection principale. Le cas D nécessite le modèle E5 et ses préfixes adaptés aux requêtes et passages.

| Cas | Embedding | Taille cible (car.) | Chunks | Hit@1 | Hit@3 | Hit@5 | Recall@5 | MRR | Temps moyen (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | MiniLM-L12-v2 | 1500 | 666 | 87 % | 98 % | 98 % | 97,67 % | 0,9233 | 6,485 |
| B | MiniLM-L12-v2 | 1000 | 1032 | 86 % | 95 % | 95 % | 95,00 % | 0,9050 | 5,374 |
| C | MiniLM-L12-v2 | 2000 | 522 | 89 % | 98 % | 98 % | 97,67 % | 0,9317 | 7,492 |
| D | multilingual-e5-small | 1500 | 666 | 86 % | 99 % | 99 % | 98,67 % | 0,9233 | 5,867 |

Le temps moyen inclut le chargement à froid et dépend du poste. C obtient le meilleur Hit@1 et MRR ; D obtient le meilleur Recall@5 et constitue une candidate intéressante pour améliorer le contexte du RAG. **A reste la configuration de référence de l'application et de l'évaluation de génération** ; aucun gain de génération n'est démontré pour D.

Tableau original : [comparison.md](benchmark/experiments/comparison.md). Résultats détaillés : [A](benchmark/experiments/A/results.json), [B](benchmark/experiments/B/results.json), [C](benchmark/experiments/C/results.json), [D](benchmark/experiments/D/results.json).

### Génération RAG : évaluation en cours

```powershell
python -m regtrack.eval_generation --limit 10 --pause 30
```

Derniers résultats mesurés avec le générateur GPT-OSS-20B, le juge GPT-OSS-120B et la méthode conjointe `joint-v2` :

| Mesure | Valeur | Effectif |
|---|---:|---:|
| Fidélité | 85,1 % | 8 |
| Pertinence | 92,0 % | 8 |
| Exactitude des citations | 93,8 % | 8 |

Évaluation interrompue par HTTP 429 (quota journalier du juge) après 8 questions entièrement évaluées sur le lot demandé de 10 ; l'objectif final est 100 questions. Voir [résultat partiel](benchmark/generation_results_partial_10.json). Ne pas extrapoler ces scores aux 100 questions. Un premier lot de 5 questions a été terminé et reste disponible dans [son résultat](benchmark/generation_results_partial_5.json).

Relancer la même commande sans `--restart` pour reprendre le checkpoint. Après le lot, augmenter progressivement la limite ou, lorsque le quota le permet, utiliser `python -m regtrack.eval_generation --pause 30` pour viser les 100 questions. Le délai ne garantit pas d'éviter les quotas journaliers. Le juge LLM est une alternative maison à Ragas/DeepEval, pas une exécution de ces bibliothèques. Ne pas mélanger des résultats de modèles différents.

Les 100 questions et références proposées nécessitent une validation humaine indépendante (champ `annotation_status`). Les résultats historiques sont distincts des mesures de cette version. La commande intégrée `python -m regtrack.evaluate` lance l'évaluation complète et peut actualiser la section de résultats du README ; sauvegarder les résultats et conserver les limites méthodologiques.

## Validation et limites

- 20 tests automatisés réussis sous Windows (dernier résultat communiqué : 5,75 s).
- Deux exécutions GitHub Actions réussies observées sur les commits `f2cba8b` et `da753a5`.
- Dépendances installées : `pip check` sans conflit dans l'environnement contrôlé.
- Qdrant réel : 666 points indexés ; API et interface de question-réponse testées.
- MCP : 4/4 appels de la démonstration réussis, dont recherche (10,32 s) et comparaison (5,36 s).
- Benchmarks de récupération : 100 questions et quatre configurations expérimentales exécutées.
- Évaluation de génération : partielle ; annotations et exactitude juridique à vérifier humainement.
- Corpus limité, non consolidé ; le diff lexical ne constitue pas une analyse juridique. Les citations ne garantissent pas l'exactitude de chaque affirmation.
- Dépendance au LLM externe et aux quotas ; ne pas transmettre de données personnelles sensibles.
- Application locale sans authentification ni garantie de disponibilité.

Docker intégral (option) : `docker compose --profile full up -d --build`, puis ingestion/indexation dans le service `app`. Cette voie n'a pas été vérifiée durant les tests communiqués. Le fichier `requirements-lock.txt` historique n'est pas un verrou certifié du nouvel environnement ; utiliser `requirements.txt` et contrôler les dépendances.

Documentation : [rapport technique](docs/RAPPORT_TECHNIQUE.md) · [validation finale](docs/VALIDATION_FINALE.md) · [soutenance](docs/SOUTENANCE.md).

# RegTrack — Diagrammes de conception

Les diagrammes décrivent l'implémentation existante sur la branche main, à partir des modules `agent.py`, `api.py` et `mcp_server.py` communiqués après le commit `352472b`. Les séquences et le flux d'activité suivent ces points d'entrée. Les cas d'utilisation et composants sont représentés en Mermaid, notation adaptée au rendu Markdown de GitHub.

## 1. Cas d'utilisation

```mermaid
flowchart LR
    U["Utilisateur de l'interface"]
    D["Développeur / évaluateur"]
    MC["Client MCP"]
    subgraph S["RegTrack"]
        UC1(["Poser une question réglementaire"])
        UC2(["Consulter les citations et liens officiels"])
        UC3(["Comparer les versions d'un article"])
        UC4(["Consulter le corpus"])
        UC5(["Rechercher des articles"])
        UC6(["Lire un article complet"])
        UC7(["Télécharger un texte officiel"])
        UC8(["Ingérer et indexer les textes"])
        UC9(["Évaluer la récupération et la génération"])
        UC10(["Exécuter les tests"])
    end
    U --- UC1
    U --- UC2
    U --- UC3
    U --- UC4
    UC1 -.->|"inclut"| UC2
    MC --- UC4
    MC --- UC5
    MC --- UC6
    MC --- UC3
    MC --- UC7
    D --- UC8
    D --- UC9
    D --- UC10
```

L'utilisateur consulte les résultats via l'interface web. Le client MCP dispose de cinq outils. L'ingestion, l'indexation, les benchmarks et les tests sont des opérations de maintenance ou d'évaluation par ligne de commande, non des écrans d'administration.

## 2. Diagramme de composants

```mermaid
flowchart TB
    subgraph Client["Couche présentation"]
        UI["ui/index.html"]
        MC["Client MCP externe ou démo"]
    end
    subgraph App["Processus FastAPI"]
        API["api.py<br/>GET /, /health, /corpus<br/>POST /ask, /search, /compare"]
        AG["agent.py<br/>LangGraph"]
        RAG["rag.py<br/>Construction du contexte et citations"]
        SR["search.py<br/>Recherche et reranking"]
    end
    subgraph Services["Services et modules"]
        MCP["mcp_server.py<br/>FastMCP / stdio"]
        MCLIENT["mcp_client.py<br/>Client stdio optionnel"]
        V["versions.py<br/>Lecture et comparaison"]
        S["store.py<br/>Accès vectoriel"]
        I["ingest.py / index.py"]
        EV["evaluate.py / eval_generation.py<br/>run_experiments.py"]
        CFG["config.py<br/>Corpus et paramètres"]
    end
    subgraph Data["Données et dépendances externes"]
        Q[("Qdrant<br/>Vecteurs et métadonnées")]
        H[("Textes HTML et JSONL")]
        L["Groq<br/>Générateur et juge"]
        E["EUR-Lex"]
    end
    UI --> API
    MC -->|"stdio"| MCP
    API -->|"/ask"| AG
    API -->|"/compare"| V
    API -->|"/search"| SR
    AG --> RAG
    AG --> V
    AG -.->|"REGTRACK_USE_MCP=1"| MCLIENT
    MCLIENT -->|"stdio"| MCP
    MCP -->|"HTTP POST /search"| API
    MCP -->|"get_article / compare"| V
    MCP -->|"fetch_official_text"| I
    MCP -->|"list_corpus"| CFG
    RAG --> SR
    RAG --> L
    SR --> S
    V --> S
    V -.->|"résumé optionnel"| L
    S --> Q
    I --> H
    I --> Q
    I -.-> E
    EV --> SR
    EV --> RAG
    EV -->|"juge"| L
```

Le processus FastAPI héberge le moteur de recherche partagé. La recherche MCP appelle l'API HTTP locale pour réutiliser les modèles déjà chargés et éviter les blocages observés avec l'exécution native dans le processus stdio. Les autres outils MCP appellent leurs modules Python directement. Les opérations d'ingestion et d'évaluation ne font pas partie du flux normal d'une requête web.

## 3. Séquence — question RAG

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant UI as Interface web
    participant API as FastAPI
    participant G as LangGraph
    participant R as RAG
    participant S as Recherche hybride
    participant Q as Qdrant
    participant L as Groq

    U->>UI: Saisir une question
    UI->>API: POST /ask
    API->>G: run(question)
    G->>G: understand puis route (answer)
    G->>R: answer(question)
    R->>S: retrieve(question)
    S->>Q: Recherche dense + BM25, filtres
    Q-->>S: Candidats avec métadonnées
    S->>S: Reranking cross-encoder et déduplication
    S-->>R: Passages pertinents
    Note over R,L: Contexte réglementaire numéroté
    R->>L: Générer une réponse sourcée
    alt Génération disponible
        L-->>R: Réponse textuelle
        R->>R: Vérifier les numéros de citations
        R-->>G: Réponse citée ou abstention, sources
        G->>G: finalize : ajouter l'avertissement
        G-->>API: answer, intent, sources
        API-->>UI: Réponse JSON
        UI-->>U: Texte et sources consultables
    else Quota Groq 429
        L-->>R: RateLimitError
        R-->>G: Exception propagée
        G-->>API: RateLimitError
        API-->>UI: HTTP 429 avec message
    end
```

Le reranking reste local. Le LLM reçoit les passages sélectionnés, pas tous les textes du corpus. Le contrôle des citations ne constitue pas une garantie de fidélité juridique.

## 4. Séquence — comparaison des versions

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant UI as Interface web
    participant API as FastAPI
    participant V as versions.py
    participant Q as Qdrant
    participant D as diff_articles
    participant L as Groq

    U->>UI: Choisir article et versions
    UI->>API: POST /compare
    API->>V: compare_versions(law, article, v_old, v_new, article_new, summarize)
    V->>Q: Récupérer les chunks de la version ancienne
    Q-->>V: Chunks ordonnables
    V->>Q: Récupérer les chunks de la version récente
    Q-->>V: Chunks ordonnables
    alt Article introuvable dans une version
        V-->>API: Objet error
        API-->>UI: HTTP 404
    else Deux articles disponibles
        V->>V: Reconstruire les textes sans chevauchement
        V->>D: Comparer les unités textuelles
        D-->>V: Similarité, suppressions, ajouts
        opt Résumé demandé (summarize=true)
            V->>L: Demander un résumé des modifications
            L-->>V: Résumé génératif si disponible
        end
        V-->>API: Versions, diff et résumé
        API-->>UI: Résultat de comparaison
    end
```

L'identifiant `article_new` permet de comparer deux numéros différents si une renumérotation a été identifiée. Le diff lexical est distinct du résumé LLM. La comparaison peut être demandée avec `summarize=false` pour éviter l'appel génératif.

## 5. Activité — agent LangGraph

```mermaid
flowchart TD
    START((Début)) --> U["understand : detect_intent(question)"]
    U --> T{"Mot-clé de comparaison,<br/>article identifiable,<br/>sans RGPD/GDPR ?"}
    T -->|"Non"| A["answer : rag_answer(question)"]
    T -->|"Oui"| C["compare : AI Act,<br/>2021-proposition vs 2024"]
    C --> M{"REGTRACK_USE_MCP = 1 ?"}
    M -->|"Oui"| CP["compare_via_mcp"]
    M -->|"Non"| CV["compare_versions"]
    CP --> E{"Résultat avec clé error ?"}
    CV --> E
    E -->|"Oui"| FB["Repli RAG et note explicative"]
    E -->|"Non"| S["Résumé et sources des deux versions"]
    A --> F["finalize : avertissement juridique"]
    FB --> F
    S --> F
    F --> END((Fin))
```

L'état typé `AgentState` comporte `question`, `intent`, `article`, `answer` et `sources`. Le routage est fondé sur des expressions régulières, et non sur une sélection libre d'outils par un LLM. LangGraph orchestre effectivement les nœuds `understand`, `answer`, `compare` et `finalize`. La comparaison avec MCP est optionnelle. Le repli RAG correspond au cas où la comparaison retourne un objet contenant `error` ; ce n'est pas une récupération automatique de toute exception technique.

## 6. Séquence complémentaire — recherche via MCP

```mermaid
sequenceDiagram
    participant C as Client MCP
    participant M as FastMCP stdio
    participant A as FastAPI
    participant S as search.retrieve
    participant Q as Qdrant

    C->>M: search_articles(query, law, k)
    M->>M: Valider query et k entre 1 et 20
    M->>A: HTTP POST /search
    A->>S: retrieve avec statut en vigueur
    S->>Q: Recherche des candidats
    Q-->>S: Extraits et métadonnées
    S->>S: Reranking
    S-->>A: Documents sélectionnés
    A-->>M: JSON (citation, titre, loi, version, article, URL, texte)
    M-->>C: Résultats MCP
```

L'API FastAPI doit être accessible à l'adresse `REGTRACK_API_URL` (par défaut http://127.0.0.1:8000). Cette recherche documentaire ne sollicite pas Groq. Les erreurs de connexion, délai dépassé et statut HTTP sont converties en erreurs explicites dans le serveur MCP.

## Références internes

- [Rapport technique](RAPPORT_TECHNIQUE.md)
- [Validation finale](VALIDATION_FINALE.md)
- [Agent](../regtrack/agent.py)
- [API](../regtrack/api.py)
- [Serveur MCP](../regtrack/mcp_server.py)

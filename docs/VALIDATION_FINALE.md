# Validation finale sur Windows

Conserver le dossier actuel, .env, le stockage Qdrant et les résultats. Ne pas recréer la collection.

1. Copier les fichiers du correctif dans la racine existante. Vérifier `python -m pip check` et `python -m pytest -q`.
2. Qdrant actif : `python -m regtrack.eval_generation --limit 5 --pause 30`. Après quota disponible, reprendre avec la même commande. `python -m regtrack.eval_generation --pause 30` réutilise les cinq premiers résultats du checkpoint conjoint. Ne pas utiliser --restart sauf pour recommencer volontairement.
3. `python scripts/mcp_client_demo.py` : vérifier les outils et les réponses, sans inventer un résultat.
4. `$env:REGTRACK_WARMUP="1"` puis `python -m uvicorn regtrack.api:app --host 127.0.0.1 --port 8000`. Vérifier les citations, la comparaison, l'abstention hors corpus et les temps affichés.
5. Compléter les noms du groupe, vérifier les annotations et actualiser le rapport avec les mesures réelles.

Les limites Groq peuvent imposer plusieurs sessions. Le checkpoint conjoint est distinct des anciens résultats. Le délai de 30 secondes est un choix prudent, pas une garantie de quota.

Architecture (Mermaid) :

```mermaid
flowchart LR
 U[Interface HTML] --> A[FastAPI]
 A --> G[Agent LangGraph]
 G --> R[Recherche hybride]
 R --> Q[(Qdrant)]
 R --> C[CrossEncoder]
 C --> L[Groq RAG]
 G --> V[Comparaison des versions]
 G -. option .-> M[Serveur MCP]
 M --> R
 M --> V
 L --> A
 V --> A
```

# Validation finale sur Windows

## État des contrôles au 16 décembre 2026

| Contrôle | État |
|---|---|
| Ingestion des 3 textes / 297 articles | Validé localement |
| Index Qdrant de référence / 666 chunks | Validé localement |
| Tests pytest (20/20) | Validé localement |
| pip check | Validé localement, sans conflit |
| CI GitHub Actions | Deux exécutions réussies observées (f2cba8b, da753a5) |
| API / interface : question sourcée RGPD | Validé localement |
| Démonstration MCP | 4/4 appels testés réussis ; outil de téléchargement officiel non exécuté en direct |
| Évaluation récupération (100 questions) | Validée |
| Expériences A/B/C/D (100 questions chacune) | Validées ; commit 64256f6 publié |
| Évaluation de génération | 8/10 évaluées dans un lot ; objectif 100 incomplet à cause du quota Groq |
| Annotations du benchmark | Validation humaine complète à réaliser ou à attester |
| Docker intégral | Non vérifié |
| Groupe, rapport et soutenance | À finaliser |

## Reprise et contrôles

Conserver le dossier, le fichier .env et les résultats existants. Vérifier le stockage de Qdrant après redémarrage. Ne pas recréer une collection valide inutilement.

1. Activer l'environnement Python 3.12 et démarrer Qdrant :

```powershell
.\.venv\Scripts\Activate.ps1
docker compose up -d qdrant
python -m pip check
python -m pytest -q
```

2. Vérifier la collection principale. Si elle est absente, reconstruire seulement cette collection de référence.

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:6333/collections/regtrack" | ConvertTo-Json -Depth 8
```

3. Pour reprendre l'évaluation de génération, conserver les mêmes modèles et le même checkpoint ; arrêter FastAPI avant le benchmark si nécessaire pour limiter la charge du poste.

```powershell
$env:LLM_MODEL="openai/gpt-oss-20b"; $env:JUDGE_MODEL="openai/gpt-oss-120b"; python -m regtrack.eval_generation --limit 10 --pause 30
```

Après réussite du lot, augmenter la limite progressivement ou lancer l'évaluation complète lorsque le quota le permet. Ne pas utiliser --restart sauf pour recommencer volontairement une évaluation. Le délai de 30 secondes n'est pas une garantie de quota. En cas de HTTP 429, conserver le checkpoint et reprendre plus tard ; déclarer les vrais effectifs.

4. Pour la démonstration utilisateur, lancer l'API :

```powershell
python -m uvicorn regtrack.api:app --host 127.0.0.1 --port 8000
```

Ouvrir l'interface et tester la question RGPD, les pratiques IA interdites, la comparaison 2021/2024, puis l'abstention hors corpus. Vérifier les sources et liens. La comparaison peut fonctionner sans résumé génératif pour limiter l'usage du LLM lorsque l'option correspondante est disponible.

5. Pour la démonstration MCP, garder FastAPI et Qdrant actifs et lancer dans un autre PowerShell avec le même environnement activé :

```powershell
python scripts/mcp_client_demo.py
```

6. Compléter les noms du groupe, relire les annotations et actualiser les mesures si de nouvelles évaluations réussissent. Vérifier la CI du dernier commit avant la remise.

## Architecture

```mermaid
flowchart LR
 U[Interface HTML] --> API[FastAPI]
 API --> G[Agent LangGraph]
 G --> R[Recherche hybride]
 R --> Q[(Qdrant)]
 R --> X[Cross-encoder]
 X --> L[Groq RAG]
 L --> API
 G --> V[Comparaison des versions]
 V --> Q
 V --> API
 G -. option comparaison .-> M[Serveur MCP]
 M -. recherche via HTTP .-> API
 M --> V
```

Le serveur de recherche MCP utilise le moteur partagé avec FastAPI pour éviter les blocages de chargement des modèles dans le transport stdio. La configuration A reste le moteur de référence ; D est une candidate expérimentale, pas une migration effectuée.

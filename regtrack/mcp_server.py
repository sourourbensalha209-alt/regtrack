"""Serveur MCP de RegTrack : expose la recherche, la lecture d'articles, la comparaison
de versions et le téléchargement des textes officiels (EUR-Lex) comme outils.

Lancement (transport stdio) :
    python -m regtrack.mcp_server
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from regtrack.config import CORPUS
from regtrack.ingest import download
from regtrack.versions import compare_versions as _compare_versions
from regtrack.versions import get_article as _get_article

mcp = FastMCP("regtrack")


@mcp.tool()
def list_corpus() -> list[dict]:
    """Liste les textes réglementaires disponibles (loi, version, date, statut, CELEX)."""
    return [{"law": s.law, "version": s.version, "date": s.date, "celex": s.celex,
             "status": s.status, "url": s.url} for s in CORPUS]


@mcp.tool()
def search_articles(query: str, law: str | None = None, k: int = 5) -> list[dict]:
    """Recherche hybride (dense + BM25) avec reranking. Renvoie les k articles les plus
    pertinents avec leur citation exacte (ex. « AI Act (2024), art. 26 »)."""
    filters = {"status": "en_vigueur"}
    if law:
        filters["law"] = law
    if not 1 <= k <= 20:
        raise ValueError("k doit être compris entre 1 et 20")
    # Isoler les modèles natifs du thread FastMCP et du flux JSON-RPC.
    with tempfile.TemporaryDirectory(prefix="regtrack-mcp-") as directory:
        output = Path(directory) / "result.json"
        command = [sys.executable, "-m", "regtrack.mcp_search_worker",
                   str(output), json.dumps({"query": query, "k": k, **filters})]
        try:
            subprocess.run(command, cwd=Path(__file__).resolve().parents[1],
                           stdout=sys.stderr, stderr=sys.stderr, timeout=150, check=True)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Recherche MCP interrompue après 150 s ; consulter les logs du worker") from exc
        except subprocess.CalledProcessError as exc:
            raise RuntimeError("Échec du worker de recherche MCP ; consulter ses logs") from exc
        return json.loads(output.read_text(encoding="utf-8"))


@mcp.tool()
def get_article(law: str, version: str, article: str) -> dict:
    """Texte complet d'un article dans une version donnée (ex. « AI Act », « 2024 », « 5 »)."""
    return _get_article(law, version, article) or {"error": "Article introuvable"}


@mcp.tool()
def compare_article_versions(law: str, article: str, v_old: str, v_new: str, article_new: str | None = None, summarize: bool = True) -> dict:
    """Compare un même article entre deux versions (ex. « AI Act », « 5 »,
    « 2021-proposition », « 2024 ») : différences exactes + résumé des changements."""
    return _compare_versions(law, article, v_old, v_new, article_new=article_new, summarize=summarize)


@mcp.tool()
def fetch_official_text(celex: str) -> dict:
    """Télécharge depuis EUR-Lex le texte officiel d'un règlement du corpus (par numéro CELEX).
    Après un téléchargement, relancer l'ingestion puis l'indexation."""
    source = next((s for s in CORPUS if s.celex == celex), None)
    if source is None:
        return {"error": f"CELEX inconnu : {celex}", "disponibles": [s.celex for s in CORPUS]}
    ok = download(source)
    return {"celex": celex, "law": source.law, "version": source.version,
            "downloaded": bool(ok), "url": source.url}


if __name__ == "__main__":
    mcp.run()
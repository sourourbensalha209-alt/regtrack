"""Serveur MCP de RegTrack : expose la recherche, la lecture d'articles, la comparaison
de versions et le téléchargement des textes officiels (EUR-Lex) comme outils.

Lancement (transport stdio) :
    python -m regtrack.mcp_server
"""
from mcp.server.fastmcp import FastMCP

from regtrack.config import CORPUS
from regtrack.ingest import download
from regtrack.search import citation, retrieve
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
    filters = {"law": law} if law else {}
    docs = retrieve(query, k=k, **filters)
    return [{"citation": citation(d), "title": d.metadata.get("article_title", ""),
             "law": d.metadata["law"], "version": d.metadata["version"],
             "article": d.metadata["article"], "url": d.metadata.get("url", ""),
             "text": d.page_content} for d in docs]


@mcp.tool()
def get_article(law: str, version: str, article: str) -> dict:
    """Texte complet d'un article dans une version donnée (ex. « AI Act », « 2024 », « 5 »)."""
    return _get_article(law, version, article) or {"error": "Article introuvable"}


@mcp.tool()
def compare_article_versions(law: str, article: str, v_old: str, v_new: str) -> dict:
    """Compare un même article entre deux versions (ex. « AI Act », « 5 »,
    « 2021-proposition », « 2024 ») : différences exactes + résumé des changements."""
    return _compare_versions(law, article, v_old, v_new)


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

"""Serveur MCP de RegTrack.

La recherche documentaire utilise le moteur partagé
de l'API FastAPI afin de réutiliser les modèles chargés.

Lancement :
    python -m regtrack.mcp_server
"""

import os

import httpx
from mcp.server.fastmcp import FastMCP

from regtrack.config import CORPUS
from regtrack.ingest import download
from regtrack.versions import (
    compare_versions as _compare_versions,
    get_article as _get_article,
)

mcp = FastMCP("regtrack")

API_URL = os.getenv(
    "REGTRACK_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


@mcp.tool()
def list_corpus() -> list[dict]:
    """Liste les textes réglementaires disponibles."""
    return [
        {
            "law": s.law,
            "version": s.version,
            "date": s.date,
            "celex": s.celex,
            "status": s.status,
            "url": s.url,
        }
        for s in CORPUS
    ]


@mcp.tool()
def search_articles(
    query: str,
    law: str | None = None,
    k: int = 5
) -> list[dict]:
    """Recherche hybride dense + BM25 avec reranking."""

    if not query.strip():
        raise ValueError("La requête ne doit pas être vide.")

    if not 1 <= k <= 20:
        raise ValueError("k doit être compris entre 1 et 20.")

    try:
        with httpx.Client(
            timeout=150.0,
            trust_env=False
        ) as client:
            response = client.post(
                f"{API_URL}/search",
                json={
                    "query": query,
                    "law": law,
                    "k": k,
                },
            )
            response.raise_for_status()
            return response.json()

    except httpx.ConnectError as exc:
        raise RuntimeError(
            "API RegTrack inaccessible. "
            "Démarrez FastAPI sur le port 8000."
        ) from exc

    except httpx.TimeoutException as exc:
        raise RuntimeError(
            "Délai de recherche dépassé."
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Erreur API RegTrack : "
            f"HTTP {exc.response.status_code}"
        ) from exc


@mcp.tool()
def get_article(
    law: str,
    version: str,
    article: str
) -> dict:
    """Retourne le texte complet d'un article."""
    return _get_article(
        law, version, article
    ) or {"error": "Article introuvable"}


@mcp.tool()
def compare_article_versions(
    law: str,
    article: str,
    v_old: str,
    v_new: str,
    article_new: str | None = None,
    summarize: bool = True
) -> dict:
    """Compare deux versions d'un article réglementaire."""
    return _compare_versions(
        law,
        article,
        v_old,
        v_new,
        article_new=article_new,
        summarize=summarize,
    )


@mcp.tool()
def fetch_official_text(celex: str) -> dict:
    """Télécharge un texte officiel depuis EUR-Lex."""
    source = next(
        (s for s in CORPUS if s.celex == celex),
        None
    )

    if source is None:
        return {
            "error": f"CELEX inconnu : {celex}",
            "disponibles": [s.celex for s in CORPUS],
        }

    ok = download(source)

    return {
        "celex": celex,
        "law": source.law,
        "version": source.version,
        "downloaded": bool(ok),
        "url": source.url,
    }


if __name__ == "__main__":
    mcp.run()

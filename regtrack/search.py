"""Recherche dans Qdrant : dense, sparse (BM25) ou hybride, avec filtres de métadonnées.

Usage (test rapide en ligne de commande) :
    python -m regtrack.search "délai de notification d'une violation de données"
    python -m regtrack.search "pratiques interdites" --law "AI Act" --version 2024 --mode sparse
"""
import argparse
import logging
from time import perf_counter

logger = logging.getLogger(__name__)
from functools import lru_cache

from langchain_core.documents import Document
from qdrant_client import models

from regtrack.config import N_CANDIDATES, RERANKER_MODEL, TOP_K
from regtrack.store import get_store


def build_filter(law: str | None = None, version: str | None = None,
                 status: str | None = None, article: str | None = None) -> models.Filter | None:
    """Filtre Qdrant sur les métadonnées (clause must = ET logique)."""
    conditions = [
        models.FieldCondition(key=f"metadata.{key}", match=models.MatchValue(value=value))
        for key, value in [("law", law), ("version", version),
                           ("status", status), ("article", article)]
        if value
    ]
    return models.Filter(must=conditions) if conditions else None


def search(query: str, k: int = TOP_K, mode: str = "hybrid", **filters) -> list[Document]:
    """Renvoie les k chunks les plus proches de la question."""
    return get_store(mode).similarity_search(query, k=k, filter=build_filter(**filters))


@lru_cache
def get_reranker():
    from sentence_transformers import CrossEncoder
    logger.info("Initialisation reranker")
    return CrossEncoder(RERANKER_MODEL)



def retrieve(query: str, k: int = TOP_K, mode: str = "hybrid", rerank: bool = True,
             **filters) -> list[Document]:
    """Recherche, reranking et déduplication par article."""

    candidate_k = max(k, N_CANDIDATES)

    started = perf_counter()
    candidates = search(
        query,
        k=candidate_k,
        mode=mode,
        **filters
    )

    logger.info("Recherche Qdrant: %.2fs", perf_counter() - started)
    if not candidates:
        return []

    if rerank:
        started = perf_counter()
        scores = get_reranker().predict(
            [(query, doc.page_content) for doc in candidates]
        )
        logger.info("Reranking: %.2fs", perf_counter() - started)
        ranked = sorted(
            zip(candidates, scores),
            key=lambda x: x[1],
            reverse=True
        )
        candidates = [doc for doc, _ in ranked]

    # Conserver uniquement le meilleur extrait de chaque article.
    unique = deduplicate_articles(candidates)

    return unique[:k]


def citation(doc: Document) -> str:
    """Citation lisible, ex. « RGPD (2016), art. 33 »."""
    m = doc.metadata
    return f"{m['law']} ({m['version']}), art. {m['article']}"

def deduplicate_articles(docs: list[Document]) -> list[Document]:
    """Garde le meilleur chunk de chaque article pour l'affichage."""
    seen = set()
    unique = []

    for doc in docs:
        meta = doc.metadata

        key = (
            meta.get("law"),
            meta.get("version"),
            str(meta.get("article", "")).strip().lower()
        )

        if key in seen:
            continue

        seen.add(key)
        unique.append(doc)

    return unique


def main() -> None:
    parser = argparse.ArgumentParser(description="Recherche RegTrack")
    parser.add_argument("query")
    parser.add_argument("-k", type=int, default=TOP_K)
    parser.add_argument(
        "--mode",
        choices=["dense", "sparse", "hybrid"],
        default="hybrid"
    )
    parser.add_argument("--law")
    parser.add_argument("--version")
    parser.add_argument(
        "--rerank",
        action="store_true",
        help="activer le reranking"
    )
    parser.add_argument(
        "--include-proposals",
        action="store_true",
        help="inclure les propositions de textes non en vigueur"
    )

    args = parser.parse_args()

    candidate_k = max(args.k, N_CANDIDATES)

    status_filter = (
        None if args.include_proposals else "en_vigueur"
    )

    docs = retrieve(
        args.query,
        k=args.k,
        mode=args.mode,
        rerank=args.rerank,
        law=args.law,
        version=args.version,
        status=status_filter
    )

    docs = deduplicate_articles(docs)[:args.k]

    if not docs:
        print("Aucun résultat trouvé.")
        return

    for rank, doc in enumerate(docs, start=1):
        title = doc.metadata.get("article_title", "")
        print(f"{rank}. {citation(doc)} - {title}")



if __name__ == "__main__":
    main()

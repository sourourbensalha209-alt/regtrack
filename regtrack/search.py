"""Recherche dans Qdrant : dense, sparse (BM25) ou hybride, avec filtres de métadonnées.

Usage (test rapide en ligne de commande) :
    python -m regtrack.search "délai de notification d'une violation de données"
    python -m regtrack.search "pratiques interdites" --law "AI Act" --version 2024 --mode sparse
"""
import argparse

from langchain_core.documents import Document
from qdrant_client import models

from regtrack.config import TOP_K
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


def citation(doc: Document) -> str:
    """Citation lisible, ex. « RGPD (2016), art. 33 »."""
    m = doc.metadata
    return f"{m['law']} ({m['version']}), art. {m['article']}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Recherche RegTrack")
    parser.add_argument("query")
    parser.add_argument("-k", type=int, default=TOP_K)
    parser.add_argument("--mode", choices=["dense", "sparse", "hybrid"], default="hybrid")
    parser.add_argument("--law")
    parser.add_argument("--version")
    args = parser.parse_args()

    docs = search(args.query, k=args.k, mode=args.mode, law=args.law, version=args.version)
    for rank, doc in enumerate(docs, start=1):
        title = doc.metadata.get("article_title", "")
        print(f"{rank}. {citation(doc)} - {title}")


if __name__ == "__main__":
    main()

"""Accès à la base vectorielle Qdrant (partagé par l'indexation et la recherche).

Un seul endroit construit les modèles d'embedding : l'indexation et la recherche
utilisent donc forcément le même modèle (dense) et le même BM25 (sparse).
"""
from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import FastEmbedSparse, QdrantVectorStore, RetrievalMode

from regtrack.config import COLLECTION_NAME, EMBEDDING_MODEL, SPARSE_MODEL, qdrant_location

MODES = {"dense": RetrievalMode.DENSE,
         "sparse": RetrievalMode.SPARSE,
         "hybrid": RetrievalMode.HYBRID}


@lru_cache
def dense_embeddings() -> HuggingFaceEmbeddings:
    # Vecteurs normalisés : cosinus et produit scalaire donnent le même classement.
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL,
                                 encode_kwargs={"normalize_embeddings": True})


@lru_cache
def sparse_embeddings() -> FastEmbedSparse:
    return FastEmbedSparse(model_name=SPARSE_MODEL)


@lru_cache
def get_store(mode: str = "hybrid") -> QdrantVectorStore:
    """Se connecte à la collection existante dans le mode de recherche voulu."""
    return QdrantVectorStore.from_existing_collection(
        embedding=dense_embeddings(),
        sparse_embedding=sparse_embeddings(),
        retrieval_mode=MODES[mode],
        collection_name=COLLECTION_NAME,
        **qdrant_location(),
    )

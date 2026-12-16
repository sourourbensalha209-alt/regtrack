"""Étape 2 : indexation hybride (dense + BM25) des articles dans Qdrant.

Usage :
    python -m regtrack.index              # ajoute uniquement les chunks nouveaux ou modifiés
    python -m regtrack.index --recreate   # supprime et reconstruit toute la collection

Chaque point Qdrant contient :
  - un vecteur dense (sens du texte, modèle multilingue) ;
  - un vecteur sparse BM25 (mots exacts : « article 33 », « RGPD », codes) ;
  - un payload : texte + métadonnées (loi, version, statut, article, titre, url...).

Anti-doublon : l'identifiant de chaque point est dérivé du chunk_id et d'un hash
du texte. Relancer le script ne duplique rien ; un article modifié est mis à jour.
"""
import argparse
import hashlib
import json
import uuid

from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore, RetrievalMode
from qdrant_client import QdrantClient, models

from regtrack.config import ARTICLES_FILE, COLLECTION_NAME, qdrant_location
from regtrack.store import dense_embeddings, sparse_embeddings

# Champs filtrables : index « keyword » pour des filtres rapides
FILTER_FIELDS = ["law", "version", "status", "article", "lang", "celex"]


def load_documents() -> list[Document]:
    docs = []
    with ARTICLES_FILE.open(encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            text = rec.pop("text")
            rec["content_hash"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
            docs.append(Document(page_content=text, metadata=rec))
    return docs


def point_id(doc: Document) -> str:
    """Identifiant stable : même chunk + même texte = même point."""
    key = json.dumps(doc.metadata, sort_keys=True, ensure_ascii=False)
    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))


def existing_ids(client: QdrantClient) -> set[str]:
    """Identifiants déjà présents dans la collection."""
    ids, offset = set(), None
    while True:
        points, offset = client.scroll(COLLECTION_NAME, limit=1000, offset=offset,
                                       with_payload=False, with_vectors=False)
        ids.update(str(p.id) for p in points)
        if offset is None:
            return ids


def create_payload_indexes(client: QdrantClient) -> None:
    for field in FILTER_FIELDS:
        client.create_payload_index(COLLECTION_NAME, field_name=f"metadata.{field}",
                                    field_schema=models.PayloadSchemaType.KEYWORD)


def main() -> None:
    parser = argparse.ArgumentParser(description="Indexation hybride RegTrack")
    parser.add_argument("--recreate", action="store_true", help="reconstruire la collection")
    args = parser.parse_args()

    docs = load_documents()
    if not docs:
        raise SystemExit("Corpus vide : indexation annulée")
    ids = [point_id(d) for d in docs]
    client = QdrantClient(**qdrant_location())

    if args.recreate and client.collection_exists(COLLECTION_NAME):
        client.delete_collection(COLLECTION_NAME)
        print(f"[index] collection '{COLLECTION_NAME}' supprimée")

    if not client.collection_exists(COLLECTION_NAME):
        client.close()  # en mode local, un seul client peut ouvrir le dossier
        store = QdrantVectorStore.from_documents(
            docs, ids=ids,
            embedding=dense_embeddings(),
            sparse_embedding=sparse_embeddings(),
            retrieval_mode=RetrievalMode.HYBRID,
            collection_name=COLLECTION_NAME,
            **qdrant_location(),
        )
        client = store.client
        create_payload_indexes(client)
        print(f"[index] collection créée : {len(docs)} chunks indexés")
    else:
        known = existing_ids(client)
        stale = known - set(ids)          # chunks dont le texte a changé ou disparu
        if stale:
            client.delete(COLLECTION_NAME, points_selector=models.PointIdsList(points=list(stale)))
            print(f"[index] {len(stale)} anciens chunks supprimés")
        new = [(d, i) for d, i in zip(docs, ids) if i not in known]
        if new:
            store = QdrantVectorStore(client=client, collection_name=COLLECTION_NAME,
                                      embedding=dense_embeddings(),
                                      sparse_embedding=sparse_embeddings(),
                                      retrieval_mode=RetrievalMode.HYBRID)
            store.add_documents([d for d, _ in new], ids=[i for _, i in new])
        print(f"[index] {len(new)} nouveaux chunks, {len(docs) - len(new)} déjà indexés")

    total = client.count(COLLECTION_NAME).count
    print(f"[index] total dans '{COLLECTION_NAME}' : {total} points")
    client.close()


if __name__ == "__main__":
    main()

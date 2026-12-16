"""Configuration centrale de RegTrack.

Tous les scripts lisent leurs paramètres ici : le modèle d'embedding et le nom
de la collection sont donc identiques à l'indexation et à la recherche.
"""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
ARTICLES_FILE = PROCESSED_DIR / "articles.jsonl"
BENCHMARK_DIR = ROOT / "benchmark"

# --- Qdrant -----------------------------------------------------------------
# Par défaut : serveur Qdrant sous Docker (docker compose up -d).
# Sans Docker : définir QDRANT_PATH=qdrant_local dans .env (mode embarqué, même API).
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_PATH = os.getenv("QDRANT_PATH", "")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "regtrack")


def qdrant_location() -> dict:
    if QDRANT_PATH:
        return {"path": str(ROOT / QDRANT_PATH)}
    return {"url": QDRANT_URL, "timeout": 120}

# --- Modèles ----------------------------------------------------------------
# Multilingue : le corpus est en français (le MiniLM du TP est anglais).
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)
SPARSE_MODEL = "Qdrant/bm25"
RERANKER_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "openai/gpt-oss-120b")  # juge plus fort que le générateur

# --- Recherche --------------------------------------------------------------
TOP_K = 5            # chunks envoyés au LLM
N_CANDIDATES = 20    # candidats avant reranking

# --- Découpage --------------------------------------------------------------
# Un article = un chunk. Seuls les articles trop longs sont redécoupés.
MAX_CHUNK_CHARS = int(os.getenv("MAX_CHUNK_CHARS", "1500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))


@dataclass(frozen=True)
class Source:
    """Un texte réglementaire dans une version donnée."""
    law: str          # nom court affiché dans les citations
    version: str      # identifiant de version
    date: str         # date d'adoption (ISO)
    celex: str        # identifiant EUR-Lex
    status: str       # "en_vigueur" ou "proposition"
    lang: str = "fr"

    @property
    def url(self) -> str:
        return (f"https://eur-lex.europa.eu/legal-content/{self.lang.upper()}"
                f"/TXT/HTML/?uri=CELEX:{self.celex}")

    @property
    def raw_file(self) -> Path:
        return RAW_DIR / f"{self.celex}_{self.lang}.html"


CORPUS = [
    Source(law="RGPD", version="2016", date="2016-04-27",
           celex="32016R0679", status="en_vigueur"),
    Source(law="AI Act", version="2024", date="2024-06-13",
           celex="32024R1689", status="en_vigueur"),
    Source(law="AI Act", version="2021-proposition", date="2021-04-21",
           celex="52021PC0206", status="proposition"),
]

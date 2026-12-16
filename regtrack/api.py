"""API REST de RegTrack (FastAPI).

Lancement :
    uvicorn regtrack.api:app --reload
Documentation interactive : http://localhost:8000/docs

Les modules lourds (modèles, Qdrant) sont importés à la demande, pour que le démarrage
de l'API et les tests restent instantanés.
"""
import importlib
import os
import logging
from contextlib import asynccontextmanager
from time import perf_counter
from starlette.concurrency import run_in_threadpool
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from regtrack.config import CORPUS

logger = logging.getLogger("uvicorn.error")


def warmup():
    from regtrack.search import retrieve
    importlib.import_module("regtrack.agent")
    started = perf_counter()
    retrieve("Notification d'une violation de données", k=5, status="en_vigueur")
    logger.info("Préchauffage terminé: %.2fs", perf_counter() - started)


@asynccontextmanager
async def lifespan(app):
    if os.getenv("REGTRACK_WARMUP", "0") == "1":
        await run_in_threadpool(warmup)
    yield


app = FastAPI(lifespan=lifespan, title="RegTrack API", version="0.1.0",
              description="Questions sur des textes réglementaires, avec citations. "
                          "Outil d'aide à la lecture, pas un avis juridique.")

UI_FILE = Path(__file__).resolve().parent.parent / "ui" / "index.html"


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(UI_FILE)

class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class CompareRequest(BaseModel):
    law: str = "AI Act"
    article: str = Field(pattern=r"^\d{1,3}$")
    article_new: str | None = Field(default=None, pattern=r"^\d{1,3}$")
    summarize: bool = True
    v_old: str = "2021-proposition"
    v_new: str = "2024"


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/corpus")
def corpus() -> list[dict]:
    return [{"law": s.law, "version": s.version, "date": s.date, "celex": s.celex,
             "status": s.status, "url": s.url} for s in CORPUS]


@app.post("/ask")
def ask(req: AskRequest) -> dict:
    agent = importlib.import_module("regtrack.agent")
    started = perf_counter()
    try:
        out = agent.run(req.question)
    except Exception as exc:
        from groq import RateLimitError
        if isinstance(exc, RateLimitError):
            raise HTTPException(429, "Quota Groq atteint. Réessayez plus tard.") from exc
        raise
    finally:
        logger.info("Requête agent: %.2fs", perf_counter() - started)
    return {"question": req.question, "intent": out.get("intent"),
            "answer": out["answer"], "sources": out["sources"]}


@app.post("/compare")
def compare(req: CompareRequest) -> dict:
    versions = importlib.import_module("regtrack.versions")
    res = versions.compare_versions(req.law, req.article, req.v_old, req.v_new, summarize=req.summarize, article_new=req.article_new)
    if "error" in res:
        raise HTTPException(status_code=404, detail=res["error"])
    return res


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    law: str | None = None
    k: int = Field(default=5, ge=1, le=20)


@app.post("/search")
def search_articles(req: SearchRequest) -> list[dict]:
    from regtrack.search import retrieve, citation

    started = perf_counter()
    filters = {"status": "en_vigueur"}

    if req.law:
        filters["law"] = req.law

    docs = retrieve(
        query=req.query,
        k=req.k,
        **filters
    )

    results = [
        {
            "citation": citation(doc),
            "title": doc.metadata.get("article_title", ""),
            "law": doc.metadata["law"],
            "version": doc.metadata["version"],
            "article": doc.metadata["article"],
            "url": doc.metadata.get("url", ""),
            "text": doc.page_content,
        }
        for doc in docs
    ]

    logger.info(
        "Recherche documentaire : %.2fs",
        perf_counter() - started
    )

    return results

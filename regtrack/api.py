"""API REST de RegTrack (FastAPI).

Lancement :
    uvicorn regtrack.api:app --reload
Documentation interactive : http://localhost:8000/docs

Les modules lourds (modèles, Qdrant) sont importés à la demande, pour que le démarrage
de l'API et les tests restent instantanés.
"""
import importlib
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from regtrack.config import CORPUS

app = FastAPI(title="RegTrack API", version="0.1.0",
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
    article: str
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
    out = agent.run(req.question)
    return {"question": req.question, "intent": out.get("intent"),
            "answer": out["answer"], "sources": out["sources"]}


@app.post("/compare")
def compare(req: CompareRequest) -> dict:
    versions = importlib.import_module("regtrack.versions")
    res = versions.compare_versions(req.law, req.article, req.v_old, req.v_new)
    if "error" in res:
        raise HTTPException(status_code=404, detail=res["error"])
    return res
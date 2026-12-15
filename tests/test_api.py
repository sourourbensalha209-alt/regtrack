import sys
from types import SimpleNamespace

from fastapi.testclient import TestClient

from regtrack import api

client = TestClient(api.app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_corpus_contient_le_rgpd():
    laws = {c["law"] for c in client.get("/corpus").json()}
    assert "RGPD" in laws


def test_ask_renvoie_reponse_et_sources(monkeypatch):
    fake = {"intent": "answer", "answer": "Réponse test",
            "sources": [{"n": 1, "citation": "RGPD (2016), art. 33", "title": "Notification"}]}
    monkeypatch.setitem(sys.modules, "regtrack.agent", SimpleNamespace(run=lambda q: fake))
    res = client.post("/ask", json={"question": "Délai de notification ?"})
    assert res.status_code == 200
    assert res.json()["sources"][0]["citation"] == "RGPD (2016), art. 33"


def test_ask_refuse_question_vide():
    assert client.post("/ask", json={"question": ""}).status_code == 422
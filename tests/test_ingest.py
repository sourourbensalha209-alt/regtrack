"""Tests du découpage article par article (sans réseau)."""
from regtrack.config import Source
from regtrack.ingest import build_chunks, chunk_paragraphs, html_to_lines, split_articles

FAKE_HTML = """
<html><body>
<p>considérant (1) ... comme prévu à l'article 2 ...</p>
<p class="ti-art">Article premier</p>
<p class="sti-art">Objet</p>
<p>1. Le présent texte fixe des règles de test.</p>
<p>2. Il s'applique aux exemples.</p>
<p class="ti-art">Article 2</p>
<p class="sti-art">Champ d'application</p>
<p>Le présent texte s'applique partout.</p>
<p>Fait à Bruxelles, le 1er janvier 2000.</p>
<p>ANNEXE I</p>
<p>Article 3</p>
</body></html>
"""

SOURCE = Source(law="TEST", version="v1", date="2000-01-01",
                celex="00000X0000", status="en_vigueur")


def test_split_articles_finds_headers_and_titles():
    articles = split_articles(html_to_lines(FAKE_HTML))
    assert [a["article"] for a in articles] == ["1", "2"]   # "premier" -> "1", annexe ignorée
    assert articles[0]["title"] == "Objet"
    assert articles[1]["body"] == ["Le présent texte s'applique partout."]


def test_inline_article_mention_is_not_a_header():
    articles = split_articles(html_to_lines(FAKE_HTML))
    assert all("considérant" not in " ".join(a["body"]) for a in articles)


def test_chunk_paragraphs_never_exceeds_max_by_much():
    paras = ["a" * 400] * 10
    chunks = chunk_paragraphs(paras, max_chars=1000, overlap=0)
    assert len(chunks) == 5
    assert all(len(c) <= 1000 for c in chunks)


def test_build_chunks_keeps_metadata_and_header():
    articles = split_articles(html_to_lines(FAKE_HTML))
    records = build_chunks(SOURCE, articles)
    first = records[0]
    assert first["chunk_id"] == "00000X0000_art1_1"
    assert first["law"] == "TEST" and first["version"] == "v1"
    assert first["text"].startswith("TEST (v1) - Article 1 - Objet")

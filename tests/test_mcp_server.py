from regtrack.mcp_server import fetch_official_text, list_corpus


def test_list_corpus_contient_les_trois_textes():
    laws = {(c["law"], c["version"]) for c in list_corpus()}
    assert ("RGPD", "2016") in laws
    assert ("AI Act", "2021-proposition") in laws


def test_fetch_celex_inconnu():
    res = fetch_official_text("00000000")
    assert "error" in res
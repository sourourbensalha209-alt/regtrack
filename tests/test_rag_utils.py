"""Tests des fonctions pures (sans LLM, sans Qdrant)."""
from regtrack.utils import cited_numbers, diff_articles


def test_cited_numbers_keeps_valid_unique_in_order():
    text = "Délai de 72 heures [2]. Exceptions [2][1]. Hors limite [9]."
    assert cited_numbers(text, n_docs=3) == [2, 1]


def test_diff_articles_detects_added_sentence():
    old = "Les pratiques suivantes sont interdites. La notation sociale."
    new = "Les pratiques suivantes sont interdites. La notation sociale. La police prédictive."
    res = diff_articles(old, new)
    assert res["added"] == ["La police prédictive."]
    assert res["removed"] == []
    assert 0 < res["similarity"] < 1

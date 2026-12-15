from regtrack.agent import detect_intent


def test_question_simple():
    assert detect_intent("Quel est le délai de notification d'une violation ?") == ("answer", None)


def test_comparaison_avec_article():
    assert detect_intent("Qu'est-ce qui a changé à l'article 5 entre les versions ?") == ("compare", "5")


def test_comparaison_sans_article_reste_reponse():
    assert detect_intent("Qu'est-ce qui a changé entre les versions ?") == ("answer", None)
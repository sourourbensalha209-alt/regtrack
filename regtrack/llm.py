"""Modèles de langage (Groq) : générateur et juge."""
from functools import lru_cache

from langchain_groq import ChatGroq

from regtrack.config import JUDGE_MODEL, LLM_MODEL


@lru_cache
def get_llm(model: str = LLM_MODEL) -> ChatGroq:
    # temperature=0 : réponses factuelles et reproductibles (pas de créativité en RAG)
    return ChatGroq(model=model, temperature=0, max_retries=2, timeout=60)


def get_judge() -> ChatGroq:
    """Juge d'évaluation : un modèle différent et plus fort que le générateur."""
    return get_llm(JUDGE_MODEL)

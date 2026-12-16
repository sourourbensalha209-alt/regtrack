"""Agent LangGraph : comprend la question, puis choisit entre réponse RAG et comparaison de versions."""
import re
import os
from typing import Optional, TypedDict

from langgraph.graph import END, StateGraph

from regtrack.rag import answer as rag_answer
from regtrack.versions import compare_versions

DISCLAIMER = "⚠️ Outil d'aide à la lecture, pas un avis juridique."

# Seul texte du corpus disponible en deux versions
COMPARE_LAW = "AI Act"
V_OLD, V_NEW = "2021-proposition", "2024"

COMPARE_PATTERN = re.compile(r"(chang|différen|compar|évolu|evolu|proposition|versions?)", re.IGNORECASE)
ARTICLE_PATTERN = re.compile(r"\bart(?:icle)?\.?\s*(\d+)", re.IGNORECASE)


class AgentState(TypedDict, total=False):
    question: str
    intent: str            # "answer" ou "compare"
    article: Optional[str]
    answer: str
    sources: list


def detect_intent(question: str) -> tuple[str, Optional[str]]:
    """Renvoie (intention, numéro d'article). Une comparaison exige un article identifiable."""
    match = ARTICLE_PATTERN.search(question)
    article = match.group(1) if match else None
    if COMPARE_PATTERN.search(question) and article and not re.search(r"RGPD|GDPR", question, re.I):
        return "compare", article
    return "answer", article


def understand(state: AgentState) -> AgentState:
    intent, article = detect_intent(state["question"])
    return {"intent": intent, "article": article}


def route(state: AgentState) -> str:
    return state["intent"]


def answer_node(state: AgentState) -> AgentState:
    result = rag_answer(state["question"])
    return {"answer": result["answer"], "sources": result["cited"]}


def compare_node(state: AgentState) -> AgentState:
    article = state["article"]
    numbers = ARTICLE_PATTERN.findall(state["question"])
    args = dict(law=COMPARE_LAW, article=article, v_old=V_OLD, v_new=V_NEW,
                article_new=numbers[1] if len(numbers) > 1 else None)
    if os.getenv("REGTRACK_USE_MCP", "0") == "1":
        from regtrack.mcp_client import compare_via_mcp
        res = compare_via_mcp(**args)
    else:
        res = compare_versions(**args)
    if "error" in res:
        # article absent d'une des versions (ex. renumérotation) : on retombe sur une réponse RAG classique
        result = rag_answer(state["question"])
        note = f"({res['error']}. Réponse basée sur la recherche classique.)\n\n"
        return {"answer": note + result["answer"], "sources": result["cited"]}

    sources = [
        {"n": i, "citation": f"{COMPARE_LAW} ({art['version']}), art. {art['article']}",
         "title": art["title"], "url": art["url"]}
        for i, art in enumerate([res["old"], res["new"]], start=1)
    ]
    return {"answer": res["summary"], "sources": sources}


def finalize(state: AgentState) -> AgentState:
    return {"answer": f"{state['answer']}\n\n{DISCLAIMER}"}


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("understand", understand)
    graph.add_node("answer", answer_node)
    graph.add_node("compare", compare_node)
    graph.add_node("finalize", finalize)

    graph.set_entry_point("understand")
    graph.add_conditional_edges("understand", route, {"answer": "answer", "compare": "compare"})
    graph.add_edge("answer", "finalize")
    graph.add_edge("compare", "finalize")
    graph.add_edge("finalize", END)
    return graph.compile()


def run(question: str) -> dict:
    return build_graph().invoke({"question": question})


if __name__ == "__main__":
    import sys

    out = run(" ".join(sys.argv[1:]) or "Quel est le délai de notification d'une violation de données ?")
    print(out["answer"])
    print("\nSources :")
    for s in out["sources"]:
        print(f"  [{s['n']}] {s['citation']} - {s.get('title', '')}")
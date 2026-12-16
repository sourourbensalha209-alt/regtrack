"""Étape 3 : chaîne RAG avec citations d'articles.

Usage :
    python -m regtrack.rag "Quel est le délai de notification d'une violation de données ?"

Principes :
  - par défaut, on ne cherche que dans les textes EN VIGUEUR (filtre status) :
    une proposition de 2021 ne doit pas répondre à une question sur le droit actuel ;
  - chaque extrait est numéroté [1], [2]... dans le prompt, et le LLM doit citer
    ces numéros : on peut donc vérifier quelles sources il a réellement utilisées ;
  - si l'information n'est pas dans les extraits, le LLM répond « Je ne sais pas ».
"""
import argparse
import re

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from regtrack.config import TOP_K
from regtrack.llm import get_llm
from regtrack.search import citation, retrieve
from regtrack.utils import cited_numbers

DISCLAIMER = "RegTrack aide à lire les textes ; ses réponses ne constituent pas un avis juridique."

PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "Tu es RegTrack, un assistant qui répond à des questions sur des textes réglementaires "
     "européens (RGPD, AI Act).\n"
     "Règles :\n"
     "1. Réponds UNIQUEMENT à partir des extraits numérotés ci-dessous.\n"
     "2. Après chaque affirmation, cite l'extrait utilisé avec son numéro entre crochets, "
     "par exemple [1] ou [2][3].\n"
     "3. Si les extraits ne contiennent pas la réponse, réponds exactement : "
     "\"Je ne sais pas : les articles trouvés ne permettent pas de répondre.\"\n"
     "4. Réponds en français, de façon claire et concise.\n\n"
     "Extraits :\n{context}"),
    ("human", "{question}"),
])

_chain = None


def get_chain():
    global _chain
    if _chain is None:
        _chain = PROMPT | get_llm() | StrOutputParser()
    return _chain


def format_docs(docs: list[Document]) -> str:
    """Numérote chaque extrait et indique sa source, pour que le LLM puisse citer."""
    return "\n\n".join(f"[{i}] {citation(d)} - {d.metadata.get('article_title', '')}\n"
                       f"{d.page_content}" for i, d in enumerate(docs, start=1))




def source_info(doc: Document, n: int) -> dict:
    m = doc.metadata
    return {"n": n, "citation": citation(doc), "title": m.get("article_title", ""),
            "law": m["law"], "version": m["version"], "article": m["article"],
            "chunk_id": m["chunk_id"], "url": m.get("url", ""), "text": doc.page_content}


def answer(question: str, k: int = TOP_K, mode: str = "hybrid", rerank: bool = True,
           only_in_force: bool = True, **filters) -> dict:
    """Pipeline complet : recherche -> prompt numéroté -> réponse citée."""
    if only_in_force and "version" not in filters:
        filters.setdefault("status", "en_vigueur")
    docs = retrieve(question, k=k, mode=mode, rerank=rerank, **filters)
    if not docs:
        return {"question": question, "answer": "Je ne sais pas : aucun article trouvé.",
                "sources": [], "cited": [], "contexts": []}

    text = get_chain().invoke({"context": format_docs(docs), "question": question})
    cited = cited_numbers(text, len(docs))
    invalid = any(not 1 <= int(n) <= len(docs) for n in re.findall(r"\[(\d+)\]", text))
    if invalid or not cited:
        text = "Je ne sais pas : aucune réponse avec citations valides n’a pu être produite."
        cited = []
    return {
        "question": question,
        "answer": text,
        "sources": [source_info(d, i) for i, d in enumerate(docs, start=1)],
        "cited": [source_info(docs[n - 1], n) for n in cited],   # sources réellement utilisées
        "contexts": [d.page_content for d in docs],             # pour Ragas
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Question à RegTrack")
    parser.add_argument("question")
    parser.add_argument("--law")
    parser.add_argument("--no-rerank", action="store_true")
    args = parser.parse_args()

    result = answer(args.question, rerank=not args.no_rerank, law=args.law)
    print(result["answer"], "\n")
    print("Sources citées :")
    for s in result["cited"]:
        print(f"  [{s['n']}] {s['citation']} - {s['title']}")
    print(f"\n{DISCLAIMER}")


if __name__ == "__main__":
    main()

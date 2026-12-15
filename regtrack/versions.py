"""Comparaison de deux versions d'un même article.

Usage :
    python -m regtrack.versions "AI Act" 5 2021-proposition 2024

Limite connue : on compare les articles portant le même numéro. Entre la proposition
de 2021 et le texte final de 2024, certains articles ont été renumérotés (ex. les
obligations de transparence : art. 52 en 2021, art. 50 en 2024).
"""
import argparse

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from qdrant_client import models

from regtrack.config import COLLECTION_NAME
from regtrack.llm import get_llm
from regtrack.store import get_store
from regtrack.utils import diff_articles


def get_article(law: str, version: str, article: str) -> dict | None:
    """Texte complet d'un article (tous ses chunks, dans l'ordre) + métadonnées."""
    flt = models.Filter(must=[
        models.FieldCondition(key="metadata.law", match=models.MatchValue(value=law)),
        models.FieldCondition(key="metadata.version", match=models.MatchValue(value=version)),
        models.FieldCondition(key="metadata.article", match=models.MatchValue(value=str(article))),
    ])
    points, _ = get_store().client.scroll(COLLECTION_NAME, scroll_filter=flt, limit=50,
                                          with_payload=True, with_vectors=False)
    if not points:
        return None
    parts = sorted(points, key=lambda p: p.payload["metadata"]["part"])
    meta = parts[0].payload["metadata"]
    # chaque chunk commence par une ligne d'en-tête « Loi (version) - Article N - Titre »
    body = "\n".join(p.payload["page_content"].split("\n", 1)[-1] for p in parts)
    return {"law": law, "version": version, "article": str(article),
            "title": meta.get("article_title", ""), "url": meta.get("url", ""), "text": body}






SUMMARY_PROMPT = ChatPromptTemplate.from_template(
    "Compare deux versions de l'article {article} du texte « {law} ».\n"
    "Version {v_old} :\n{old}\n\nVersion {v_new} :\n{new}\n\n"
    "En français, liste en 3 à 6 puces les changements de fond (ajouts, suppressions, "
    "modifications de règles ou de seuils). N'invente rien : appuie-toi uniquement sur ces "
    "deux textes. Termine par une phrase de synthèse.")


def compare_versions(law: str, article: str, v_old: str, v_new: str,
                     summarize: bool = True) -> dict:
    old, new = get_article(law, v_old, article), get_article(law, v_new, article)
    missing = [v for v, art in [(v_old, old), (v_new, new)] if art is None]
    if missing:
        return {"error": f"Article {article} introuvable dans {law}, version(s) : "
                         f"{', '.join(missing)}"}
    result = {"law": law, "article": str(article),
              "old": old, "new": new, **diff_articles(old["text"], new["text"])}
    if summarize:
        chain = SUMMARY_PROMPT | get_llm() | StrOutputParser()
        result["summary"] = chain.invoke({"law": law, "article": article,
                                          "v_old": v_old, "old": old["text"],
                                          "v_new": v_new, "new": new["text"]})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Comparer deux versions d'un article")
    parser.add_argument("law")
    parser.add_argument("article")
    parser.add_argument("v_old")
    parser.add_argument("v_new")
    args = parser.parse_args()

    res = compare_versions(args.law, args.article, args.v_old, args.v_new)
    if "error" in res:
        print(res["error"])
        return
    print(f"{args.law}, art. {args.article} : {res['old']['title'] or '(sans titre)'} "
          f"-> {res['new']['title']}")
    print(f"Similarité : {res['similarity']:.0%} | "
          f"{len(res['removed'])} phrases retirées, {len(res['added'])} ajoutées\n")
    print(res["summary"])


if __name__ == "__main__":
    main()

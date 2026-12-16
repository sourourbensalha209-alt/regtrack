"""Comparaison de deux versions d'un même article.

Usage :
    python -m regtrack.versions "AI Act" 5 2021-proposition 2024

Limite connue : on compare les articles portant le même numéro. Entre la proposition
de 2021 et le texte final de 2024, certains articles ont été renumérotés (ex. les
obligations de transparence : art. 52 en 2021, art. 50 en 2024).
"""
import argparse

from groq import RateLimitError, APIConnectionError, APITimeoutError

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from qdrant_client import models

from regtrack.config import COLLECTION_NAME, CHUNK_OVERLAP
from regtrack.llm import get_llm
from regtrack.store import get_client
from regtrack.utils import diff_articles



def get_article(law: str, version: str, article: str) -> dict | None:
    """Reconstruit un article complet en supprimant les chevauchements entre chunks."""
    flt = models.Filter(must=[
        models.FieldCondition(
            key="metadata.law",
            match=models.MatchValue(value=law)
        ),
        models.FieldCondition(
            key="metadata.version",
            match=models.MatchValue(value=version)
        ),
        models.FieldCondition(
            key="metadata.article",
            match=models.MatchValue(value=str(article))
        ),
    ])

    points, offset = [], None
    client = get_client()
    while True:
        batch, offset = client.scroll(COLLECTION_NAME, scroll_filter=flt,
                                      limit=100, offset=offset, with_payload=True,
                                      with_vectors=False)
        points.extend(batch)
        if offset is None:
            break

    if not points:
        return None

    parts = sorted(
        points,
        key=lambda p: p.payload["metadata"]["part"]
    )

    meta = parts[0].payload["metadata"]
    expected = meta.get("n_parts", len(parts))
    if [p.payload["metadata"]["part"] for p in parts] != list(range(1, expected + 1)):
        raise ValueError("Index incomplet ou dupliqué : relancer index --recreate")
    body = ""

    for point in parts:
        content = point.payload["page_content"]
        part_text = content.split("\n", 1)[-1]

        if body:
            max_overlap = min(point.payload["metadata"].get("overlap_chars", CHUNK_OVERLAP), len(body), len(part_text))

            for size in range(max_overlap, 0, -1):
                if body.endswith(part_text[:size]):
                    part_text = part_text[size:].lstrip("\n")
                    break

            body += "\n" + part_text
        else:
            body = part_text

    return {
        "law": law,
        "version": version,
        "article": str(article),
        "title": meta.get("article_title", ""),
        "url": meta.get("url", ""),
        "text": body
    }









SUMMARY_PROMPT = ChatPromptTemplate.from_template(
    """Tu es un assistant spécialisé dans la comparaison fidèle de textes réglementaires européens.

Compare les deux versions de l'article {article} du texte « {law} ».

VERSION ANCIENNE ({v_old}) :
{old}

VERSION NOUVELLE ({v_new}) :
{new}

RÈGLES OBLIGATOIRES :

1. Réponds exclusivement en français.
2. Analyse attentivement les deux textes avant de rédiger.
3. Vérifie chaque point, sous-point et paragraphe dans les deux versions.
4. N'oublie aucun changement important, notamment les nouveaux points ajoutés.
5. Distingue clairement :
   - Modification : une disposition existe dans les deux versions, mais son contenu change.
   - Ajout : une disposition apparaît uniquement dans la nouvelle version.
   - Suppression : une disposition présente dans l'ancienne version disparaît.
6. Fais correspondre les dispositions selon leur contenu, et pas uniquement selon leur numéro.
7. Signale explicitement les changements de numérotation.
8. Cite de courts extraits exacts des deux versions pour justifier chaque changement.
9. Vérifie précisément les nombres, dates, délais, exceptions et références juridiques.
10. Ne confonds jamais une durée de peine encourue, un seuil de peine, une durée d'autorisation ou un délai administratif.
11. N'invente aucune sanction, obligation, exception ou conséquence juridique.
12. Ne présente jamais une interprétation comme une disposition explicitement écrite.
13. Si un passage est incomplet, ambigu ou absent des textes fournis, indique-le.
14. Si tu ne peux pas vérifier une information dans les textes, ne l'affirme pas.
15. Vérifie que le texte de chaque version semble complet avant de comparer. Si un texte est tronqué ou incomplet, signale cette limite.
16. Effectue une vérification finale : compare chaque point et paragraphe des deux versions avec les changements annoncés. Aucun ajout ou changement important ne doit être omis.
17. Présente entre 4 et 8 changements importants si le contenu le permet. Ne crée pas de changements artificiels pour atteindre ce nombre.

FORMAT DE RÉPONSE :

### Changements principaux

Pour chaque changement :

- **Type :** Ajout / Suppression / Modification
- **Référence :** point ou paragraphe concerné dans chaque version.
- **Ancienne version :** formulation exacte ou résumé fidèle.
- **Nouvelle version :** formulation exacte ou résumé fidèle.
- **Explication :** différence précise entre les deux dispositions.

### Éléments inchangés
Mentionne brièvement les dispositions importantes qui restent identiques, si cela est utile.

### Synthèse
Présente les évolutions essentielles sans ajouter d'interprétation juridique.

La fidélité aux textes prime sur la longueur du résumé.
Ne complète jamais les textes avec des connaissances externes.
"""
)




def compare_versions(law: str, article: str, v_old: str, v_new: str,
                     summarize: bool = True, article_new: str | None = None) -> dict:
    old, new = get_article(law, v_old, article), get_article(law, v_new, article_new or article)
    missing = [v for v, art in [(v_old, old), (v_new, new)] if art is None]
    if missing:
        return {"error": f"Article {article} introuvable dans {law}, version(s) : "
                         f"{', '.join(missing)}"}
    result = {"law": law, "article": str(article),
              "old": old, "new": new, **diff_articles(old["text"], new["text"])}
    if summarize:
        try:
            chain = SUMMARY_PROMPT | get_llm() | StrOutputParser()
            result["summary"] = chain.invoke({"law": law, "article": f"{article} → {article_new or article}",
                                              "v_old": v_old, "old": old["text"],
                                              "v_new": v_new, "new": new["text"]})
            result["summary_status"] = "generated"
        except (RateLimitError, APIConnectionError, APITimeoutError):
            result["summary"] = "Résumé IA temporairement indisponible. Les différences textuelles restent disponibles."
            result["summary_status"] = "unavailable"
    else:
        result["summary_status"] = "not_requested"
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Comparer deux versions d'un article")
    parser.add_argument("law")
    parser.add_argument("article")
    parser.add_argument("v_old")
    parser.add_argument("v_new")
    parser.add_argument("--article-new")
    parser.add_argument("--no-summary", action="store_true")
    args = parser.parse_args()

    res = compare_versions(args.law, args.article, args.v_old, args.v_new, summarize=not args.no_summary, article_new=args.article_new)
    if "error" in res:
        print(res["error"])
        return
    print(f"{args.law}, art. {args.article} : {res['old']['title'] or '(sans titre)'} "
          f"-> {res['new']['title']}")
    print(f"Similarité : {res['similarity']:.0%} | "
          f"{len(res['removed'])} phrases retirées, {len(res['added'])} ajoutées\n")
    print(res.get("summary", res["added"]))


if __name__ == "__main__":
    main()

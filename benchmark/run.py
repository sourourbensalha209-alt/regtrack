"""Benchmark RegTrack : qualité de la recherche, des citations et de la comparaison.

Usage (depuis la racine du projet, venv actif) :
    python benchmark/run.py --skip-answers     # recherche seule : rapide, sans LLM
    python benchmark/run.py                    # complet : un appel LLM par question
"""
import argparse
import difflib
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.stdout.reconfigure(encoding="utf-8")

ART_RE = re.compile(r"\b[Aa]rt(?:icles?|\.)\s*((?:\d+\s*(?:,|et|and|ou)?\s*)+)")
SRC_RE = re.compile(r"art\.\s*(\w+)")
COMPARE_CASES = ["5", "6", "9", "10", "13", "14"]  # articles de l'AI Act censés avoir changé


def cited_articles(text: str) -> set[str]:
    """Numéros d'articles cités dans le texte de la réponse (« article 26 », « articles 16, 25 et 26 »)."""
    nums: set[str] = set()
    for m in ART_RE.finditer(text or ""):
        nums.update(re.findall(r"\d+", m.group(1)))
    return nums


def source_articles(sources: list) -> set[str]:
    out: set[str] = set()
    for s in sources or []:
        m = SRC_RE.search(str(s.get("citation", "")))
        if m:
            out.add(m.group(1))
    return out


def bench_retrieval(items: list, k: int, mode="hybrid", rerank=True) -> dict:
    from regtrack.search import retrieve

    rows = []
    for it in items:
        docs = retrieve(it["question"], k=k, mode=mode, rerank=rerank, status="en_vigueur")
        found = [(d.metadata["law"], d.metadata["version"], str(d.metadata["article"])) for d in docs]
        want = {(it["law"], it["version"], str(a)) for a in it["expected"]}
        rank = next((i for i, f in enumerate(found, 1) if f in want), None)
        rows.append({"id": it["id"], "question": it["question"], "expected": it["expected"],
                     "rank": rank, "recall": len(set(found) & want) / len(want), "retrieved": [f"{l} ({v}) art. {a}" for l, v, a in found]})
        print(f"  [{it['id']:>2}] rang={rank or '-'}  attendu={it['expected']}")
    n = len(rows)
    hit = lambda m: sum(1 for r in rows if r["rank"] and r["rank"] <= m) / n
    summary = {"n": n, "k": k, "hit@1": hit(1), "hit@3": hit(3), f"hit@{k}": hit(k),
               f"recall@{k}": sum(r["recall"] for r in rows) / n, "mrr": sum(1 / r["rank"] for r in rows if r["rank"]) / n}
    return {"summary": summary, "rows": rows}


def bench_answers(items: list, pause: float) -> dict:
    from regtrack.rag import answer

    rows = []
    for it in items:
        try:
            res = answer(it["question"])
        except Exception as e:  # limite de débit du LLM, réseau, etc.
            rows.append({"id": it["id"], "error": str(e)[:200]})
            print(f"  [{it['id']:>2}] ERREUR : {str(e)[:100]}")
            continue
        key = lambda s: f"{s['law']}|{s['version']}|{s['article']}"
        cited = {key(s) for s in res["cited"]}
        src = {key(s) for s in res["sources"]}
        want = {f"{it['law']}|{it['version']}|{a}" for a in it["expected"]}
        rows.append({"id": it["id"], "question": it["question"], "expected": it["expected"],
                     "cited": sorted(cited), "sources": sorted(src),
                     "invented": sorted(cited - src),
                     "answer_hit": bool(cited & want), "source_hit": bool(src & want)})
        print(f"  [{it['id']:>2}] cités={sorted(cited)} inventés={sorted(cited - src)}")
        time.sleep(pause)
    ok = [r for r in rows if "error" not in r]
    with_cites = [r for r in ok if r["cited"]]
    summary = {
        "n": len(rows), "errors": len(rows) - len(ok),
        "source_hit": sum(r["source_hit"] for r in ok) / len(ok) if ok else 0,
        "answer_hit": sum(r["answer_hit"] for r in ok) / len(ok) if ok else 0,
        "with_explicit_citation": len(with_cites),
        "citation_precision": (sum(1 - len(r["invented"]) / len(r["cited"]) for r in with_cites)
                               / len(with_cites)) if with_cites else None,
        "answers_with_invented": sum(1 for r in with_cites if r["invented"]),
    }
    return {"summary": summary, "rows": rows}


def bench_compare() -> dict:
    from regtrack.versions import compare_versions

    rows = []
    for art in COMPARE_CASES:
        res = compare_versions("AI Act", art, "2021-proposition", "2024", summarize=False)
        if "error" in res:
            rows.append({"article": art, "status": "absent", "detail": res["error"]})
            continue
        a, b = res["old"]["text"].split(), res["new"]["text"].split()
        ratio = difflib.SequenceMatcher(None, a, b).ratio()
        rows.append({"article": art, "status": "ok", "similarity": round(ratio, 3),
                     "changed": ratio < 0.98})
    found = [r for r in rows if r["status"] == "ok"]
    summary = {"n": len(rows), "found_in_both": len(found),
               "detected_changed": sum(r["changed"] for r in found)}
    return {"summary": summary, "rows": rows}


def report(ret: dict, ans: dict | None, cmp_: dict) -> str:
    s, k = ret["summary"], ret["summary"]["k"]
    L = ["# Résultats du benchmark RegTrack", "",
         f"## 1. Recherche ({s['n']} questions, top-{k})", "",
         "| Métrique | Valeur |", "|---|---|",
         f"| hit@1 | {s['hit@1']:.0%} |", f"| hit@3 | {s['hit@3']:.0%} |",
         f"| hit@{k} | {s[f'hit@{k}']:.0%} |", f"| MRR | {s['mrr']:.2f} |", f"| Recall@{k} | {s[f'recall@{k}']:.2%} |", "",
         "| # | Attendu | Rang | Premiers résultats |", "|---|---|---|---|"]
    for r in ret["rows"]:
        L.append(f"| {r['id']} | {', '.join(map(str, r['expected']))} | {r['rank'] or '✗'} | "
                 f"{'; '.join(r['retrieved'][:3])} |")
    if ans:
        a = ans["summary"]
        prec = f"{a['citation_precision']:.0%}" if a["citation_precision"] is not None else "n/a"
        L += ["", "## 2. Réponses et citations du LLM", "",
              "| Métrique | Valeur |", "|---|---|",
              f"| Questions traitées (erreurs LLM) | {a['n'] - a['errors']} ({a['errors']}) |",
              f"| Article attendu présent dans les sources | {a['source_hit']:.0%} |",
              f"| Article attendu cité dans la réponse | {a['answer_hit']:.0%} |",
              f"| Réponses citant explicitement un article | {a['with_explicit_citation']} |",
              f"| Exactitude des citations (cités ∩ sources / cités) | {prec} |",
              f"| Réponses citant un article absent des sources | {a['answers_with_invented']} |", "",
              "| # | Cités | Sources | Inventés |", "|---|---|---|---|"]
        for r in ans["rows"]:
            if "error" in r:
                L.append(f"| {r['id']} | erreur | | |")
            else:
                L.append(f"| {r['id']} | {', '.join(r['cited']) or '-'} | {', '.join(r['sources'])} | "
                         f"{', '.join(r['invented']) or '-'} |")
    c = cmp_["summary"]
    L += ["", "## 3. Comparaison de versions (AI Act, 2021 → 2024)", "",
          f"{c['found_in_both']}/{c['n']} articles présents dans les deux versions, "
          f"{c['detected_changed']} détectés comme modifiés.", "",
          "| Article | Statut | Similarité | Modifié |", "|---|---|---|---|"]
    for r in cmp_["rows"]:
        if r["status"] == "ok":
            L.append(f"| {r['article']} | ok | {r['similarity']} | {'oui' if r['changed'] else 'non'} |")
        else:
            L.append(f"| {r['article']} | absent | | |")
    return "\n".join(L) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description="Benchmark RegTrack")
    p.add_argument("--k", type=int, default=5)
    p.add_argument("--limit", type=int, help="ne traiter que les N premières questions")
    p.add_argument("--skip-answers", action="store_true", help="ne pas appeler le LLM")
    p.add_argument("--pause", type=float, default=2.0, help="secondes entre deux appels LLM")
    p.add_argument("--variants", action="store_true")
    args = p.parse_args()
    if args.k < 3 or (args.limit is not None and args.limit < 1):
        p.error("k >= 3 et limit >= 1 requis")

    items = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    if args.limit:
        items = items[:args.limit]

    print("1/3 Recherche")
    ret = bench_retrieval(items, args.k)
    ans = None
    if not args.skip_answers:
        print("2/3 Réponses du LLM")
        ans = bench_answers(items, args.pause)
    print("3/3 Comparaison de versions")
    cmp_ = bench_compare()

    variants = {}
    if args.variants:
        for mode, rerank in [("dense", False), ("sparse", False), ("hybrid", False)]:
            variants[mode] = bench_retrieval(items, args.k, mode, rerank)["summary"]
    md = report(ret, ans, cmp_)
    if variants:
        md += "\n## Variantes sans reranking\n\n" + "\n".join(f"- {m}: {v}" for m,v in variants.items()) + "\n"
    readme = HERE.parent / "README.md"
    marker = "<!-- BENCHMARK_AUTO -->"
    readme.write_text(readme.read_text(encoding="utf-8").split(marker)[0].rstrip() + "\n\n" + marker + "\n" + md, encoding="utf-8")
    (HERE / "results.md").write_text(md, encoding="utf-8")
    (HERE / "results.json").write_text(
        json.dumps({"retrieval": ret, "answers": ans, "compare": cmp_, "variants": variants}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print("\n" + md)


if __name__ == "__main__":
    main()
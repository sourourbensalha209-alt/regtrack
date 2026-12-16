
"""Evaluation de la generation : fidelite, pertinence et citations.

Usage : python -m regtrack.eval_generation [--limit N]
"""

import argparse
import json
import re
import statistics

import time
from groq import RateLimitError

from langchain_groq import ChatGroq

from regtrack.config import BENCHMARK_DIR, JUDGE_MODEL
from regtrack.rag import answer as rag_answer


JUDGE = ChatGroq(model=JUDGE_MODEL, temperature=0)

PROMPT = """Tu es un evaluateur strict.

Critere a evaluer :
{criterion}

Question :
{question}

Contexte reglementaire :
{context}

Reponse a evaluer :
{answer}

Reponse de reference (si disponible) :
{reference}

Attribue un score entre 0 et 1.
Si aucune reference n'est fournie, evalue la pertinence par rapport a la question
et au contexte.

Reponds uniquement avec un JSON :
{{"score": 0.0, "raison": "explication courte"}}
"""

CRITERIA = {
    "fidelite": (
        "La reponse est-elle fidele au contexte ? "
        "Penalise toute information inventee ou non justifiee."
    ),
    "pertinence": (
        "La reponse repond-elle directement et completement "
        "a la question posee ?"
    ),
}


def judge(criterion, question, context, answer, reference=""):
    prompt = PROMPT.format(
        criterion=CRITERIA[criterion],
        question=question,
        context=context,
        answer=answer,
        reference=reference or "Aucune reference fournie."
    )

    for attempt in range(5):
        try:
            output = JUDGE.invoke(prompt).content
            match = re.search(r"\{.*\}", output, re.S)

            if not match:
                print("Attention : reponse du juge non exploitable.")
                return None

            score = float(json.loads(match.group())["score"])
            return max(0.0, min(1.0, score))

        except RateLimitError:
            if attempt == 4:
                print("Limite Groq atteinte apres 5 tentatives.")
                return None

            wait = 5 * (attempt + 1)
            print(f"Limite Groq : nouvelle tentative dans {wait}s...")
            time.sleep(wait)

        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            print("Attention : score du juge invalide.")
            return None


def citation_accuracy(cited, expected):
    """Part des citations correspondant aux articles attendus."""
    if not cited:
        return 0.0

    expected_numbers = {str(article) for article in expected}
    correct = 0

    for citation in cited:
        text = citation.get("citation", "")
        match = re.search(r"(?:art\.?|article)\s*(\d+)", text, re.I)

        if match and match.group(1) in expected_numbers:
            correct += 1

    return correct / len(cited)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    questions_file = BENCHMARK_DIR / "questions.json"

    with questions_file.open(encoding="utf-8") as file:
        rows = json.load(file)

    if args.limit:
        rows = rows[:args.limit]

    results = {
        "fidelite": [],
        "pertinence": [],
        "citations": []
    }

    for index, row in enumerate(rows, start=1):
        question = row["question"]
        expected = row.get("expected", row.get("expected_articles", []))

        print(f"\n[{index}/{len(rows)}] {question}")

        output = rag_answer(question)

        context = "\n\n".join(
            source.get("text", source.get("citation", ""))
            for source in output.get("sources", [])
        )

        for criterion in ("fidelite", "pertinence"):
            score = judge(
                criterion,
                question,
                context,
                output["answer"],
                row.get("reference_answer", "")
            )

            if score is not None:
                results[criterion].append(score)

        citation_score = citation_accuracy(
            output.get("cited", []),
            expected
        )
        results["citations"].append(citation_score)

        print(f"Score citations : {citation_score:.2f}")

    summary = {
        metric: round(statistics.mean(scores), 3)
        for metric, scores in results.items()
        if scores
    }

    summary["n"] = len(rows)

    output_file = BENCHMARK_DIR / "generation_results.json"
    output_file.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n=== RESULTATS DE L'EVALUATION ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"\nResultats sauvegardes dans : {output_file}")


if __name__ == "__main__":
    main()

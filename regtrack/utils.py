"""Fonctions pures (sans LLM ni Qdrant) : faciles à tester."""
import difflib
import re

def cited_numbers(answer: str, n_docs: int) -> list[int]:
    """Numéros [n] réellement cités dans la réponse (dans l'ordre, sans doublon)."""
    seen = []
    for num in re.findall(r"\[(\d+)\]", answer):
        n = int(num)
        if 1 <= n <= n_docs and n not in seen:
            seen.append(n)
    return seen


ENUM_RE = re.compile(r"^\(?[a-z0-9]{1,4}[).]$", re.I)   # « a) », « (b) », « 1. » seuls sur une ligne


def _units(text: str) -> list[str]:
    """Découpe en phrases pour un diff lisible (les « a) » restent collés à leur texte)."""
    lines, pending = [], ""
    for line in (l.strip() for l in text.split("\n")):
        if not line:
            continue
        if ENUM_RE.match(line):
            pending = f"{pending}{line} "
            continue
        lines.append(pending + line)
        pending = ""
    if pending:
        lines.append(pending.strip())
    units = []
    for line in lines:
        marker = re.match(r"^(?:\d+\.|\(?[a-z0-9]+\))\s+", line, re.I)
        prefix = marker.group() if marker else ""
        body = line[len(prefix):]
        parts = re.split(r"(?<=[.;:!?])\s+", body)
        units.extend((prefix if i == 0 else "") + part.strip() for i, part in enumerate(parts) if part.strip())
    return units



def diff_articles(old: str, new: str) -> dict:
    """Compare les phrases sans dépendre de leur ordre ou de leur numérotation."""
    from collections import Counter

    def normalize(unit: str) -> str:
        # Ignore les marqueurs de numérotation placés au début.
        text = re.sub(
            r"^\s*(?:\(?[a-z]\)|[a-z]\)|\(?\d+\)|\d+[.)])\s*",
            "",
            unit,
            flags=re.IGNORECASE
        )
        # Ignore les différences de casse, d'espacement et de ponctuation finale.
        text = re.sub(r"\s+", " ", text).strip().lower()
        return text.rstrip(" .;:")

    a, b = _units(old), _units(new)

    old_counts = Counter(normalize(unit) for unit in a)
    new_counts = Counter(normalize(unit) for unit in b)

    # Les phrases identiques restent reconnues même si elles ont été déplacées.
    removed = []
    added = []

    remaining_new = new_counts.copy()

    for unit in a:
        key = normalize(unit)
        if remaining_new[key] > 0:
            remaining_new[key] -= 1
        else:
            removed.append(unit)

    remaining_old = old_counts.copy()

    for unit in b:
        key = normalize(unit)
        if remaining_old[key] > 0:
            remaining_old[key] -= 1
        else:
            added.append(unit)

    return {
        "similarity": round(
            difflib.SequenceMatcher(None, " ".join(old.split()), " ".join(new.split()), autojunk=False).ratio(), 3
        ),
        "removed": removed,
        "added": added
    }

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
    joined = "\n".join(lines)
    return [s.strip() for s in re.split(r"(?<=[.;:])\s+|\n", joined) if s.strip()]


def diff_articles(old: str, new: str) -> dict:
    """Diff phrase par phrase + taux de similarité (0 = tout a changé, 1 = identique)."""
    a, b = _units(old), _units(new)
    matcher = difflib.SequenceMatcher(None, a, b)
    removed, added = [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in ("replace", "delete"):
            removed.extend(a[i1:i2])
        if tag in ("replace", "insert"):
            added.extend(b[j1:j2])
    return {"similarity": round(difflib.SequenceMatcher(None, old, new).ratio(), 3),
            "removed": removed, "added": added}

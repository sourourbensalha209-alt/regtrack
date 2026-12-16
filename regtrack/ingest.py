"""Étape 1 : récupérer les textes EUR-Lex et les découper article par article.

Usage :
    python -m regtrack.ingest --download   # télécharge les HTML puis découpe
    python -m regtrack.ingest              # découpe les HTML déjà présents dans data/raw/

Chaque article devient un chunk (redécoupé seulement s'il est trop long),
avec ses métadonnées : loi, version, date, statut, langue, numéro et titre d'article.
"""
import argparse
import json
import re
from dataclasses import asdict

import requests
from bs4 import BeautifulSoup

from regtrack.config import (ARTICLES_FILE, CHUNK_OVERLAP, CORPUS,
                             MAX_CHUNK_CHARS, Source)

# "Article 5", "Article premier", "Article 5 bis" sur une ligne seule
ARTICLE_RE = re.compile(r"^Article\s+(premier|\d+(?:\s*(?:bis|ter|quater))?)\s*$", re.I)
# Fin du dispositif : formule finale ou début des annexes
END_RE = re.compile(r"^(Fait à .+|ANNEXE\b.*)$")


MIN_HTML_SIZE = 50_000  # une vraie page de règlement fait plusieurs centaines de Ko


def manual_download_help(source: Source) -> str:
    return (f"\n  -> Téléchargez la page à la main :\n"
            f"     1. Ouvrez {source.url}\n"
            f"     2. Ctrl+S, type « Page Web, HTML uniquement »\n"
            f"     3. Enregistrez-la sous {source.raw_file}\n")


def download(source: Source) -> bool:
    """Télécharge la page HTML officielle d'un texte.

    EUR-Lex protège parfois son site contre les robots (réponse vide ou page de
    vérification). Dans ce cas on n'écrase rien et on explique le téléchargement manuel.
    """
    source.raw_file.parent.mkdir(parents=True, exist_ok=True)
    resp = requests.get(source.url, timeout=60, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) RegTrack/1.0",
        "Accept-Language": "fr-FR,fr;q=0.9"})
    if resp.status_code != 200 or len(resp.text) < MIN_HTML_SIZE:
        print(f"[download] ÉCHEC {source.law} {source.version} "
              f"(HTTP {resp.status_code}, {len(resp.text)} caractères : "
              f"protection anti-robot d'EUR-Lex)" + manual_download_help(source))
        return False
    source.raw_file.write_text(resp.text, encoding="utf-8")
    print(f"[download] {source.law} {source.version} -> {source.raw_file.name}")
    return True


def is_valid_raw(source: Source) -> bool:
    return source.raw_file.exists() and source.raw_file.stat().st_size >= MIN_HTML_SIZE


def html_to_lines(html: str) -> list[str]:
    """Texte brut de la page, une ligne non vide par élément."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    # Les subdivisions ELI isolent le dispositif des considérants et annexes.
    headings = soup.select('.oj-ti-art, .ti-art')
    containers = [h.parent for h in headings if h.parent.get('id', '').startswith('art_')]
    if containers:
        text = "\n".join(c.get_text("\n", strip=True) for c in containers)
    else:
        text = soup.get_text("\n")
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.split("\n")]
    return [line for line in lines if line]


def split_articles(lines: list[str]) -> list[dict]:
    """Repère les en-têtes « Article N » et regroupe le texte qui suit."""
    articles, current = [], None
    for line in lines:
        if re.match(r"^(CHAPITRE|SECTION|TITRE)\s+(?:[IVXLCDM]+|\d+)(?:\s|$)", line, re.I):
            if current:
                articles.append(current)
                current = None
            continue
        match = ARTICLE_RE.match(line)
        if match:
            if current:
                articles.append(current)
            number = match.group(1).lower()
            current = {"article": "1" if number == "premier" else number,
                       "title": "", "body": []}
        elif current is not None:
            if END_RE.match(line):
                articles.append(current)
                current = None
                break                            # la suite = annexes, on s'arrête
            elif not current["title"] and not current["body"] and not line[0].isdigit():
                current["title"] = line          # la ligne qui suit l'en-tête = le titre
            else:
                current["body"].append(line)
    if current:
        articles.append(current)

    # Un numéro peut apparaître deux fois (texte cité) : on garde la version la plus longue.
    best: dict[str, dict] = {}
    for art in articles:
        size = len(" ".join(art["body"]))
        if art["article"] not in best or size > len(" ".join(best[art["article"]]["body"])):
            best[art["article"]] = art
    return list(best.values())


def chunk_paragraphs(paragraphs: list[str], max_chars: int, overlap: int) -> list[str]:
    """Regroupe les alinéas en morceaux de max_chars, sans couper un alinéa."""
    chunks, current = [], ""
    for para in paragraphs:
        if current and len(current) + len(para) + 1 > max_chars:
            chunks.append(current)
            current = current[-overlap:] + "\n" + para if overlap else para
        else:
            current = f"{current}\n{para}" if current else para
    if current:
        chunks.append(current)
    return chunks


def build_chunks(source: Source, articles: list[dict]) -> list[dict]:
    """Un chunk par article (ou plusieurs si l'article est trop long)."""
    records = []
    for art in articles:
        header = f"{source.law} ({source.version}) - Article {art['article']}"
        if art["title"]:
            header += f" - {art['title']}"
        parts = chunk_paragraphs(art["body"], MAX_CHUNK_CHARS, CHUNK_OVERLAP) or [""]
        for i, part in enumerate(parts, start=1):
            records.append({
                "chunk_id": f"{source.celex}_art{art['article'].replace(' ', '')}_{i}",
                "text": f"{header}\n{part}",       # l'en-tête reste dans le chunk
                **{k: v for k, v in asdict(source).items()},
                "article": art["article"],
                "article_title": art["title"],
                "part": i,
                "overlap_chars": min(CHUNK_OVERLAP, len(parts[i-2])) if i > 1 else 0,
                "n_parts": len(parts),
                "url": source.url,
            })
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingestion du corpus RegTrack")
    parser.add_argument("--download", action="store_true", help="télécharger depuis EUR-Lex")
    args = parser.parse_args()

    all_records = []
    for source in CORPUS:
        if args.download or not is_valid_raw(source):
            download(source)
        if not is_valid_raw(source):
            print(f"[skip] {source.raw_file.name} absent ou vide" + manual_download_help(source))
            raise SystemExit("Corpus incomplet : ingestion annulée.")
        lines = html_to_lines(source.raw_file.read_text(encoding="utf-8", errors="ignore"))
        articles = split_articles(lines)
        expected = {"32016R0679": 99, "32024R1689": 113, "52021PC0206": 85}[source.celex]
        if {a["article"] for a in articles} != {str(i) for i in range(1, expected+1)}:
            raise SystemExit(f"Corpus invalide : {source.celex}")
        records = build_chunks(source, articles)
        print(f"[parse] {source.law} {source.version}: "
              f"{len(articles)} articles -> {len(records)} chunks")
        all_records.extend(records)

    ARTICLES_FILE.parent.mkdir(parents=True, exist_ok=True)
    with ARTICLES_FILE.open("w", encoding="utf-8") as f:
        for rec in all_records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"[done] {len(all_records)} chunks -> {ARTICLES_FILE}")


if __name__ == "__main__":
    main()

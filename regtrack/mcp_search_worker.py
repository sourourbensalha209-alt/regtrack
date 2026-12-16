"""Recherche MCP isolée, résultat JSON dans un fichier (jamais sur stdout MCP)."""
import json
import logging
import sys
from pathlib import Path


def main():
    logging.basicConfig(level=logging.INFO, stream=sys.stderr)
    logging.info("Worker MCP : import du moteur")
    from regtrack.search import citation, retrieve
    output, arguments = Path(sys.argv[1]), json.loads(sys.argv[2])
    docs = retrieve(**arguments)
    rows = [{"citation": citation(d), "title": d.metadata.get("article_title", ""),
             "law": d.metadata["law"], "version": d.metadata["version"],
             "article": d.metadata["article"], "url": d.metadata.get("url", ""),
             "text": d.page_content} for d in docs]
    output.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    logging.info("Worker MCP : %s résultats", len(rows))


if __name__ == "__main__":
    main()

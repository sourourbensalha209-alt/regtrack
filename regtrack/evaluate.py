"""Évaluation complète et mise à jour du README, sans scores préremplis."""
import argparse
import subprocess
import sys
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--limit', type=int)
    p.add_argument('--retrieval-only', action='store_true')
    a = p.parse_args()
    flags = ['--limit', str(a.limit)] if a.limit else []
    subprocess.run([sys.executable, '-m', 'regtrack.benchmark', '--skip-answers', '--variants', *flags], check=True)
    if not a.retrieval_only:
        subprocess.run([sys.executable, '-m', 'regtrack.eval_generation', *flags], check=True)
        if a.limit is not None:
            return
        root = Path(__file__).resolve().parents[1]
        readme = root / 'README.md'
        results = (root / 'benchmark/generation_results.json').read_text(encoding='utf-8')
        readme.write_text(readme.read_text(encoding='utf-8') + '\n## Génération (juge LLM)\n\n```json\n' + results + '\n```\n', encoding='utf-8')

if __name__ == '__main__':
    main()

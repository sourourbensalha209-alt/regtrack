import json
from pathlib import Path
from regtrack.ingest import split_articles, chunk_paragraphs
from regtrack.utils import _units, diff_articles

ROOT = Path(__file__).resolve().parents[1]

def test_heading_not_in_article():
    a = split_articles(['Article 5','Interdictions','1. Texte.','CHAPITRE III','Titre','SECTION 1','Sous-titre','Article 6','Objet','Texte suivant.'])
    assert a[0]['body'] == ['1. Texte.']

def test_number_attached():
    assert _units('1.\nLe texte.') == ['1. Le texte.']

def test_reordered_units():
    d = diff_articles('a) Alpha.\nb) Beta.', 'a) Beta.\nb) Alpha.')
    assert not d['added'] and not d['removed']

def test_benchmark_labels():
    rows = json.loads((ROOT/'benchmark/questions.json').read_text(encoding='utf-8'))
    assert len(rows) == len({r['id'] for r in rows}) == 100
    records = [json.loads(x) for x in (ROOT/'data/processed/articles.jsonl').read_text(encoding='utf-8').splitlines()]
    keys = {(r['law'],r['version'],r['article']) for r in records}
    assert all((r['law'],r['version'],str(a)) in keys for r in rows for a in r['expected'])

def test_article5_boundary():
    records = [json.loads(x) for x in (ROOT/'data/processed/articles.jsonl').read_text(encoding='utf-8').splitlines()]
    parts = [r for r in records if r['celex']=='32024R1689' and r['article']=='5']
    assert parts[-1]['text'].endswith('droit de l’Union.')
    assert all('CHAPITRE III' not in p['text'] for p in parts)

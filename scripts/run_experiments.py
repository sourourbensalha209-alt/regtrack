"""Isolated retrieval experiments; run from project root with Docker active."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / 'benchmark' / 'experiments'
BASE = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
E5 = 'intfloat/multilingual-e5-small'
CASES = {'A': (BASE,1500), 'B': (BASE,1000), 'C': (BASE,2000), 'D': (E5,1500)}


def worker(case, limit):
    from regtrack import config, ingest, index, store
    from benchmark.run import bench_retrieval
    from qdrant_client import QdrantClient
    model, size = CASES[case]
    folder = OUT / case
    folder.mkdir(parents=True, exist_ok=True)
    config.COLLECTION_NAME = index.COLLECTION_NAME = store.COLLECTION_NAME = 'regtrack_exp_' + case.lower()
    config.ARTICLES_FILE = ingest.ARTICLES_FILE = index.ARTICLES_FILE = folder / 'articles.jsonl'
    config.MAX_CHUNK_CHARS = ingest.MAX_CHUNK_CHARS = size
    config.CHUNK_OVERLAP = ingest.CHUNK_OVERLAP = 150
    config.EMBEDDING_MODEL = store.EMBEDDING_MODEL = model
    if model == E5:
        from langchain_core.embeddings import Embeddings
        from functools import lru_cache
        original = store.dense_embeddings
        class E5Embeddings(Embeddings):
            def embed_documents(self, texts):
                return original().embed_documents(['passage: ' + t for t in texts])
            def embed_query(self, text):
                return original().embed_query('query: ' + text)
        @lru_cache
        def prefixed():
            return E5Embeddings()
        store.dense_embeddings = index.dense_embeddings = prefixed
    sys.argv = ['ingest']
    ingest.main()
    sys.argv = ['index','--recreate']
    started = time.perf_counter()
    index.main()
    indexing = time.perf_counter() - started
    client = QdrantClient(**config.qdrant_location())
    count = client.count(config.COLLECTION_NAME, exact=True).count
    client.close()
    raw = (ROOT / 'benchmark/questions.json').read_bytes()
    items = json.loads(raw)[:limit]
    started = time.perf_counter()
    result = bench_retrieval(items, 5)
    elapsed = time.perf_counter() - started
    result.update(case=case, model=model, max_chunk_chars=size, overlap=150,
                  collection=config.COLLECTION_NAME, chunks=count, indexing_seconds=indexing,
                  retrieval_total_seconds=elapsed, mean_seconds_including_cold_start=elapsed/len(items),
                  questions_sha256=hashlib.sha256(raw).hexdigest(), reranker=config.RERANKER_MODEL)
    (folder / 'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(result['summary'], flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--cases', nargs='+', choices=CASES, default=list(CASES))
    p.add_argument('--limit', type=int, default=100)
    p.add_argument('--worker', choices=CASES)
    a = p.parse_args()
    if a.limit < 1: p.error('limit must be positive')
    if a.worker:
        worker(a.worker,a.limit)
        return
    for case in a.cases:
        env = os.environ.copy()
        if case == 'D': env['HF_HUB_OFFLINE'] = '0'
        subprocess.run([sys.executable, str(Path(__file__).resolve()), '--worker',case,'--limit',str(a.limit)],cwd=ROOT,env=env,check=True)
    lines = ['# Retrieval experiments', '', '| Case | Model | Chunk target | Chunks | Hit@1 | Hit@3 | Hit@5 | Recall@5 | MRR | Mean s (cold included) |','|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for case in a.cases:
        r=json.loads((OUT/case/'results.json').read_text(encoding='utf-8')); s=r['summary']
        lines.append(f"| {case} | {r['model']} | {r['max_chunk_chars']} | {r['chunks']} | {s['hit@1']:.2%} | {s['hit@3']:.2%} | {s['hit@5']:.2%} | {s['recall@5']:.2%} | {s['mrr']:.4f} | {r['mean_seconds_including_cold_start']:.3f} |")
    (OUT/'comparison.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(lines))

if __name__ == '__main__': main()

# Retrieval experiments

| Case | Model | Chunk target | Chunks | Hit@1 | Hit@3 | Hit@5 | Recall@5 | MRR | Mean s (cold included) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | 1500 | 666 | 87.00% | 98.00% | 98.00% | 97.67% | 0.9233 | 6.485 |
| B | sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | 1000 | 1032 | 86.00% | 95.00% | 95.00% | 95.00% | 0.9050 | 5.374 |
| C | sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | 2000 | 522 | 89.00% | 98.00% | 98.00% | 97.67% | 0.9317 | 7.492 |
| D | intfloat/multilingual-e5-small | 1500 | 666 | 86.00% | 99.00% | 99.00% | 98.67% | 0.9233 | 5.867 |

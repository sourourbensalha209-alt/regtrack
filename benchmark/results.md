# Résultats du benchmark RegTrack

## 1. Recherche (5 questions, top-5)

| Métrique | Valeur |
|---|---|
| hit@1 | 100% |
| hit@3 | 100% |
| hit@5 | 100% |
| MRR | 1.00 |
| Recall@5 | 100.00% |

| # | Attendu | Rang | Premiers résultats |
|---|---|---|---|
| 1 | 33 | 1 | RGPD (2016) art. 33; RGPD (2016) art. 36; RGPD (2016) art. 56 |
| 2 | 34 | 1 | RGPD (2016) art. 34; RGPD (2016) art. 33; RGPD (2016) art. 11 |
| 3 | 17 | 1 | RGPD (2016) art. 17; RGPD (2016) art. 14; RGPD (2016) art. 15 |
| 4 | 15 | 1 | RGPD (2016) art. 15; RGPD (2016) art. 12; RGPD (2016) art. 13 |
| 5 | 37 | 1 | RGPD (2016) art. 37; RGPD (2016) art. 35; RGPD (2016) art. 39 |

## 3. Comparaison de versions (AI Act, 2021 → 2024)

6/6 articles présents dans les deux versions, 6 détectés comme modifiés.

| Article | Statut | Similarité | Modifié |
|---|---|---|---|
| 5 | ok | 0.504 | oui |
| 6 | ok | 0.331 | oui |
| 9 | ok | 0.621 | oui |
| 10 | ok | 0.56 | oui |
| 13 | ok | 0.786 | oui |
| 14 | ok | 0.693 | oui |

## Variantes sans reranking

- dense: {'n': 5, 'k': 5, 'hit@1': 0.4, 'hit@3': 0.8, 'hit@5': 1.0, 'recall@5': 1.0, 'mrr': 0.64}
- sparse: {'n': 5, 'k': 5, 'hit@1': 0.4, 'hit@3': 0.8, 'hit@5': 0.8, 'recall@5': 0.8, 'mrr': 0.6}
- hybrid: {'n': 5, 'k': 5, 'hit@1': 0.6, 'hit@3': 0.8, 'hit@5': 1.0, 'recall@5': 1.0, 'mrr': 0.74}

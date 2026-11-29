# Evaluation results

Synthetic corpus: 30 scanned pages, 396 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 54.0% | 87.9% | 0.0% |
| B. + contextual LLM | 87.6% | 91.3% | 23.3% |
| C. + VLM | 89.4% | 91.1% | 30.0% |
| D. + agentic re-identification check (RedactAgent) | 92.2% | 88.4% | 43.3% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 144 | 26% | 81% | 81% | 87% |
| Government ID / passport | 6 | 83% | 100% | 100% | 100% |
| Date of birth | 18 | 89% | 89% | 89% | 89% |
| Date (event) | 102 | 98% | 99% | 99% | 99% |
| Phone number | 24 | 100% | 100% | 100% | 100% |
| Address | 24 | 0% | 100% | 100% | 100% |
| Medical record no. | 24 | 75% | 83% | 83% | 92% |
| Bank / card / policy no. | 6 | 50% | 100% | 100% | 100% |
| Quasi-identifier | 24 | 0% | 71% | 71% | 71% |
| Signature | 12 | 0% | 50% | 100% | 100% |
| Seal / chop | 12 | 92% | 92% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.16 s | 0.76 s | 2.72 s |
| rules | 0.00 s | 0.00 s | 0.00 s |
| llm | 12.51 s | 9.05 s | 48.31 s |
| vlm | 2.29 s | 2.24 s | 4.83 s |
| total | 19.22 s | 15.61 s | 55.90 s |

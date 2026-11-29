# Evaluation results

Synthetic corpus: 30 scanned pages, 396 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 59.6% | 93.1% | 0.0% |
| B. + contextual LLM | 89.6% | 94.9% | 33.3% |
| C. + VLM | 90.9% | 95.2% | 43.3% |
| D. + agentic re-identification check (RedactAgent) | 93.7% | 92.5% | 60.0% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 144 | 34% | 80% | 80% | 86% |
| Government ID / passport | 6 | 83% | 100% | 100% | 100% |
| Date of birth | 18 | 100% | 100% | 100% | 100% |
| Date (event) | 102 | 99% | 99% | 99% | 99% |
| Phone number | 24 | 100% | 100% | 100% | 100% |
| Address | 24 | 0% | 100% | 100% | 100% |
| Medical record no. | 24 | 100% | 100% | 100% | 100% |
| Bank / card / policy no. | 6 | 67% | 100% | 100% | 100% |
| Quasi-identifier | 24 | 0% | 75% | 75% | 83% |
| Signature | 12 | 0% | 67% | 100% | 100% |
| Seal / chop | 12 | 92% | 92% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.31 s | 0.84 s | 3.12 s |
| rules | 0.00 s | 0.00 s | 0.00 s |
| llm | 10.30 s | 7.71 s | 36.57 s |
| vlm | 2.17 s | 1.98 s | 3.81 s |
| total | 17.51 s | 15.93 s | 45.98 s |

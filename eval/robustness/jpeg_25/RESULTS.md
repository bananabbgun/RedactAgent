# Evaluation results

Synthetic corpus: 30 scanned pages, 396 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 59.6% | 90.7% | 0.0% |
| B. + contextual LLM | 93.2% | 93.5% | 43.3% |
| C. + VLM | 94.4% | 93.8% | 53.3% |
| D. + agentic re-identification check (RedactAgent) | 95.7% | 91.9% | 56.7% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 144 | 35% | 90% | 90% | 92% |
| Government ID / passport | 6 | 83% | 100% | 100% | 100% |
| Date of birth | 18 | 94% | 100% | 100% | 100% |
| Date (event) | 102 | 100% | 100% | 100% | 100% |
| Phone number | 24 | 96% | 100% | 100% | 100% |
| Address | 24 | 0% | 100% | 100% | 100% |
| Medical record no. | 24 | 100% | 100% | 100% | 100% |
| Bank / card / policy no. | 6 | 83% | 83% | 83% | 83% |
| Quasi-identifier | 24 | 0% | 75% | 75% | 79% |
| Signature | 12 | 0% | 75% | 100% | 100% |
| Seal / chop | 12 | 83% | 83% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.32 s | 0.88 s | 3.07 s |
| rules | 0.00 s | 0.00 s | 0.00 s |
| llm | 8.51 s | 6.97 s | 20.62 s |
| vlm | 2.10 s | 1.82 s | 4.67 s |
| total | 14.78 s | 13.40 s | 29.76 s |

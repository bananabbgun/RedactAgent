# Evaluation results

Synthetic corpus: 30 scanned pages, 396 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 59.3% | 91.9% | 0.0% |
| B. + contextual LLM | 89.4% | 94.3% | 40.0% |
| C. + VLM | 90.2% | 94.1% | 43.3% |
| D. + agentic re-identification check (RedactAgent) | 93.7% | 92.0% | 53.3% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 144 | 34% | 79% | 79% | 88% |
| Government ID / passport | 6 | 83% | 100% | 100% | 100% |
| Date of birth | 18 | 100% | 100% | 100% | 100% |
| Date (event) | 102 | 98% | 98% | 98% | 99% |
| Phone number | 24 | 100% | 100% | 100% | 100% |
| Address | 24 | 0% | 96% | 96% | 96% |
| Medical record no. | 24 | 96% | 96% | 96% | 96% |
| Bank / card / policy no. | 6 | 67% | 100% | 100% | 100% |
| Quasi-identifier | 24 | 0% | 79% | 79% | 83% |
| Signature | 12 | 0% | 75% | 100% | 100% |
| Seal / chop | 12 | 100% | 100% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.25 s | 0.75 s | 2.95 s |
| rules | 0.00 s | 0.00 s | 0.00 s |
| llm | 12.46 s | 9.27 s | 49.39 s |
| vlm | 2.39 s | 2.07 s | 4.85 s |
| total | 18.41 s | 16.84 s | 57.06 s |

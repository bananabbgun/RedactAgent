# Evaluation results

Synthetic corpus: 30 scanned pages, 396 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 58.8% | 92.2% | 0.0% |
| B. + contextual LLM | 94.9% | 94.5% | 60.0% |
| C. + VLM | 95.7% | 89.9% | 66.7% |
| D. + agentic re-identification check (RedactAgent) | 96.7% | 88.3% | 73.3% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 144 | 31% | 92% | 92% | 94% |
| Government ID / passport | 6 | 83% | 100% | 100% | 100% |
| Date of birth | 18 | 100% | 100% | 100% | 100% |
| Date (event) | 102 | 100% | 100% | 100% | 100% |
| Phone number | 24 | 92% | 96% | 96% | 96% |
| Address | 24 | 0% | 100% | 100% | 100% |
| Medical record no. | 24 | 100% | 100% | 100% | 100% |
| Bank / card / policy no. | 6 | 83% | 83% | 83% | 83% |
| Quasi-identifier | 24 | 0% | 88% | 88% | 88% |
| Signature | 12 | 0% | 75% | 100% | 100% |
| Seal / chop | 12 | 100% | 100% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.35 s | 0.84 s | 3.23 s |
| rules | 0.00 s | 0.00 s | 0.00 s |
| llm | 9.77 s | 7.11 s | 40.81 s |
| vlm | 3.28 s | 2.25 s | 30.04 s |
| total | 16.56 s | 13.02 s | 43.73 s |

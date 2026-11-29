# Evaluation results

Synthetic corpus: 30 scanned pages, 396 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 59.1% | 89.8% | 0.0% |
| B. + contextual LLM | 94.7% | 92.2% | 46.7% |
| C. + VLM | 95.7% | 92.6% | 56.7% |
| D. + agentic re-identification check (RedactAgent) | 97.5% | 91.9% | 70.0% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 144 | 33% | 92% | 92% | 95% |
| Government ID / passport | 6 | 83% | 100% | 100% | 100% |
| Date of birth | 18 | 89% | 94% | 94% | 94% |
| Date (event) | 102 | 100% | 100% | 100% | 100% |
| Phone number | 24 | 100% | 100% | 100% | 100% |
| Address | 24 | 0% | 100% | 100% | 100% |
| Medical record no. | 24 | 100% | 100% | 100% | 100% |
| Bank / card / policy no. | 6 | 83% | 100% | 100% | 100% |
| Quasi-identifier | 24 | 0% | 88% | 88% | 96% |
| Signature | 12 | 0% | 67% | 92% | 92% |
| Seal / chop | 12 | 92% | 92% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.23 s | 0.78 s | 2.85 s |
| rules | 0.00 s | 0.00 s | 0.00 s |
| llm | 10.75 s | 8.88 s | 40.73 s |
| vlm | 2.22 s | 2.01 s | 4.00 s |
| total | 16.70 s | 15.11 s | 48.02 s |

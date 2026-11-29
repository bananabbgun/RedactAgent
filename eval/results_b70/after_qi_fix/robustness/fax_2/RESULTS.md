# Evaluation results

Synthetic corpus: 30 scanned pages, 396 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 54.0% | 91.5% | 0.0% |
| B. + contextual LLM | 91.7% | 94.1% | 30.0% |
| C. + VLM | 95.7% | 94.1% | 63.3% |
| D. + agentic re-identification check (RedactAgent) | 96.2% | 92.4% | 66.7% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 144 | 33% | 94% | 94% | 95% |
| Government ID / passport | 6 | 83% | 100% | 100% | 100% |
| Date of birth | 18 | 89% | 100% | 100% | 100% |
| Date (event) | 102 | 95% | 96% | 96% | 96% |
| Phone number | 24 | 88% | 96% | 96% | 96% |
| Address | 24 | 0% | 100% | 100% | 100% |
| Medical record no. | 24 | 96% | 100% | 100% | 100% |
| Bank / card / policy no. | 6 | 83% | 100% | 100% | 100% |
| Quasi-identifier | 24 | 0% | 92% | 92% | 92% |
| Signature | 12 | 0% | 58% | 100% | 100% |
| Seal / chop | 12 | 0% | 0% | 92% | 92% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.24 s | 0.83 s | 2.91 s |
| rules | 0.00 s | 0.00 s | 0.00 s |
| llm | 10.36 s | 7.95 s | 45.86 s |
| vlm | 2.38 s | 2.53 s | 4.60 s |
| total | 15.83 s | 13.53 s | 50.47 s |

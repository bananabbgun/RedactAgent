# Evaluation results

Synthetic corpus: 30 scanned pages, 396 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 55.1% | 91.3% | 0.0% |
| B. + contextual LLM | 91.9% | 94.2% | 40.0% |
| C. + VLM | 95.2% | 94.1% | 60.0% |
| D. + agentic re-identification check (RedactAgent) | 97.0% | 91.5% | 73.3% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 144 | 35% | 95% | 95% | 98% |
| Government ID / passport | 6 | 83% | 100% | 100% | 100% |
| Date of birth | 18 | 83% | 100% | 100% | 100% |
| Date (event) | 102 | 95% | 96% | 96% | 97% |
| Phone number | 24 | 92% | 100% | 100% | 100% |
| Address | 24 | 0% | 100% | 100% | 100% |
| Medical record no. | 24 | 96% | 96% | 96% | 100% |
| Bank / card / policy no. | 6 | 83% | 100% | 100% | 100% |
| Quasi-identifier | 24 | 0% | 83% | 83% | 83% |
| Signature | 12 | 0% | 58% | 92% | 100% |
| Seal / chop | 12 | 0% | 8% | 83% | 83% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.39 s | 0.85 s | 3.32 s |
| rules | 0.00 s | 0.00 s | 0.00 s |
| llm | 11.64 s | 8.23 s | 40.08 s |
| vlm | 2.22 s | 2.24 s | 4.75 s |
| total | 19.05 s | 15.71 s | 47.78 s |

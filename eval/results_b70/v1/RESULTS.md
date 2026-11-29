# Evaluation results

Synthetic corpus: 36 scanned pages, 582 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 75.4% | 98.6% | 0.0% |
| B. + contextual LLM | 95.4% | 98.9% | 52.8% |
| C. + VLM | 97.6% | 98.4% | 69.4% |
| D. + agentic re-identification check (RedactAgent) | 99.0% | 97.8% | 83.3% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 126 | 60% | 98% | 98% | 98% |
| Government ID / passport | 48 | 90% | 100% | 100% | 100% |
| Date of birth | 36 | 100% | 100% | 100% | 100% |
| Date (event) | 96 | 97% | 98% | 98% | 98% |
| Phone number | 60 | 80% | 90% | 90% | 97% |
| E-mail | 24 | 100% | 100% | 100% | 100% |
| Address | 54 | 67% | 94% | 94% | 100% |
| Medical record no. | 12 | 100% | 100% | 100% | 100% |
| Health insurance no. | 6 | 100% | 100% | 100% | 100% |
| Bank / card / policy no. | 24 | 75% | 100% | 100% | 100% |
| Licence plate | 24 | 100% | 100% | 100% | 100% |
| Quasi-identifier | 12 | 0% | 100% | 100% | 100% |
| Signature | 30 | 0% | 77% | 100% | 100% |
| Face photo | 6 | 0% | 0% | 100% | 100% |
| Seal / chop | 24 | 100% | 100% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.41 s | 0.96 s | 3.64 s |
| rules | 0.00 s | 0.00 s | 0.00 s |
| llm | 14.58 s | 8.71 s | 50.39 s |
| vlm | 3.03 s | 2.91 s | 5.10 s |
| total | 19.14 s | 14.11 s | 58.42 s |

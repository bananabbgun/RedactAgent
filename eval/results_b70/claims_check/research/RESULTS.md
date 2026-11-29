# Evaluation results

Synthetic corpus: 28 scanned pages, 429 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 49.2% | 92.3% | 0.0% |
| B. + contextual LLM | 81.4% | 92.8% | 21.4% |
| C. + VLM | 83.0% | 92.3% | 21.4% |
| D. + agentic re-identification check (RedactAgent) | 89.5% | 87.3% | 21.4% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 155 | 24% | 85% | 85% | 95% |
| Government ID / passport | 36 | 89% | 89% | 89% | 89% |
| Date of birth | 28 | 100% | 100% | 100% | 100% |
| Date (event) | 90 | 47% | 62% | 62% | 72% |
| Phone number | 36 | 83% | 94% | 94% | 100% |
| E-mail | 4 | 100% | 100% | 100% | 100% |
| Address | 19 | 0% | 79% | 79% | 79% |
| Medical record no. | 20 | 100% | 100% | 100% | 100% |
| Licence plate | 1 | 0% | 0% | 0% | 100% |
| Quasi-identifier | 8 | 0% | 50% | 50% | 50% |
| Signature | 10 | 0% | 60% | 90% | 90% |
| Face photo | 4 | 0% | 0% | 100% | 100% |
| Seal / chop | 18 | 100% | 100% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.57 s | 0.96 s | 3.78 s |
| rules | 0.00 s | 0.00 s | 0.01 s |
| llm | 20.27 s | 14.58 s | 80.36 s |
| vlm | 2.36 s | 2.09 s | 3.75 s |
| total | 34.46 s | 32.47 s | 88.76 s |

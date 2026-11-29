# Evaluation results

Synthetic corpus: 28 scanned pages, 429 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 49.2% | 92.3% | 0.0% |
| B. + contextual LLM | 81.4% | 91.1% | 14.3% |
| C. + VLM | 83.0% | 90.8% | 14.3% |
| D. + agentic re-identification check (RedactAgent) | 89.5% | 85.1% | 28.6% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 155 | 24% | 89% | 89% | 95% |
| Government ID / passport | 36 | 89% | 89% | 89% | 89% |
| Date of birth | 28 | 100% | 100% | 100% | 100% |
| Date (event) | 90 | 47% | 56% | 56% | 70% |
| Phone number | 36 | 83% | 94% | 94% | 100% |
| E-mail | 4 | 100% | 100% | 100% | 100% |
| Address | 19 | 0% | 79% | 79% | 79% |
| Medical record no. | 20 | 100% | 100% | 100% | 100% |
| Licence plate | 1 | 0% | 0% | 0% | 100% |
| Quasi-identifier | 8 | 0% | 62% | 62% | 88% |
| Signature | 10 | 0% | 50% | 80% | 80% |
| Face photo | 4 | 0% | 0% | 100% | 100% |
| Seal / chop | 18 | 100% | 100% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.58 s | 0.89 s | 3.98 s |
| rules | 0.00 s | 0.00 s | 0.01 s |
| llm | 22.87 s | 19.30 s | 48.71 s |
| vlm | 2.31 s | 1.97 s | 3.65 s |
| total | 35.05 s | 30.89 s | 74.26 s |

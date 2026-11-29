# Evaluation results

Synthetic corpus: 28 scanned pages, 429 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 49.2% | 92.3% | 0.0% |
| B. + contextual LLM | 82.1% | 90.9% | 14.3% |
| C. + VLM | 83.4% | 90.6% | 14.3% |
| D. + agentic re-identification check (RedactAgent) | 89.7% | 85.6% | 28.6% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 155 | 24% | 88% | 88% | 97% |
| Government ID / passport | 36 | 89% | 89% | 89% | 89% |
| Date of birth | 28 | 100% | 100% | 100% | 100% |
| Date (event) | 90 | 47% | 60% | 60% | 69% |
| Phone number | 36 | 83% | 94% | 94% | 100% |
| E-mail | 4 | 100% | 100% | 100% | 100% |
| Address | 19 | 0% | 79% | 79% | 79% |
| Medical record no. | 20 | 100% | 100% | 100% | 100% |
| Licence plate | 1 | 0% | 100% | 100% | 100% |
| Quasi-identifier | 8 | 0% | 50% | 50% | 88% |
| Signature | 10 | 0% | 60% | 80% | 80% |
| Face photo | 4 | 0% | 0% | 100% | 100% |
| Seal / chop | 18 | 100% | 100% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.60 s | 0.88 s | 4.01 s |
| rules | 0.00 s | 0.00 s | 0.01 s |
| llm | 23.99 s | 18.34 s | 75.15 s |
| vlm | 2.77 s | 2.65 s | 5.03 s |
| total | 34.50 s | 24.79 s | 81.77 s |

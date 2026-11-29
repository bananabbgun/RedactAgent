# Evaluation results

Synthetic corpus: 28 scanned pages, 429 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 49.2% | 92.3% | 0.0% |
| B. + contextual LLM | 79.3% | 93.8% | 7.1% |
| C. + VLM | 80.4% | 93.0% | 7.1% |
| D. + agentic re-identification check (RedactAgent) | 85.5% | 87.6% | 14.3% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 155 | 24% | 84% | 84% | 91% |
| Government ID / passport | 36 | 89% | 89% | 89% | 89% |
| Date of birth | 28 | 100% | 100% | 100% | 100% |
| Date (event) | 90 | 47% | 54% | 54% | 63% |
| Phone number | 36 | 83% | 94% | 94% | 100% |
| E-mail | 4 | 100% | 100% | 100% | 100% |
| Address | 19 | 0% | 79% | 79% | 79% |
| Medical record no. | 20 | 100% | 100% | 100% | 100% |
| Licence plate | 1 | 0% | 0% | 0% | 100% |
| Quasi-identifier | 8 | 0% | 38% | 38% | 38% |
| Signature | 10 | 0% | 70% | 80% | 80% |
| Face photo | 4 | 0% | 0% | 100% | 100% |
| Seal / chop | 18 | 100% | 100% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.51 s | 0.91 s | 3.51 s |
| rules | 0.00 s | 0.00 s | 0.01 s |
| llm | 19.64 s | 16.01 s | 57.60 s |
| vlm | 2.86 s | 2.77 s | 5.07 s |
| total | 31.00 s | 25.47 s | 102.00 s |

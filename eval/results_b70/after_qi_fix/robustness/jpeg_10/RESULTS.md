# Evaluation results

Synthetic corpus: 30 scanned pages, 396 ground-truth PII items (6 templates, English + Traditional Chinese). Policy: strict.

| Configuration | Recall | Precision | Clean pages |
|---|---|---|---|
| A. Rules + colour (regex/DLP baseline) | 56.8% | 91.9% | 0.0% |
| B. + contextual LLM | 92.7% | 93.9% | 40.0% |
| C. + VLM | 94.7% | 94.3% | 50.0% |
| D. + agentic re-identification check (RedactAgent) | 95.7% | 92.8% | 56.7% |

## Recall by category

| Category | n | A | B | C | D |
|---|---|---|---|---|---|
| Person name | 144 | 31% | 91% | 91% | 92% |
| Government ID / passport | 6 | 83% | 100% | 100% | 100% |
| Date of birth | 18 | 89% | 100% | 100% | 100% |
| Date (event) | 102 | 97% | 99% | 99% | 99% |
| Phone number | 24 | 100% | 100% | 100% | 100% |
| Address | 24 | 0% | 100% | 100% | 100% |
| Medical record no. | 24 | 96% | 96% | 96% | 96% |
| Bank / card / policy no. | 6 | 83% | 83% | 83% | 83% |
| Quasi-identifier | 24 | 0% | 79% | 79% | 88% |
| Signature | 12 | 0% | 58% | 100% | 100% |
| Seal / chop | 12 | 75% | 75% | 100% | 100% |

## Latency per page (2x Intel Arc Pro B70, vLLM XPU 0.33 (accuracy mode))

| Stage | mean | p50 | max |
|---|---|---|---|
| ocr | 1.38 s | 0.80 s | 3.43 s |
| rules | 0.00 s | 0.00 s | 0.00 s |
| llm | 10.47 s | 8.30 s | 26.44 s |
| vlm | 2.03 s | 1.86 s | 4.45 s |
| total | 16.20 s | 15.67 s | 32.67 s |

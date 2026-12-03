# Results on the 2x Intel Arc Pro B70 host

Final configuration: gpt-oss-20b (card 0) + Qwen2.5-VL-7B (card 1), vLLM XPU 0.33, 8 pages in flight, strict policy.
The numbers in the README, the deck and the video come from the folders marked **final**.

| Path | Content |
|---|---|
| **`v1/`, `v2/`, `v3/`** | **final** evaluation on the three synthetic corpora (`RESULTS.md`, `metrics.json`, per-page errors) |
| **`hospital_subset.json`** | **final** v3 split into hospital and other document types (`eval/subset.py`) |
| **`claims_check/`** | **final** hospital test pages, strict and research policy, with `summary.json` (`eval/claims_check_summary.py`) |
| **`bench/`** | **final** throughput, latency and GPU power vs. pages in flight (`eval/benchmark.py`) |
| **`fast/`** | throughput mode (`RA_TEMPERATURE=1.0`): accuracy on v1–v3 and its benchmark |
| `real_layouts/`, `real_layouts_rescored/` | four public government form layouts, run once (deck appendix) |
| `video_v3_live/` | the live v3 runs recorded for the video (take 3 is shown) |
| `run1/`, `run2/`, `run3/`, `claims_check_run1/`, `after_qi_fix/` | earlier runs and logs, kept for the record ([`docs/STAGE2_LOG.md`](../../docs/STAGE2_LOG.md)) |
| `bench_v1/` | day-1 baseline (Qwen3-8B, before any optimisation) |
| `OCR_BENCH.md` | OCR engine and thread-count benchmark on the Xeon host |

Degraded-scan robustness is in [`../robustness/`](../robustness/), the text-model sweep in [`../tune3/`](../tune3/).

# Claim check: hospital documents written to test what RedactAgent claims

The real-layout check (`data/real_layouts/`) changed only the layout: its content came from the same generator
functions as our development corpora, almost all items sat in labelled form fields, and it had 3 quasi-identifiers
out of 287 items. It therefore said little about the parts of the system that make it different. This corpus is
written for those parts. It stays in the hospital setting, our first customer.

**Status of this file: written and committed before the corpus is evaluated.** Everything below (pages, answer-key
conventions, metrics, commands) is fixed before any result is seen.

## What is tested

| Claim | What the pages contain | Metric (all fixed in advance) |
|---|---|---|
| **A. Free-text identifiers** — the language model finds personal data that has no fixed format, inside prose | Hospital narratives (present illness, social history, course, follow-up) with names of patients, relatives, other physicians and bystanders, surname-and-title mentions (Mr. Chen, 陳先生), dates in several formats (incl. 3/14 without a year), phone numbers, addresses and a licence plate written inside sentences; Taiwanese English-dominant charts with Chinese names mixed in | Recall of items inside prose vs. items in form fields; layer ablation (rules only → + LLM → + VLM → + attack) |
| **B1. Explicit quasi-identifiers** — a phrase that by itself points to one person | 8 phrases, none in any prompt or earlier corpus; 4 contain a word from the system's uniqueness-cue list (`UNIQUE_CUE` in `redactagent/detectors/llm.py`), 4 express uniqueness in other words | Recall, reported separately for "cue word present" and "no cue word" (decided by running `UNIQUE_CUE` on the phrase) |
| **B2. Combination re-identification** — the attacker notices that several harmless facts together point to one person | 6 pairs of pages. In each pair the two pages are identical except for 3 facts in the social history: a rare occupation, a small place and a distinctive event or family fact (combination page) vs. common values (control page). No uniqueness words | (1) attacker risk score, combination vs. control page; (2) triage flag, combination vs. control; (3) combination **surfaced**: at least one of its 3 facts covered by any finding, accepted or suggested; (4) combination **broken in the automatic export**: at least one fact covered by an accepted finding; (5) control facts flagged (false alarms) |
| **C. Review triage** — the risk score puts the pages that need a person first | Mixed difficulty: form pages with few prose items, narrative pages, combination pages | Frozen rule from development data (risk ≥ 70 or unread ink): share of pages flagged vs. share of missed items on flagged pages; Spearman correlation between page risk and missed items |
| **D. Purpose policy (research)** — a research extract keeps clinical content readable | Clinical content that must stay visible: diagnoses, drugs and doses, lab values, procedures, ages | Same pages run again with the `research` policy: (1) clinical items left visible (< 30 % covered); (2) dates reduced to the correct Western year; (3) pseudonyms consistent — every caught mention of one person gets one label, different people different labels (within one script, and across Chinese/Latin script separately); (4) role prefix on names (patient → PERSON, family → RELATIVE, staff → STAFF) |

Items of claims B2 and D are not personal data in the usual answer key, so they are kept out of the main recall and
precision: combination and control facts are in `combo` / `combo_ctrl`, clinical content in `keep`. A redaction box
on a combination fact is not counted as a false alarm in our summary (it is in `eval/evaluate.py`'s precision, which
does not know these lists).

## Pages (28)

| Group | Pages | Layout | Language |
|---|---|---|---|
| F1 NHI referral form with short prose in the free-text fields | 4 | Real form (MOHW, from `data/real_layouts/`) | zh |
| F2 NHI card application, fields only | 4 | Real form (NHIA), same drawing code as the real-layout check | zh |
| N narrative attachments (discharge / outpatient / emergency / consultation summaries), each with one explicit quasi-identifier | 8 | Hospital letterhead page (plain, as printed by a hospital information system) | 4 English-dominant with Chinese names, 4 Chinese |
| C combination pairs (combination page + control page) | 12 | Same as N | 3 pairs English-dominant, 3 pairs Chinese |

People, numbers, addresses and dates are random (seed 1129); hospital names are invented. Places, occupations and
events in the quasi-identifiers are real kinds of places and jobs, attached to invented people. The narratives are
written by hand for this corpus (one text per case, not phrase lists), in `scripts/make_claims_check.py`.

## Answer-key conventions (same as the earlier corpora unless stated)

- Dates: the whole date as written (民國115年3月14日, 115/03/14, 2026/03/14, Mar 14, 3/14). Short dates without a year
  are personal data when they are tied to the patient (HIPAA counts every date element except the year).
- English titles are part of the name (Dr. Lin Chih-hao, Mr. Chen), as in the earlier corpora. Chinese honorifics
  after a name (先生, 女士, 醫師, 阿嬤) are not: 陳先生 is labelled 陳.
- Organisation data (hospital names, addresses, switchboard numbers) is not personal data. Ages are clinical content.
- A foreign caregiver's name, a police officer's name and a bystander's name are personal data.
- Roles: subject (patient), family, professional (staff, police), other.

## Protocol

1. This file, `scripts/make_claims_check.py`, the generated corpus and the scoring script
   `eval/claims_check_summary.py` are committed before the run.
2. Pre-flight before the run: OCR only (no detection layer), to make sure the text is legible. Its output is not
   used to change the corpus unless text is unreadable, in which case the change is recorded here.
3. One run per policy on the organiser's 2x Arc Pro B70 instance, final configuration (accuracy mode, vLLM XPU 0.33,
   same as v3), from the committed code:

```bash
python eval/evaluate.py --workers 8 --data data/claims_check/corpus --out eval/results_b70/claims_check/strict
python eval/evaluate.py --workers 8 --data data/claims_check/corpus --out eval/results_b70/claims_check/research --policy research
python eval/claims_check_summary.py
```

4. Results are reported as they come out. Prompts, rules, settings and the answer key are not changed after the run
   (the one later change is recorded below, with both results).

## Checks done before the run (2026-11-29)

- **Phrase overlap** (`python eval/claims_check_summary.py --corpus-only`): no quasi-identifier or combination fact
  appears in a prompt, a generator or an earlier corpus. Three phrases were rewritten because they did: "the only
  licensed …" (prompt example), "on Dongyin Island" (v2 corpus) and "returned last month …" ("last" is a cue word,
  which would have broken the "no uniqueness words" rule). Remaining shared shingles are generic ("still working in",
  "is one of") or the cue word itself (鄉唯一的).
- **OCR legibility** (OCR only): mean string similarity between answer-key texts and OCR output 0.91 on the Chinese
  pages, the same for Songti (used) and for the font of the development corpora; most differences are simplified glyphs
  in the OCR output (黃 → 黄). The corpus was not changed.
- **Scorer dry run** (the answer key itself fed through the policy code as if detection were perfect, results
  discarded): the scorer runs end to end. It also shows two properties of the deterministic policy code that will
  appear in the result whatever the models do: ROC dates written with slashes (115/01/25) become [YEAR] instead of
  2026 in a research extract, and a Chinese surname mentioned alone (賴先生 → 賴) or a name written in the other script
  (張金龍 / Mr. Chang) gets a different pseudonym from the full name.

## Known limits of this check

- The content is still written by our side (with the system's prompts and cue list known). The cue / no-cue split
  makes one consequence of that visible instead of hiding it.
- The narrative pages use a plain letterhead layout of our own; only F1 and F2 use real form layouts.
- The people are synthetic; this is not a test on real patient records.

## Change made after the run (2026-11-30)

The run showed that both the language model and the attacker reported some quasi-identifiers that the code then
discarded, because a quasi-identifier was kept only if it contained a word from a keyword list (`UNIQUE_CUE`, added
on 2026-11-07 against over-flagging on development data). The attacker's written reasons named such facts ("unique
combination of event, location and age"), yet no box reached the reviewer. A keyword list cannot cover the ways
people describe someone, so the change removes it rather than extending it. General change, not tied to any phrase of
this corpus:

- **No keyword or length rule on quasi-identifiers.** Whether a phrase singles out a person is the language model's
  judgement; what it reports is redacted like any other entity.
- **The attacker's own confidence decides** between automatic redaction (high) and an unticked suggestion for the
  reviewer (medium or low), as before for every other category.

(A first version that kept the keyword list for "redact automatically or suggest" was committed as 27505c4 and its
re-run was stopped part-way; its partial results are not used.)

Checks after the change, all reported next to the original numbers:

1. v1, v2 and v3 re-run with the changed code (regression check; precision may drop because more phrases are
   redacted).
2. This corpus re-run (strict and research). **This is not an unseen test**: the pages were looked at before the
   change. It shows what the change does on these pages, not that the problem is solved in general.

The review-triage result (24 of 28 pages flagged) is not changed: the only quick change would be to refit its
threshold on these pages, which would be fitting to the test.

## Results

Folders: first run (code as committed in 641d547) in `eval/results_b70/claims_check_run1/`; run with the final code
(e7892d6, after the change above) in `eval/results_b70/claims_check/`. v1–v3 with the final code are in
`eval/results_b70/{v1,v2,v3}`; the earlier final run 3 is kept in `eval/results_b70/run3/`.

| Claim | Metric | First run | Final code (same pages) |
|---|---|---|---|
| A. Free-text identifiers | recall, items in prose (rules only → full) | 35.8 → 79.9 % | 35.8 → 87.4 % |
| | recall / precision, all items | 85.5 / 88.1 % | 89.7 / 87.6 % |
| B1. Explicit quasi-identifiers | cue word / no cue word | 3 of 4 / 0 of 4 | 4 of 4 / 3 of 4 |
| B2. Combinations | broken in the export | 1 of 6 | 6 of 6 |
| | mean risk, combination vs. control page | 85.8 vs. 70.0 | 87.5 vs. 50.0 |
| | control pages with ordinary facts redacted | 1 of 6 | 2 of 6 |
| C. Review triage | pages flagged / missed items on them | 24 of 28 / 52 of 62 (lift 0.98) | 21 of 28 / 36 of 44 (lift 1.09) |
| D. Research policy | clinical items visible | 98.8 % | 96.9 % |
| | dates reduced to the right year (corrected scoring¹) | 81.7 % | 83.5 % |
| | pseudonyms consistent within one script / across scripts | 75.9 % / 0 % | 78.6 % / 0 % |
| | role prefix right | 90.9 % | 92.3 % |

¹ The pre-registered scorer treated dates written in blanks ("65 9 5", ROC year) as year-less; the system was right
in those cases. Pre-registered figures: 68.8 % (first run), 70.3 % (final code).

The v1–v3 regression check with the final code: v1 99.0 / 97.8, v2 96.0 / 94.0, v3 96.7 / 95.0 (earlier final run:
98.5 / 98.4, 96.7 / 92.9, 96.7 / 96.0; v3 range over all earlier runs 96.2–96.7 / 94.8–96.0).

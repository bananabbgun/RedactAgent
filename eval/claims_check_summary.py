"""Score the claim check (data/claims_check/, protocol in its README.md). Written before the run; nothing is re-run here.

    python eval/claims_check_summary.py      # reads eval/results_b70/claims_check/{strict,research}/raw/
    python eval/claims_check_summary.py --corpus-only   # only the corpus checks (before the run)

Writes eval/results_b70/claims_check/summary.json and prints a readable report.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))
from evaluate import ABLATIONS, mask_of  # noqa: E402

# The uniqueness-cue list the system used when the claim check was run (redactagent/detectors/llm.py at 641d547).
# The system no longer uses it (2026-11-30); the scorer keeps it to split the phrases as pre-registered.
UNIQUE_CUE = re.compile(r"\b(?:only|sole|last|first|youngest|oldest|unique|captain|coach|chief|principal|head|champion)\b|"
                        r"唯一|現任|首位|第一位|最年輕|最年長|隊長|總教練|校長|村長|里長|冠軍", re.I)

CORPUS = ROOT / "data" / "claims_check" / "corpus"
RUNS = ROOT / "eval" / "results_b70" / "claims_check"
CAUGHT, CORRECT, KEEP_HIT = 0.5, 0.3, 0.3   # item caught if >= 50 % covered; box correct if >= 30 % on PII; clinical item lost if >= 30 % covered
NON_TEXT = ("SIGNATURE", "SEAL_STAMP", "FACE_PHOTO")


def load_gt():
    return {g.stem: json.loads(g.read_text()) for g in sorted((CORPUS / "gt").glob("*.json"))}


def load_run(name):
    d = RUNS / name / "raw"
    return {p.stem: json.loads(p.read_text()) for p in sorted(d.glob("*.json"))} if d.exists() else {}


def cov(bbox, mask):
    x0, y0, x1, y1 = [max(0, int(v)) for v in bbox]
    return mask[y0:y1, x0:x1].sum() / max(1, (x1 - x0) * (y1 - y0))


def findings(raw, allowed=None, accepted_only=True, redacting_only=False):
    out = []
    for f in raw["findings"]:
        if allowed is not None and not set(f["sources"]) & allowed:
            continue
        if accepted_only and not f.get("accepted", True):
            continue
        if redacting_only and f.get("action") == "keep":
            continue
        out.append(f)
    return out


def risk_of(raw):
    r = raw.get("risk") or {}
    return r.get("residual", r.get("score", 0)) or 0


def pct(a, b):
    return None if not b else round(100 * a / b, 1)


def script(s):
    return "cjk" if re.search(r"[一-鿿]", s) else "latin"


def expected_year_corrected(text):
    """Scoring fix found after the run: dates written into printed year / month / day blanks are stored as digits
    only ("65 9 5"); on these Taiwanese forms the first number is the ROC year. The pre-registered parser read them as
    year-less. Reported next to the pre-registered number, never instead of it."""
    m = re.fullmatch(r"(\d{2,3}) \d{1,2} \d{1,2}", text.strip())
    return str(int(m.group(1)) + 1911) if m else expected_year(text)


def expected_year(text):
    m = re.search(r"(?:19|20)\d{2}", text)
    if m:
        return m.group(0)
    m = re.search(r"(?:民國)?(\d{2,3})\s?(?:年|/)", text)
    if m:
        return str(int(m.group(1)) + 1911)
    return "[YEAR]"


# ---------------------------------------------------------------------------------------------------------------

def corpus_checks(gt):
    """Phrases of claims B1/B2 must not appear in any prompt, generator or earlier corpus."""
    sources = [ROOT / "redactagent" / "detectors" / "llm.py", ROOT / "redactagent" / "verifier.py"]
    sources += list((ROOT / "scripts").glob("make_synthetic*.py")) + [ROOT / "scripts" / "make_real_layouts.py"]
    hay = "".join(p.read_text() for p in sources)
    for corp in ("synthetic", "synthetic_v2", "synthetic_v3", "real_layouts/corpus"):
        for g in (ROOT / "data" / corp / "gt").glob("*.json"):
            hay += " ".join(i["text"] for i in json.loads(g.read_text())["items"])
    hay = hay.lower()
    phrases = [(d, "explicit_qi", i["text"]) for d, g in gt.items() for i in g["items"] if i["cat"] == "QUASI_IDENTIFIER"]
    phrases += [(d, "combo", i["text"]) for d, g in gt.items() for i in g["combo"]]
    rows = []
    for d, kind, t in phrases:
        toks = t.lower().split() if script(t) == "latin" else list(t)
        n = 3 if script(t) == "latin" else 4          # shingles: 3 words / 4 characters
        sh = {(" " if script(t) == "latin" else "").join(toks[k:k + n]) for k in range(max(1, len(toks) - n + 1))}
        hits = sorted(s for s in sh if len(s) >= 4 and s in hay)
        rows.append({"page": d, "kind": kind, "text": t, "cue_word": bool(UNIQUE_CUE.search(t)), "overlaps": hits})
    return rows


def detection(gt, run):
    out = {}
    for layer, allowed in ABLATIONS.items():
        agg = {}
        for d, g in gt.items():
            if d not in run:
                continue
            fs = findings(run[d], allowed)
            pm = mask_of([f["bbox"] for f in fs], g["width"], g["height"])
            for it in g["items"]:
                c = cov(it["bbox"], pm) >= CAUGHT
                keys = ["all", "ctx_" + it.get("ctx", "field"), "group_" + g["group"], "lang_" + g["lang"], "cat_" + it["cat"]]
                if it["cat"] == "QUASI_IDENTIFIER":
                    keys.append("qi_cue" if UNIQUE_CUE.search(it["text"]) else "qi_nocue")
                for k in keys:
                    a = agg.setdefault(k, [0, 0]); a[0] += c; a[1] += 1
            # precision: personal data and combination facts count as correct targets
            gm = mask_of([i["bbox"] for i in g["items"] + g["combo"]], g["width"], g["height"])
            for f in fs:
                a = agg.setdefault("_boxes", [0, 0]); a[0] += cov(f["bbox"], gm) >= CORRECT; a[1] += 1
        out[layer] = {k: {"caught": v[0], "n": v[1], "pct": pct(*v)} for k, v in sorted(agg.items())}
    return out


def explicit_qi(gt, run):
    rows = []
    allowed = ABLATIONS["D_agentic"]
    for d, g in gt.items():
        if d not in run:
            continue
        acc = mask_of([f["bbox"] for f in findings(run[d], allowed)], g["width"], g["height"])
        anyf = mask_of([f["bbox"] for f in findings(run[d], allowed, accepted_only=False)], g["width"], g["height"])
        for it in g["items"]:
            if it["cat"] == "QUASI_IDENTIFIER":
                srcs = sorted({s for f in run[d]["findings"] if cov(it["bbox"], mask_of([f["bbox"]], g["width"], g["height"])) >= CAUGHT
                               for s in f["sources"]})
                rows.append({"page": d, "text": it["text"], "cue_word": bool(UNIQUE_CUE.search(it["text"])),
                             "redacted": bool(cov(it["bbox"], acc) >= CAUGHT), "suggested": bool(cov(it["bbox"], anyf) >= CAUGHT),
                             "sources": srcs})
    return rows


def combinations(gt, run):
    pairs = []
    for d, g in gt.items():
        if not d.endswith("_combo") or d not in run:
            continue
        c = d.replace("_combo", "_ctrl")
        if c not in run:
            continue
        row = {"pair": d[:-6]}
        for tag, doc, key in (("combo", d, "combo"), ("ctrl", c, "combo_ctrl")):
            gg, rr = gt[doc], run[doc]
            W, H = gg["width"], gg["height"]
            facts = []
            for fact in gg[key]:
                cover = [f for f in rr["findings"] if cov(fact["bbox"], mask_of([f["bbox"]], W, H)) >= CAUGHT]
                facts.append({"text": fact["text"],
                              "accepted": any(f.get("accepted", True) for f in cover),
                              "suggested": bool(cover),
                              "sources": sorted({s for f in cover for s in f["sources"]})})
            r = rr.get("risk") or {}
            row[tag] = {"risk": risk_of(rr), "first_round": r.get("score"), "summary": r.get("residual_summary") or r.get("summary"),
                        "flagged": risk_of(rr) >= 70 or len(rr.get("warnings") or []) > 0,
                        "surfaced": any(f["suggested"] for f in facts), "broken_in_export": any(f["accepted"] for f in facts),
                        "facts": facts}
        pairs.append(row)
    n = len(pairs)
    agg = {
        "pairs": n,
        "risk_higher_on_combination": sum(p["combo"]["risk"] > p["ctrl"]["risk"] for p in pairs),
        "risk_equal": sum(p["combo"]["risk"] == p["ctrl"]["risk"] for p in pairs),
        "mean_risk_combination": round(float(np.mean([p["combo"]["risk"] for p in pairs])), 1) if n else None,
        "mean_risk_control": round(float(np.mean([p["ctrl"]["risk"] for p in pairs])), 1) if n else None,
        "flagged_combination": sum(p["combo"]["flagged"] for p in pairs),
        "flagged_control": sum(p["ctrl"]["flagged"] for p in pairs),
        "surfaced": sum(p["combo"]["surfaced"] for p in pairs),
        "broken_in_export": sum(p["combo"]["broken_in_export"] for p in pairs),
        "control_facts_suggested": sum(f["suggested"] for p in pairs for f in p["ctrl"]["facts"]),
        "control_facts_redacted": sum(f["accepted"] for p in pairs for f in p["ctrl"]["facts"]),
        "control_facts": sum(len(p["ctrl"]["facts"]) for p in pairs),
    }
    return {"summary": agg, "pairs": pairs}


def triage(gt, run):
    allowed = ABLATIONS["D_agentic"]
    rows = []
    for d, g in gt.items():
        if d not in run:
            continue
        pm = mask_of([f["bbox"] for f in findings(run[d], allowed)], g["width"], g["height"])
        missed = sum(cov(it["bbox"], pm) < CAUGHT for it in g["items"])
        rr = run[d]
        rows.append({"page": d, "group": g["group"], "risk": risk_of(rr), "unread_ink": len(rr.get("warnings") or []),
                     "flagged": risk_of(rr) >= 70 or len(rr.get("warnings") or []) > 0, "missed": missed, "items": len(g["items"])})
    P, M = len(rows), sum(r["missed"] for r in rows)
    fp, fm = sum(r["flagged"] for r in rows), sum(r["missed"] for r in rows if r["flagged"])

    def ranks(x):
        order = np.argsort(x, kind="mergesort"); rk = np.empty(len(x)); rk[order] = np.arange(len(x))
        for v in set(x):                       # average ranks for ties
            idx = [i for i, xv in enumerate(x) if xv == v]; rk[idx] = np.mean(rk[idx])
        return rk
    rho = None
    if P > 2:
        a, b = ranks([r["risk"] for r in rows]), ranks([r["missed"] for r in rows])
        rho = round(float(np.corrcoef(a, b)[0, 1]), 3) if a.std() and b.std() else None
    return {"pages": P, "flagged": fp, "flagged_pct": pct(fp, P), "missed": M, "missed_on_flagged": fm,
            "missed_on_flagged_pct": pct(fm, M), "lift": round((fm / M) / (fp / P), 2) if M and fp else None,
            "spearman_risk_vs_missed": rho, "per_page": rows}


def policy_research(gt, strict, research):
    out = {}
    # 1. clinical content left visible
    for name, run in (("strict", strict), ("research", research)):
        vis = tot = 0
        lost = []
        for d, g in gt.items():
            if d not in run:
                continue
            pm = mask_of([f["bbox"] for f in findings(run[d], redacting_only=True)], g["width"], g["height"])
            for k in g["keep"]:
                tot += 1
                if cov(k["bbox"], pm) >= KEEP_HIT:
                    lost.append({"page": d, "kind": k["kind"], "text": k["text"]})
                else:
                    vis += 1
        out[f"clinical_visible_{name}"] = {"visible": vis, "n": tot, "pct": pct(vis, tot), "covered": lost}
    # 2-4 on the research run
    dates_ok = dates_n = dates_ok2 = 0
    date_rows = []
    role_ok = role_n = 0
    role_rows = []
    persons = {}   # (page, person) -> [(script, label)]
    expect_prefix = {"subject": "PERSON", "family": "RELATIVE", "professional": "STAFF"}
    for d, g in gt.items():
        if d not in research:
            continue
        W, H = g["width"], g["height"]
        fs = findings(research[d])
        pm = mask_of([f["bbox"] for f in fs], W, H)
        for it in g["items"]:
            if cov(it["bbox"], pm) < CAUGHT or it["cat"] in NON_TEXT:
                continue
            best = max(fs, key=lambda f: cov(it["bbox"], mask_of([f["bbox"]], W, H)))
            if it["cat"] in ("DATE", "DATE_OF_BIRTH"):
                want = expected_year(it["text"])
                ok = best.get("action") == "generalize_year" and best.get("label") == want
                want2 = expected_year_corrected(it["text"])
                ok2 = best.get("action") == "generalize_year" and best.get("label") == want2
                dates_ok += ok; dates_n += 1; dates_ok2 += ok2
                date_rows.append({"page": d, "text": it["text"], "label": best.get("label"), "action": best.get("action"),
                                  "expected": want, "ok": ok, "expected_corrected": want2, "ok_corrected": ok2})
            if it["cat"] == "PERSON_NAME":
                lab = best.get("label") or ""
                person = it["pid"].split("_")[0] if it.get("pid") else "name:" + it["text"]   # F2 pages carry no pid
                persons.setdefault((d, person), []).append((script(it["text"]), lab, it["text"]))
                want = expect_prefix.get(it.get("role"))
                if want:
                    ok = lab.startswith(f"[{want}-")
                    role_ok += ok; role_n += 1
                    role_rows.append({"page": d, "text": it["text"], "role": it.get("role"), "label": lab, "ok": ok})
    within_ok = within_n = cross_ok = cross_n = 0
    for (d, person), ms in persons.items():
        for sc in ("cjk", "latin"):
            labs = [m[1] for m in ms if m[0] == sc]
            if len(labs) >= 2:
                within_n += 1; within_ok += len(set(labs)) == 1
        cj, la = {m[1] for m in ms if m[0] == "cjk"}, {m[1] for m in ms if m[0] == "latin"}
        if cj and la:
            cross_n += 1; cross_ok += cj == la
    collisions = []
    by_page = {}
    for (d, person), ms in persons.items():
        for m in ms:
            by_page.setdefault((d, m[1]), set()).add(person)
    for (d, lab), ps in by_page.items():
        if lab and len(ps) > 1:
            collisions.append({"page": d, "label": lab, "persons": sorted(ps)})
    out["dates_to_year"] = {"ok": dates_ok, "n": dates_n, "pct": pct(dates_ok, dates_n), "rows": date_rows}
    out["dates_to_year_corrected"] = {"ok": dates_ok2, "n": dates_n, "pct": pct(dates_ok2, dates_n)}
    out["pseudonyms_within_script"] = {"consistent": within_ok, "n": within_n, "pct": pct(within_ok, within_n)}
    out["pseudonyms_cross_script"] = {"consistent": cross_ok, "n": cross_n, "pct": pct(cross_ok, cross_n)}
    out["pseudonym_collisions"] = collisions
    out["role_prefix"] = {"ok": role_ok, "n": role_n, "pct": pct(role_ok, role_n), "wrong": [r for r in role_rows if not r["ok"]]}
    out["persons"] = {f"{d}:{p}": ms for (d, p), ms in persons.items()}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus-only", action="store_true")
    ap.add_argument("--runs", help="results directory with strict/ and research/ (default eval/results_b70/claims_check)")
    args = ap.parse_args()
    global RUNS
    if args.runs:
        RUNS = Path(args.runs).resolve()
    gt = load_gt()
    res = {"corpus": {"pages": len(gt), "items": sum(len(g["items"]) for g in gt.values()),
                      "prose_items": sum(i.get("ctx") == "prose" for g in gt.values() for i in g["items"]),
                      "clinical_items": sum(len(g["keep"]) for g in gt.values()),
                      "combination_pairs": sum(1 for d in gt if d.endswith("_combo")),
                      "phrase_checks": corpus_checks(gt)}}
    print(json.dumps({k: v for k, v in res["corpus"].items() if k != "phrase_checks"}, ensure_ascii=False))
    for r in res["corpus"]["phrase_checks"]:
        print(f"  {r['kind']:11s} cue={str(r['cue_word']):5s} overlaps={r['overlaps']}  {r['text']}")
    if args.corpus_only:
        return
    strict, research = load_run("strict"), load_run("research")
    res["detection_strict"] = detection(gt, strict)
    res["detection_research"] = detection(gt, research)
    res["explicit_qi"] = explicit_qi(gt, strict)
    res["combinations"] = combinations(gt, strict)
    res["triage"] = triage(gt, strict)
    res["policy"] = policy_research(gt, strict, research)
    (RUNS / "summary.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))

    D = res["detection_strict"]
    print("\nDetection (strict), recall %:")
    for k in ("all", "ctx_field", "ctx_prose", "group_F1", "group_F2", "group_N", "group_C", "qi_cue", "qi_nocue"):
        print(f"  {k:10s} " + "  ".join(f"{L[:1]} {D[L].get(k, {}).get('pct')}" for L in ABLATIONS))
    print("  precision (boxes on personal data or combination facts): " +
          "  ".join(f"{L[:1]} {D[L].get('_boxes', {}).get('pct')}" for L in ABLATIONS))
    print("\nExplicit quasi-identifiers:")
    for r in res["explicit_qi"]:
        print(f"  cue={str(r['cue_word']):5s} redacted={str(r['redacted']):5s} suggested={str(r['suggested']):5s} {r['sources']}  {r['text']}")
    print("\nCombinations:", json.dumps(res["combinations"]["summary"]))
    for p in res["combinations"]["pairs"]:
        print(f"  {p['pair']}: risk {p['combo']['risk']} vs {p['ctrl']['risk']}; surfaced {p['combo']['surfaced']}; "
              f"broken {p['combo']['broken_in_export']}; ctrl suggested {[f['suggested'] for f in p['ctrl']['facts']]}")
    t = res["triage"]
    print(f"\nTriage: flagged {t['flagged']}/{t['pages']} pages ({t['flagged_pct']} %), holding {t['missed_on_flagged']}/{t['missed']} "
          f"missed items ({t['missed_on_flagged_pct']} %), lift {t['lift']}, Spearman {t['spearman_risk_vs_missed']}")
    P = res["policy"]
    print(f"\nPolicy: clinical visible strict {P['clinical_visible_strict']['pct']} %, research {P['clinical_visible_research']['pct']} %; "
          f"dates→year {P['dates_to_year']['pct']} % (corrected scoring {P['dates_to_year_corrected']['pct']} %); pseudonyms within {P['pseudonyms_within_script']['pct']} % "
          f"cross {P['pseudonyms_cross_script']['pct']} %; collisions {len(P['pseudonym_collisions'])}; role prefix {P['role_prefix']['pct']} %")


if __name__ == "__main__":
    main()

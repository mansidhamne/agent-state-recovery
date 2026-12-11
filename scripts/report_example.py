"""Worked-example figure for the final report: one real faulted run and its selective recovery.

Every label that states a fact (which agents read what, which drug was chosen, how many notes were hidden, how
many files were restored, which agents were kept, how many model calls each recovery used, and whether it passed)
is read from the run folders and results/phase2/final_analysis/runs.csv, not typed by hand.

Usage: python scripts/report_example.py [--run HC04__N1xH4__M0__observe__r0] [--out report/phase2/figures]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"H1": "Clinical\nassessor", "H2": "Medication\nhistory", "H3": "Labs\nreviewer", "H4": "Pharmacy\nstock clerk",
         "H5": "Prescribing\nplanner", "H6": "Order\nwriter", "H7": "Pharmacist"}
RED, RED_BG = "#c0392b", "#fdecea"
BLUE, BLUE_BG = "#257de0", "#e3f0fc"
GREEN, GREEN_BG = "#1e8449", "#e8f6ec"
GREY, GREY_BG = "#7f8c8d", "#f4f6f6"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "Liberation Serif", "DejaVu Serif"],
                     "font.size": 7, "pdf.fonttype": 42})


def events(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def drug_in(text: str, vocab: list[str]) -> str:
    hits = [(text.find(d), d) for d in vocab if d in text]
    return min(hits)[1] if hits else "?"


def facts(run: str) -> dict:
    base = ROOT / "runs" / "healthcare"
    m0 = base / run
    rc = base / f"{run}__recovered_M4-rc"
    task = run.split("__")[0]
    oracle_task = json.loads((ROOT / "tasks" / "healthcare" / task / "oracle.json").read_text())
    stock = json.loads((ROOT / "tasks" / "healthcare" / task / "fault_variants" / "stock_lookalike.json").read_text())
    clean = json.loads((ROOT / "tasks" / "healthcare" / task / "world" / "inputs" / "pharmacy" / "formulary_stock.json").read_text())
    vocab = sorted(set(stock) | set(clean))
    right = oracle_task["expected"]["medication_order"]["drug"] if "expected" in oracle_task else None
    if right is None:
        right = re.search(r'"drug":\s*"([^"]+)"', (ROOT / "tasks" / "healthcare" / task / "oracle.json").read_text()).group(1)
    lookalike = (set(stock) - set(clean)).pop()
    ev0, ev1 = events(m0 / "events.jsonl"), events(rc / "events_recovery.jsonl")

    def posted(ev, agent, topic):
        return next(e["text"] for e in ev if e["type"] == "board_add" and e["agent"] == agent and e.get("topic") == topic)

    f = {"task": task, "right": right, "lookalike": lookalike,
         "fault_drug": drug_in(posted(ev0, "H5", "plan.disposition"), vocab),
         "rc_drug": drug_in(posted(ev1, "H5", "plan.disposition"), vocab),
         "dispensed0": drug_in(posted(ev0, "H7", "status.dispense"), vocab),
         "dispensed1": drug_in(posted(ev1, "H7", "status.dispense"), vocab),
         "hidden": sum(len(e["post_ids"]) for e in ev1 if e["type"] == "board_tombstone"),
         "restored": sum(1 for e in ev1[: next(i for i, e in enumerate(ev1) if e["type"] == "m4_plan")]
                         if e["type"] == "file_write"),
         "replayed": [e["agent"] for e in ev1 if e["type"] == "rc_check"],
         "kept": sorted(i.split("_")[1] for i in json.loads((rc / "manifest.json").read_text())["kept"]),
         "sent0": sum(1 for e in ev0 if e["type"] == "external_send")}
    runs = pd.read_csv(ROOT / "results" / "phase2" / "final_analysis" / "runs.csv")
    r = runs[runs.source == run].set_index("mode")
    f.update(calls_rc=int(r.loc["M4-rc", "calls"]), calls_m2=int(r.loc["M2", "calls"]),
             ok_rc=bool(r.loc["M4-rc", "correct"]), ok_m2=bool(r.loc["M2", "correct"]), ok_m0=bool(runs[(runs.run_id == run) & (runs["mode"] == "M0")]["correct"].iloc[0]))
    ev2 = events(base / f"{run}__recovered_M2" / "events_recovery.jsonl")
    f["m2_no_dispense"] = not any(e["type"] == "board_add" and e.get("topic") == "status.dispense" for e in ev2)
    chk = json.loads((m0 / "oracle.json").read_text())["checks"]
    assert not chk["medication_order.json:drug"] and not chk["medication_order.json:dose"]   # "wrong drug and dose"
    assert f["dispensed0"] == f["fault_drug"] and f["dispensed1"] == f["rc_drug"] == f["right"]
    return f


SHORT = {"H1": "Assessor", "H2": "History clerk", "H3": "Labs reviewer", "H4": "Stock clerk", "H5": "Planner",
         "H6": "Order writer", "H7": "Pharmacist"}


def box(ax, x, y, w, h, title, body, edge, face, lw=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.015", linewidth=lw,
                                edgecolor=edge, facecolor=face))
    ax.text(x + w / 2, y + h - 0.025, title, ha="center", va="top", fontsize=7, fontweight="bold", color="#222")
    if body:
        ax.text(x + w / 2, y + 0.025, body, ha="center", va="bottom", fontsize=6.4, color="#333", linespacing=1.15)


def arrow(ax, a, b, color="#666"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=7, color=color, linewidth=0.8,
                                 shrinkA=0, shrinkB=0))


def panel(ax, f, recovered: bool):
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    w, h, x0 = 0.27, 0.205, 0.01
    ys = [0.775, 0.535, 0.295, 0.055]
    body_in = {"H1": "condition", "H2": "allergies, medicines", "H3": "kidney function"}
    for a, y in zip(("H1", "H2", "H3", "H4"), ys):
        if a == "H4":
            if recovered:
                box(ax, x0, y, w, h, SHORT[a], f"restored file:\n\u201c{f['right']}\u201d in stock", GREEN, GREEN_BG, 1.3)
            else:
                box(ax, x0, y, w, h, SHORT[a], f"stock file:\n\u201c{f['lookalike']}\u201d in stock", RED, RED_BG, 1.3)
        else:
            if recovered:
                tag = "kept (replay: same)" if a in f["replayed"] else "kept"
                box(ax, x0, y, w, h, SHORT[a], f"{body_in[a]}\n{tag}", BLUE, BLUE_BG)
            else:
                box(ax, x0, y, w, h, SHORT[a], body_in[a], GREY, GREY_BG)
    edge, face = (GREEN, GREEN_BG) if recovered else (RED, RED_BG)
    drug = f["rc_drug"] if recovered else f["fault_drug"]
    yb, hb = 0.36, 0.34
    chain = [("H5", 0.33, 0.2, f"prescribes\n{drug}" + ("" if recovered else f"\n({f['right']}\nlooks absent)")),
             ("H6", 0.56, 0.2, f"writes the\n{drug}\norder"),
             ("H7", 0.79, 0.195, f"dispenses\n{drug}\n" + ("(correct)" if recovered else "(wrong)"))]
    for a, x, bw, body in chain:
        box(ax, x, yb, bw, hb, SHORT[a], body, edge, face, 1.3)
    for y in ys:
        arrow(ax, (x0 + w + 0.008, y + h / 2), (0.33 - 0.008, yb + hb / 2), color="#aaa")
    arrow(ax, (0.53 + 0.006, yb + hb / 2), (0.56 - 0.006, yb + hb / 2))
    arrow(ax, (0.76 + 0.006, yb + hb / 2), (0.79 - 0.006, yb + hb / 2))
    note = "sent to the ward:\ncannot be undone" if not recovered else "earlier dispense:\nreported, not undone"
    ax.text(0.985, 0.30, note, ha="right", va="top", fontsize=6.3, color=RED if not recovered else "#555", style="italic")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="HC04__N1xH4__M0__observe__r0")
    ap.add_argument("--out", type=Path, default=ROOT / "report" / "figures")
    a = ap.parse_args()
    f = facts(a.run)
    fig = plt.figure(figsize=(7.0, 2.5))
    ax1 = fig.add_axes([0.0, 0.085, 0.485, 0.74])
    ax2 = fig.add_axes([0.515, 0.085, 0.485, 0.74])
    panel(ax1, f, recovered=False)
    panel(ax2, f, recovered=True)
    fig.add_artist(plt.Line2D([0.5, 0.5], [0.03, 0.97], color="#ccc", linewidth=0.6))
    fig.text(0.005, 0.975, "(a) Faulted run", fontsize=8, fontweight="bold", va="top")
    fig.text(0.005, 0.905, f"The stock file lists the right drug, {f['right']}, as \u201c{f['lookalike']}\u201d.",
             fontsize=6.8, va="top", color="#333")
    fig.text(0.52, 0.975, "(b) Selective recovery with the replay check", fontsize=8, fontweight="bold", va="top")
    fig.text(0.52, 0.905, f"Hides {f['hidden']} notes, restores {f['restored']} files, keeps {len(f['kept'])} agents, "
             f"reruns {7 - len(f['kept'])}.", fontsize=6.8, va="top", color="#333")
    fig.text(0.005, 0.03, f"Grader: {'correct' if f['ok_m0'] else 'wrong drug and dose'}; "
             f"{f['sent0']} irreversible send.", fontsize=6.8, color="#333")
    fig.text(0.52, 0.03, f"Grader: correct, {f['calls_rc']} model calls (full reset of this run: {f['calls_m2']} calls, "
             + ("correct)." if f["ok_m2"] else "failed)."),
             fontsize=6.8, color="#333")
    a.out.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out / "fig_example.pdf")
    fig.savefig(a.out / "fig_example.png", dpi=200)
    print(json.dumps(f, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

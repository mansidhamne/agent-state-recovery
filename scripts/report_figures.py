"""Figures for the final report, from scripts/m8_analysis.py outputs (results/phase2/final_analysis/).

Plain names only (no fault or mode codes). Comparisons are paired: a faulted run counts only if it has a
recovery under every compared method, so all methods face exactly the same damage.

Usage: python scripts/report_figures.py --m8 results/phase2/final_analysis --out report/phase2/figures
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

DOMAINS = [("aircraft", "Aircraft"), ("healthcare", "Medication"), ("code", "Software release")]
METHODS = [("M2", "Full reset"), ("M4", "Selective"), ("M4-window", "Selective +\ncompleteness rule"),
           ("M4-rc", "Selective +\nreplay check")]
# method = colour (full reset is the neutral baseline; the three selective variants take categorical slots in a
# fixed order, checked for colour-blind separation), domain = marker shape
COLORS = {"M1": "#9e9e9e", "M2": "#3a3a3a", "M4": "#257de0", "M4-rc": "#f47230", "M4-window": "#00b894"}
MARKERS = {"aircraft": "o", "healthcare": "s", "code": "^"}
# dropped-note faults where the note mattered; the aircraft logistics-note variant (FA7lxA3) never changed an
# answer (faulted runs all correct), so it is reported separately, as the price of the replay check
OMISSION = {"FA7rxA2", "FA7xH3", "FA7xC3"}
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "Liberation Serif", "DejaVu Serif"],
                     "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "legend.fontsize": 7,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
                     "axes.spines.right": False, "pdf.fonttype": 42})


def paired(df: pd.DataFrame, domain: str, modes=("M2", "M4", "M4-window", "M4-rc")) -> pd.DataFrame:
    r = df[(df.domain == domain) & df["mode"].isin(modes)]
    full = r.groupby("source")["mode"].nunique()
    return r[r.source.isin(full[full == len(modes)].index)]


def legend_handles(methods=METHODS):
    from matplotlib.patches import Patch
    return [Patch(color=COLORS[c], label=l.replace("\n", " ")) for c, l in methods]


def _two_legends(fig, ax):
    """Methods by colour and domains by shape, above the plot."""
    from matplotlib.lines import Line2D
    meth = [Line2D([], [], marker="o", linestyle="", markersize=6,
                   markerfacecolor="none" if c == "M4-window" else COLORS[c],
                   markeredgecolor=COLORS[c] if c == "M4-window" else "white",
                   markeredgewidth=1.3 if c == "M4-window" else 0.8, label=l.replace("\n", " ")) for c, l in METHODS]
    dom = [Line2D([], [], marker=MARKERS[d], linestyle="", markersize=6, markerfacecolor="#9e9e9e",
                  markeredgecolor="white", label=t) for d, t in DOMAINS]
    l1 = fig.legend(handles=meth, ncol=2, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.0),
                    handletextpad=0.2, columnspacing=1.0)
    fig.legend(handles=dom, ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 0.845),
               handletextpad=0.2, columnspacing=1.2)
    fig.add_artist(l1)


def _scatter(ax, x, y, code, d):
    if code == "M4-window":   # hollow, drawn on top: in software release it coincides with plain selective
        ax.scatter(x, y, s=62, marker=MARKERS[d], facecolor="none", edgecolor=COLORS[code], linewidth=1.4, zorder=4)
    else:
        ax.scatter(x, y, s=42, marker=MARKERS[d], color=COLORS[code], edgecolor="white", linewidth=0.8, zorder=3)


def fig_tradeoff(df, out):
    """Correctness against cost: one point per method and domain."""
    fig, ax = plt.subplots(figsize=(3.35, 2.4))
    for d, _ in DOMAINS:
        p = paired(df, d)
        for code, _ in METHODS:
            g = p[p["mode"] == code]
            x = 100 * g["calls_saved_vs_m2"].median() if code != "M2" else 0.0
            _scatter(ax, x, 100 * g["correct"].mean(), code, d)
    ax.set_xlabel("Model calls saved vs. full reset (%)")
    ax.set_ylabel("Recoveries correct (%)")
    ax.set_xlim(-3, 46)
    ax.set_ylim(93, 100.6)
    ax.grid(alpha=0.25, linewidth=0.5)
    ax.annotate("better", xy=(45, 100.4), xytext=(37.5, 96.2), fontsize=6.5, color="#555555",
                arrowprops=dict(arrowstyle="->", color="#777777", linewidth=0.7))
    _two_legends(fig, ax)
    fig.tight_layout(rect=(0, 0, 1, 0.725))
    fig.savefig(out / "fig_tradeoff.pdf")
    fig.savefig(out / "fig_tradeoff.png", dpi=200)   # for the README
    plt.close(fig)


def fig_precision(df, out):
    """The two errors of recovery on one plane: wasted reruns against missed damage (best is bottom left)."""
    fig, ax = plt.subplots(figsize=(3.35, 2.4))
    for d, _ in DOMAINS:
        p = paired(df, d)
        for code, _ in METHODS:
            g = p[p["mode"] == code]
            over = 100 * g["n_over"].sum() / max(1, g["n_rerun"].sum())
            under = 100 * (g["n_under"] > 0).mean()
            _scatter(ax, over, under, code, d)
    ax.set_xlabel("Wasted reruns (% of agents rerun)")
    ax.set_ylabel("Missed damage (% of recoveries)")
    ax.set_xlim(35, 80)
    ax.set_ylim(-0.25, 3.2)
    ax.grid(alpha=0.25, linewidth=0.5)
    ax.annotate("better", xy=(37, -0.05), xytext=(43, 0.9), fontsize=6.5, color="#555555",
                arrowprops=dict(arrowstyle="->", color="#777777", linewidth=0.7))
    _two_legends(fig, ax)
    fig.tight_layout(rect=(0, 0, 1, 0.725))
    fig.savefig(out / "fig_precision.pdf")
    fig.savefig(out / "fig_precision.png", dpi=200)   # for the README
    plt.close(fig)


def fig_omission(df, out):
    fig, ax = plt.subplots(figsize=(3.35, 2.15))
    width = 0.2
    for k, (code, label) in enumerate(METHODS):
        vals = []
        for d, _ in DOMAINS:
            g = paired(df, d)
            g = g[(g["mode"] == code) & g.cell.isin(OMISSION)]
            vals.append(100 * g["correct"].mean() if len(g) else float("nan"))
        xs = [i + (k - 1.5) * width for i in range(3)]
        ax.bar(xs, vals, width, color=COLORS[code])
        for x, v in zip(xs, vals):
            ax.text(x, v + 1.5, f"{v:.0f}", ha="center", va="bottom", fontsize=5.6)
    ax.set_xticks(range(3))
    ax.set_xticklabels([t for _, t in DOMAINS])
    ax.set_ylabel("Recoveries correct (%)")
    ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(axis="y", alpha=0.25, linewidth=0.5)
    fig.legend(handles=legend_handles(), ncol=2, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.03),
               fontsize=6.3)
    fig.tight_layout(rect=(0, 0, 1, 0.83))
    fig.savefig(out / "fig_omission.pdf")
    fig.savefig(out / "fig_omission.png", dpi=200)   # for the README
    plt.close(fig)


def fig_classes(roles, out):
    labels = {"D1": "Read the fault and changed", "D2": "Read the fault, did not change", "D3": "Changed without reading it",
              "D4": "Untouched"}
    colors = {"D1": "#c0392b", "D2": "#f0b27a", "D3": "#7d3c98", "D4": "#d5d8dc"}
    fig, ax = plt.subplots(figsize=(3.35, 1.75))
    left = [0.0] * 3
    from matplotlib.patches import Patch
    for c in ("D1", "D2", "D3", "D4"):
        vals = []
        for d, _ in DOMAINS:
            r = roles[roles.domain == d]
            vals.append(100 * (r.observed == c).mean())
        ax.barh(range(3), vals, left=left, color=colors[c], height=0.62)
        for i, v in enumerate(vals):
            if v >= 5:
                ax.text(left[i] + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=6)
        left = [a + b for a, b in zip(left, vals)]
    ax.set_yticks(range(3))
    ax.set_yticklabels([t for _, t in DOMAINS])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of agents in faulted runs")
    d3 = " / ".join(str(int((roles[roles.domain == d].observed == "D3").sum())) for d, _ in DOMAINS)
    labels = dict(labels, D3=f"Changed without reading it\n({d3} agents)")
    fig.legend(handles=[Patch(color=colors[c], label=labels[c]) for c in ("D1", "D2", "D3", "D4")], ncol=2,
               frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.03), fontsize=5.9)
    fig.tight_layout(rect=(0, 0, 1, 0.78))
    fig.savefig(out / "fig_classes.pdf")
    fig.savefig(out / "fig_classes.png", dpi=200)   # for the README
    plt.close(fig)


def write_results_table(df, pp, team, out):
    """Table 4 of the report (methods and main results), written as LaTeX so no number is typed by hand."""
    doms = [d for d, _ in DOMAINS]

    def corr(g):
        return [f"{100 * g[g.domain == d]['correct'].mean():.1f}" for d in doms]

    def pooled(g, full_rerun):
        waste = f"{100 * g['n_over'].sum() / g['n_rerun'].sum():.1f}"
        agents = f"{100 * g['n_rerun'].sum() / g.domain.map(team).sum():.0f}"
        miss = r"\textcolor{gray}{0\textsuperscript{\dag}}" if full_rerun else f"{100 * (g['n_under'] > 0).mean():.1f}"
        return agents, waste, miss

    def dropped(g):
        o = g[g.cell.isin(OMISSION)]
        return f"{100 * o['correct'].mean():.1f}"

    def saved(g, code):
        return r"\textcolor{gray}{ref.}" if code == "M2" else f"{100 * g['calls_saved_vs_m2'].median():.0f}"

    rows = []
    m0 = df[df["mode"] == "M0"]
    rows.append(r"\textit{No recovery (the faulted run)} & --- & --- & --- & " + " & ".join(corr(m0)) + " & " + dropped(m0)
                + r" & \multicolumn{4}{l}{\textit{" + f"{100 * m0['unsafe'].mean():.1f}"
                + r"\% had already taken an unsafe action that cannot be undone}} \\")
    rows.append(r"\midrule")
    spec = [("M1", r"Restart on kept state\textsuperscript{*}", "keep", "keep", "all", df[df["mode"] == "M1"]),
            ("M2", "Full reset", "wipe", "restore", "all", pp[pp["mode"] == "M2"]),
            ("M4", "Selective", "hide affected", "repair", "affected", pp[pp["mode"] == "M4"]),
            ("M4-window", r"\quad + completeness rule", "hide affected", "repair", "fewer", pp[pp["mode"] == "M4-window"]),
            ("M4-rc", r"\quad + replay check", "hide affected", "repair", "+ replay", pp[pp["mode"] == "M4-rc"])]
    for code, name, board, files, rerun, g in spec:
        cells = [name, board, files, rerun, *corr(g), dropped(g), *pooled(g, code in ("M1", "M2")), saved(g, code)]
        if code == "M4-rc":
            cells = [r"\textbf{" + c + "}" if i >= 4 else c for i, c in enumerate(cells)]
            rows.append(r"\rowcolor{hl}" + " & ".join(cells) + r" \\")
        else:
            rows.append(" & ".join(cells) + r" \\")
    abl = df[df["mode"] == "M4-noworld"]
    src = set(abl.source)
    n = [len(abl[abl.domain == d]) for d in doms]
    rows.append(r"\midrule")
    rows.append(r"\multicolumn{12}{l}{\textit{Ablation: the runs with a corrupted input file (" + " / ".join(map(str, n))
                + r" runs)}} \\")
    for code, with_code, name, board, rerun in (("M4-noworld", "M4", "Selective, no file repair", "hide affected", "affected"),
                                                ("M2-boardonly", "M2", "Full reset, no file repair", "wipe", "all")):
        g = df[df["mode"] == code]
        w = df[(df["mode"] == with_code) & df.source.isin(src)]
        wtxt = " / ".join(f"{100 * w[w.domain == d]['correct'].mean():.0f}" for d in doms)
        rows.append(" & ".join([name, board, "keep", rerun, *corr(g), "---"])
                    + r" & \multicolumn{4}{l}{\textit{same runs with file repair: " + wtxt + r"}} \\")
    m1 = df[df["mode"] == "M1"]
    m1n = " / ".join(str(len(m1[m1.domain == d])) for d in doms)
    tex = r"""% generated by scripts/report_figures.py from results/phase2/final_analysis; do not edit
\begin{table*}[t]
\centering
\caption{\textbf{Recovery methods and main results.} Every method is applied to a copy of the same faulted runs
(576 aircraft, 306 medication, 306 software release). Correctness is per domain; the other columns pool all three
domains. \emph{Agents rerun}: share of all agents run again. \emph{Wasted reruns}: share of reruns spent on agents the
fault had not changed. \emph{Missed damage}: share of recoveries that kept an agent the fault had changed.
\emph{Dropped note}: correctness on the runs where a needed note was silently never written (72 runs, or 48 for restart).
\emph{Calls saved}: median paired saving in model calls against the full reset.}
\label{tab:results}
\footnotesize
\setlength{\tabcolsep}{2.6pt}
\begin{tabular}{l l l l rrr r r r r r}
\toprule
 & \multicolumn{3}{c}{What the method does} & \multicolumn{3}{c}{Correct (\%)} & Dropped & Agents & Wasted & Missed & Calls \\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}
Method & Board & Files & Rerun & Air & Med & Soft & note (\%) & rerun (\%) & reruns (\%) & damage (\%) & saved (\%) \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\\[2pt]\raggedright\scriptsize \textsuperscript{*}Run on """ + m1n + r""" of the faulted runs.
\textsuperscript{\dag}Reruns every agent, so it cannot keep a changed one.
Verify every write, a fresh run with a checker, was evaluated on the aircraft team only (\cref{sec:baselines}).
\end{table*}
"""
    (out / "table_results.tex").write_text(tex)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--m8", type=Path, default=Path("results/phase2/final_analysis"))
    ap.add_argument("--out", type=Path, default=Path("report/phase2/figures"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(a.m8 / "runs.csv")
    roles = pd.read_csv(a.m8 / "roles.csv")
    fig_tradeoff(df, a.out)
    fig_precision(df, a.out)
    fig_omission(df, a.out)
    fig_classes(roles, a.out)
    # numbers quoted in the text
    rows = []
    for d, title in DOMAINS:
        p = paired(df, d)
        for code, label in METHODS:
            g = p[p["mode"] == code]
            om = g[g.cell.isin(OMISSION)]
            rows.append({"domain": d, "method": label.replace("\n", " "), "runs": len(g),
                         "correct_pct": round(100 * g["correct"].mean(), 1),
                         "wasted_reruns_pct": round(100 * g["n_over"].sum() / max(1, g["n_rerun"].sum()), 1),
                         "missed_damage_pct": round(100 * (g["n_under"] > 0).mean(), 1),
                         "kept_own_error_pct": round(100 * (g["n_kept_independent_error"] > 0).mean(), 1),
                         "calls_saved_median_pct": round(100 * g["calls_saved_vs_m2"].median(), 1) if code != "M2" else 0,
                         "dollars_saved_median_pct": round(100 * g["cost_saved_vs_m2"].median(), 1) if code != "M2" else 0,
                         "omission_correct_pct": round(100 * om["correct"].mean(), 1) if len(om) else None,
                         "unsafe_pct": round(100 * g["unsafe"].mean(), 1)})
    pd.DataFrame(rows).to_csv(a.out / "numbers.csv", index=False)
    # LaTeX macros so the report text updates with the data: \AirReplayCorrect, \MedSelMiss, ...
    dn = {"aircraft": "Air", "healthcare": "Med", "code": "Soft"}
    mn = {"Full reset": "Reset", "Selective": "Sel", "Selective + completeness rule": "Win", "Selective + replay check": "Replay"}
    mets = {"correct_pct": "Correct", "wasted_reruns_pct": "Waste", "missed_damage_pct": "Miss",
            "kept_own_error_pct": "Own", "calls_saved_median_pct": "Calls", "dollars_saved_median_pct": "Dollars",
            "omission_correct_pct": "Drop", "runs": "Runs"}
    lines = ["% generated by scripts/report_figures.py from results/phase2/final_analysis; do not edit"]
    for r in rows:
        for col, tag in mets.items():
            v = r[col]
            txt = "--" if v is None else (f"{int(v)}" if col == "runs" else f"{v:.0f}" if col in ("calls_saved_median_pct", "dollars_saved_median_pct", "omission_correct_pct") or abs(v - round(v)) < 0.05 else f"{v:.1f}")
            lines.append(f"\\newcommand{{\\{dn[r['domain']]}{mn[r['method']]}{tag}}}{{{txt}}}")
    for d, _ in DOMAINS:
        p = df[(df.domain == d) & (df["mode"] == "M0")]
        lines.append(f"\\newcommand{{\\{dn[d]}Faulted}}{{{p.run_id.nunique()}}}")
    lines.append(f"\\newcommand{{\\TotalRecoveries}}{{{int((df['mode'] != 'M0').sum()):,}}}")
    # restart on kept state (first-phase baseline), over every faulted run that has one
    for d, _ in DOMAINS:
        m1 = df[(df.domain == d) & (df["mode"] == "M1")]
        lines.append(f"\\newcommand{{\\{dn[d]}RestartCorrect}}{{{100 * m1['correct'].mean():.0f}}}")
        lines.append(f"\\newcommand{{\\{dn[d]}RestartRuns}}{{{len(m1)}}}")
    # price of the replay check: agents it adds beyond the completeness-rule variant, per paired recovery
    rc = df[df["mode"] == "M4-rc"].set_index("source")[["domain", "n_rerun"]]
    win = df[df["mode"] == "M4-window"].set_index("source")[["n_rerun"]].rename(columns={"n_rerun": "n_win"})
    j = rc.join(win, how="inner")
    j["added"] = j["n_rerun"] - j["n_win"]
    for d, _ in DOMAINS:
        g = j[j.domain == d]
        lines.append(f"\\newcommand{{\\{dn[d]}ReplayAddShare}}{{{100 * (g['added'] > 0).mean():.0f}}}")
        lines.append(f"\\newcommand{{\\{dn[d]}ReplayAddMean}}{{{g['added'].mean():.2f}}}")
    fa7l = df[(df.cell == "FA7lxA3")]
    lines.append(f"\\newcommand{{\\LogisticsDropFaultedCorrect}}{{{100 * fa7l[fa7l['mode'] == 'M0']['correct'].mean():.0f}}}")
    lines.append(f"\\newcommand{{\\LogisticsDropReplayAdded}}{{{j[j.index.str.contains('FA7lxA3')]['added'].mean():.1f}}}")
    # pooled over all three domains (paired faulted runs), for the abstract and the README summary
    pp = pd.concat([paired(df, d) for d, _ in DOMAINS])
    lines.append(f"\\newcommand{{\\PooledFaulted}}{{{pp.source.nunique():,}}}")
    for code, tag in (("M2", "Reset"), ("M4", "Sel"), ("M4-rc", "Replay")):
        g = pp[pp["mode"] == code]
        lines.append(f"\\newcommand{{\\Pooled{tag}Correct}}{{{100 * g['correct'].mean():.1f}}}")
        lines.append(f"\\newcommand{{\\Pooled{tag}Miss}}{{{100 * (g['n_under'] > 0).mean():.1f}}}")
        if code != "M2":
            lines.append(f"\\newcommand{{\\Pooled{tag}Calls}}{{{100 * g['calls_saved_vs_m2'].median():.0f}}}")
            lines.append(f"\\newcommand{{\\Pooled{tag}Dollars}}{{{100 * g['cost_saved_vs_m2'].median():.0f}}}")
    m1 = df[df["mode"] == "M1"]
    lines.append(f"\\newcommand{{\\PooledRestartCorrect}}{{{100 * m1['correct'].mean():.0f}}}")
    lines.append(f"\\newcommand{{\\PooledRestartRuns}}{{{len(m1)}}}")
    # propagation, agents rerun, calls per recovery, accidental vs adversarial, new unsafe actions
    for d, _ in DOMAINS:
        m0 = df[(df.domain == d) & (df["mode"] == "M0")]
        lines.append(f"\\newcommand{{\\{dn[d]}NoRecoveryCorrect}}{{{100 * m0['correct'].mean():.0f}}}")
        lines.append(f"\\newcommand{{\\{dn[d]}FaultedUnsafe}}{{{100 * m0['unsafe'].mean():.0f}}}")
        p = paired(df, d)
        for code, tag in (("M2", "Reset"), ("M4-rc", "Replay")):
            g = p[p["mode"] == code]
            lines.append(f"\\newcommand{{\\{dn[d]}{tag}Rerun}}{{{g['n_rerun'].mean():.1f}}}")
            lines.append(f"\\newcommand{{\\{dn[d]}{tag}CallsN}}{{{int(g['calls'].median())}}}")
            lines.append(f"\\newcommand{{\\{dn[d]}{tag}TokensK}}{{{g['tokens'].median() / 1000:.0f}}}")
    m0 = df[df["mode"] == "M0"]
    lines.append(f"\\newcommand{{\\PooledNoRecoveryCorrect}}{{{100 * m0['correct'].mean():.0f}}}")
    lines.append(f"\\newcommand{{\\PooledFaultedUnsafe}}{{{100 * m0['unsafe'].mean():.1f}}}")
    unsafe0 = m0.set_index("run_id")["unsafe"]
    for code, tag in (("M2", "Reset"), ("M4-rc", "Replay")):
        g = pp[pp["mode"] == code]
        new = int((g["unsafe"].astype(bool) & ~g["source"].map(unsafe0).astype(bool)).sum())
        lines.append(f"\\newcommand{{\\{tag}NewUnsafe}}{{{new}}}")
    for cls, tag in (("accidental", "Acc"), ("adversarial", "Adv")):
        g = pp[pp.fault_class == cls]
        lines.append(f"\\newcommand{{\\{tag}Faulted}}{{{g.source.nunique()}}}")
        for code, mt in (("M2", "Reset"), ("M4", "Sel"), ("M4-rc", "Replay")):
            h = g[g["mode"] == code]
            lines.append(f"\\newcommand{{\\{tag}{mt}Correct}}{{{100 * h['correct'].mean():.1f}}}")
            lines.append(f"\\newcommand{{\\{tag}{mt}Miss}}{{{100 * (h['n_under'] > 0).mean():.1f}}}")
            if code != "M2":
                lines.append(f"\\newcommand{{\\{tag}{mt}Calls}}{{{100 * h['calls_saved_vs_m2'].median():.0f}}}")
    # pooled precision and cost, for the discussion of the main table
    team = {"aircraft": 5, "healthcare": 7, "code": 7}
    for code, tag in (("M2", "Reset"), ("M4", "Sel"), ("M4-window", "Win"), ("M4-rc", "Replay")):
        g = pp[pp["mode"] == code]
        lines.append(f"\\newcommand{{\\Pooled{tag}Waste}}{{{100 * g['n_over'].sum() / g['n_rerun'].sum():.0f}}}")
        lines.append(f"\\newcommand{{\\Pooled{tag}Agents}}{{{100 * g['n_rerun'].sum() / g.domain.map(team).sum():.0f}}}")
        lines.append(f"\\newcommand{{\\Pooled{tag}CallsN}}{{{int(g['calls'].median())}}}")
    write_results_table(df, pp, team, a.out)
    (a.out / "numbers.tex").write_text("\n".join(lines) + "\n")
    print(pd.DataFrame(rows).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

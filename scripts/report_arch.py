"""Architecture figure for the final report (plain language). python scripts/report_arch.py report/phase2/figures

Drawn at its printed size (7 in wide, the full text block), so the font sizes below are the sizes on the page:
8 pt inside boxes, 9-9.5 pt for headings.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch  # noqa: E402

plt.rcParams.update({"font.family": "serif",
                     "font.serif": ["Times New Roman", "Times", "Liberation Serif", "DejaVu Serif"], "pdf.fonttype": 42})
RED, GREEN, BLUE, GREY, GOLD, PURPLE = "#c0392b", "#1e8449", "#2e86c1", "#5d6d7e", "#b7950b", "#7d3c98"
BODY, NOTE, HEAD, TITLE = 8, 7.5, 9, 9.5


def box(ax, x, y, w, h, text, ec, fc="white", fs=BODY, lw=1.2, ls="-", weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.01", ec=ec, fc=fc, lw=lw,
                                ls=ls))
    if text:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight=weight, linespacing=1.15)


def arrow(ax, x1, y1, x2, y2, c=GREY, ls="-", lw=1.0, rad=0.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=8, color=c, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=1, shrinkB=1))


fig = plt.figure(figsize=(7.0, 3.8))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

# ---- (a) a faulted run -------------------------------------------------------------------------------------------
ax.text(0.008, 0.985, "(a)  A faulted run: one wrong note spreads", fontsize=TITLE, weight="bold", va="top")
ax.text(0.992, 0.985, "red: built on the faulty note    green: never saw it", fontsize=NOTE, color=GREY, va="top",
        ha="right")
ya, ha = 0.75, 0.13
box(ax, 0.008, ya, 0.075, ha, "Input\nfiles", GREY, "#f2f3f4")
agents = [("Fault\nanalyst", RED), ("Records\nclerk", GREEN), ("Planner", RED), ("Work-order\nwriter", RED),
          ("Dispatcher", RED)]
aw, step = 0.105, 0.123
xs = [0.103 + i * step for i in range(5)]
for (name, c), x in zip(agents, xs):
    box(ax, x, ya, aw, ha, name, c, "#fdedec" if c == RED else "#e9f7ef")
arrow(ax, 0.083, ya + ha / 2, xs[0], ya + ha / 2)
for i in range(4):
    arrow(ax, xs[i] + aw, ya + ha / 2, xs[i + 1], ya + ha / 2)
xo = 0.735
arrow(ax, xs[4] + aw, ya + ha / 2, xo, ya + ha / 2)
box(ax, xo, ya, 0.257, ha, "Files written, order sent to\na vendor (cannot be recalled)", PURPLE, "#f4ecf7")

yb, hb = 0.535, 0.14
box(ax, 0.103, yb, 0.6, hb, "", BLUE, "#eaf2f8")
ax.text(0.113, yb + hb / 2, "Shared\nboard", fontsize=HEAD, color=BLUE, weight="bold", va="center", linespacing=1.1)
notes = [("wrong\ndiagnosis", RED, True), ("stock", GREEN, False), ("history", GREEN, False), ("plan", RED, False),
         ("work\norder", RED, False), ("dispatch", RED, False)]
nw, nstep = 0.074, 0.0835
nx = [0.198 + i * nstep for i in range(6)]
for (t, c, bold), x in zip(notes, nx):
    box(ax, x, yb + 0.02, nw, hb - 0.04, t, c, "white", fs=NOTE, lw=2.2 if bold else 1)
arrow(ax, xs[0] + aw / 2, ya, nx[0] + nw / 2, yb + hb - 0.02, RED)                               # analyst posts it
arrow(ax, nx[0] + nw / 2 + 0.012, yb + hb - 0.02, xs[2] + aw / 2, ya, RED, ls="--", rad=-0.25)  # planner's search
ax.text(xs[2] + aw / 2 + 0.012, ya - 0.05, "the planner's search returns it", fontsize=NOTE, color=RED, style="italic")
box(ax, xo, yb, 0.257, hb, "Every action is logged by the harness:\nsearches with the notes returned, file\n"
    "reads with content hashes, notes, file\nwrites with the old copy, outside sends", GREY, "#f8f9f9", fs=NOTE,
    ls="--")

# ---- (b) selective recovery ----------------------------------------------------------------------------------------
ax.text(0.008, 0.465, "(b)  Selective recovery, given the log and the faulty note", fontsize=TITLE, weight="bold",
        va="top")
steps = [("1  Trace", "Follow the log from the\nfaulty note to every agent,\nnote and file that used it"),
         ("2  Repair the board", "Hide the affected notes\n(they stay in the log)"),
         ("3  Repair the files", "Undo affected writes;\nput back clean inputs"),
         ("4  Replay check", "Rerun the kept agents'\nsearches on the repaired\nboard; if results change,\nrerun those agents too"),
         ("5  Rerun", "Rerun only the affected\nagents; keep the others'\nwork")]
w, gap = 0.18, 0.018
ys, hs = 0.15, 0.225
for i, (head, body) in enumerate(steps):
    x = 0.008 + i * (w + gap)
    c = RED if "Replay" in head else GOLD
    box(ax, x, ys, w, hs, "", c, "#fef9e7" if c == GOLD else "#fdedec")
    ax.text(x + w / 2, ys + hs - 0.03, head, ha="center", va="top", fontsize=HEAD, weight="bold", color=c)
    ax.text(x + w / 2, ys + (hs - 0.07) / 2, body, ha="center", va="center", fontsize=BODY, linespacing=1.15)
    if i < 4:
        arrow(ax, x + w, ys + hs / 2, x + w + gap, ys + hs / 2, GOLD)
ax.text(0.008, 0.06, "Actions that cannot be undone (an order placed, a drug dispensed, a package published) are reported, "
        "never counted as recovered.\nThe same machinery runs unchanged on the two seven-agent teams: hospital "
        "medication ordering and software release triage.", fontsize=NOTE, color=PURPLE, va="center", linespacing=1.2)

out = Path(sys.argv[1] if len(sys.argv) > 1 else "report/phase2/figures")
fig.savefig(out / "fig_arch.pdf")
fig.savefig(out / "fig_arch.png", dpi=200)

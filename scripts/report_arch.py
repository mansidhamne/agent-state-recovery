"""Architecture figure for the final report (plain language). python scripts/report_arch.py report/figures"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch  # noqa: E402

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"], "pdf.fonttype": 42})
RED, GREEN, BLUE, GREY, GOLD, PURPLE = "#c0392b", "#1e8449", "#2e86c1", "#5d6d7e", "#b7950b", "#7d3c98"


def box(ax, x, y, w, h, text, ec, fc="white", fs=7, lw=1.2, ls="-", weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.012", ec=ec, fc=fc, lw=lw, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight=weight, wrap=True)


def arrow(ax, x1, y1, x2, y2, c=GREY, ls="-", lw=1.0, rad=0.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=7, color=c, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}"))


fig = plt.figure(figsize=(7.0, 2.85))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0.05, 1)
ax.axis("off")

ax.text(0.01, 0.965, "1  A faulted run: one wrong post spreads", fontsize=8.5, weight="bold", va="top")
box(ax, 0.01, 0.74, 0.085, 0.13, "Input\nfiles", GREY, "#f2f3f4")
agents = [("Fault\nanalyst", RED), ("Records\nclerk", GREEN), ("Planner", RED), ("Work-order\nwriter", RED), ("Dispatcher", RED)]
xs = [0.125 + i * 0.118 for i in range(5)]
for (name, c), x in zip(agents, xs):
    box(ax, x, 0.74, 0.1, 0.13, name, c, "#fdedec" if c == RED else "#e9f7ef", fs=7)
for i in range(4):
    arrow(ax, xs[i] + 0.1, 0.805, xs[i + 1], 0.805)
arrow(ax, 0.095, 0.805, xs[0], 0.805)
box(ax, 0.73, 0.74, 0.115, 0.13, "Files written,\norder sent to a\nvendor (cannot\nbe recalled)", PURPLE, "#f4ecf7", fs=6.2)
arrow(ax, xs[4] + 0.1, 0.805, 0.73, 0.805)
# board
box(ax, 0.125, 0.54, 0.57, 0.12, "", BLUE, "#eaf2f8")
ax.text(0.135, 0.6, "Shared\nboard", fontsize=7, color=BLUE, weight="bold", va="center")
posts = [("wrong\ndiagnosis", RED, True), ("stock", GREEN, False), ("history", GREEN, False), ("plan", RED, False),
         ("work\norder", RED, False), ("dispatch", RED, False)]
for i, (t, c, bold) in enumerate(posts):
    box(ax, 0.232 + i * 0.075, 0.56, 0.064, 0.08, t, c, "white", fs=5.8, lw=2 if bold else 1)
arrow(ax, xs[0] + 0.05, 0.74, 0.262, 0.64, RED)                    # analyst posts the wrong diagnosis
arrow(ax, 0.268, 0.64, xs[2] + 0.04, 0.74, RED, ls="--", rad=-0.25)  # planner's search returns it
ax.text(0.335, 0.695, "search returns it", fontsize=6, color=RED, style="italic")
box(ax, 0.73, 0.54, 0.26, 0.12, "Every action is logged by the harness:\nsearches with the posts returned, file reads\nwith content hashes, posts, file writes with\nthe old copy, and outside sends", GREY, "#f8f9f9", fs=5.9, ls="--")
ax.text(0.99, 0.955, "red: built on the faulty post     green: never saw it", fontsize=6.4, color=GREY, va="top", ha="right")

ax.text(0.01, 0.47, "2  Selective recovery, given the log and the faulty post", fontsize=8.5, weight="bold", va="top")
steps = [("Trace", "Follow the log from the faulty\npost to every agent, post and\nfile that used it"),
         ("Repair the board", "Hide the affected posts\n(they stay in the log)"),
         ("Repair the files", "Undo affected writes;\nput back clean inputs"),
         ("Replay check", "Re-run the kept agents' searches\non the repaired board; if the\nresults change, rerun them too"),
         ("Rerun", "Rerun only the affected agents;\nkeep the others' work")]
w, gap = 0.183, 0.0145
for i, (head, body) in enumerate(steps):
    x = 0.01 + i * (w + gap)
    c = RED if head == "Replay check" else GOLD
    box(ax, x, 0.17, w, 0.24, "", c, "#fef9e7" if c == GOLD else "#fdedec")
    ax.text(x + w / 2, 0.37, head, ha="center", fontsize=7.4, weight="bold", color=c)
    ax.text(x + w / 2, 0.265, body, ha="center", va="center", fontsize=5.8)
    if i < 4:
        arrow(ax, x + w, 0.29, x + w + gap, 0.29, GOLD)
ax.text(0.01, 0.1, "Sends that cannot be undone (an order already placed, a drug already dispensed, a package already published) are reported, never counted as\nrecovered. "
        "The same machinery runs unchanged on two seven-agent crews: hospital medication ordering and software release triage.",
        fontsize=6.3, color=PURPLE, va="center")
out = Path(sys.argv[1] if len(sys.argv) > 1 else "report/figures")
fig.savefig(out / "fig_arch.pdf")
fig.savefig(out / "fig_arch.png", dpi=200)

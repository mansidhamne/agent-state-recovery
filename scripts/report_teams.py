"""The three agent teams (Figure in Sec. 2), drawn at print size (7 in wide). python scripts/report_teams.py report/phase2/figures

Each row is one team: the agents that gather information feed the planner, then the writer, then the agent that
takes the action that cannot be recalled. A dashed arrow marks a direct re-check of an earlier note (prompts H7, C7).
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch  # noqa: E402

plt.rcParams.update({"font.family": "serif",
                     "font.serif": ["Times New Roman", "Times", "Liberation Serif", "DejaVu Serif"], "pdf.fonttype": 42})
GREY, BLUE, PURPLE, INK = "#5d6d7e", "#2e86c1", "#7d3c98", "#1b2631"
FS, HEAD = 7.5, 8.5
W_IN = 7.0


def box(ax, x, y, w, h, text, ec, fc, fs=FS):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.008", ec=ec, fc=fc, lw=1.0))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, linespacing=1.05, color=INK)


def arrow(ax, p, q, ls="-", rad=0.0, c=GREY):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=7, color=c, lw=0.9, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=1, shrinkB=1))


TEAMS = [
    ("Aircraft maintenance", "5 agents", [["Fault analyst"], ["Records clerk"]], None,
     "Planner\n(repair, defer or hold)", "Work-order\nwriter", "Dispatcher", "Vendor\nparts order", None),
    ("Hospital medication", "7 agents", [["Clinical assessor", "Medication-history\nclerk"],
                                         ["Labs reviewer", "Pharmacy-stock\nclerk"]], None,
     "Planner\n(drug and dose)", "Order writer", "Pharmacist", "Dispense\nto ward", ((0, 1), "top")),
    ("Software release", "7 agents", [["CI analyst", "Change historian"],
                                      ["Dependency auditor", "Security scanner"]], ((0, 0), (0, 1)),
     "Release planner\n(ship, hotfix or block)", "Patch writer", "Release\nmanager", "Publish\npackage",
     ((1, 0), "bottom")),
]


def poly_arrow(ax, pts, c):
    xs, ys = zip(*pts)
    ax.plot(xs[:-1] + (xs[-1],), ys[:-1] + (ys[-1],), color=c, lw=0.9, ls=(0, (3, 2)), solid_capstyle="butt")
    arrow(ax, pts[-2], pts[-1], c=c)


def main(out: Path) -> None:
    H = 1.98
    fig = plt.figure(figsize=(W_IN, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W_IN)
    ax.set_ylim(0, H)
    ax.axis("off")
    gx, gw, gh, gg, gc = 1.27, 0.92, 0.25, 0.035, 0.1   # gatherer grid: x, box w, box h, row gap, column gap
    px, pw = 3.43, 1.05
    wx, ww = 4.66, 0.72
    ax_, aw = 5.56, 0.66
    ox, ow = 6.4, 0.58
    row_h, ph = 0.66, 0.32
    for i, (name, n, grid, chain, planner, writer, actor, action, recheck) in enumerate(TEAMS):
        yc = H - (i + 0.5) * row_h
        ax.text(0.02, yc + 0.07, name, fontsize=HEAD, weight="bold", va="center", color=INK)
        ax.text(0.02, yc - 0.1, n, fontsize=FS, va="center", color=GREY)
        ncols = max(len(r) for r in grid)
        gwid = ncols * gw + (ncols - 1) * gc
        x0 = gx + (2 * gw + gc - gwid) / 2
        gtop = yc + (len(grid) * gh + (len(grid) - 1) * gg) / 2
        cells = {}
        for r, row in enumerate(grid):
            for c, label in enumerate(row):
                x, y = x0 + c * (gw + gc), gtop - (r + 1) * gh - r * gg
                box(ax, x, y, gw, gh, label, BLUE, "#eaf2f8", fs=7)
                cells[(r, c)] = (x, y)
        # the gathering group, then one arrow to the planner
        ax.add_patch(FancyBboxPatch((gx - 0.05, gtop - len(grid) * gh - (len(grid) - 1) * gg - 0.035),
                                    2 * gw + gc + 0.1, len(grid) * gh + (len(grid) - 1) * gg + 0.07,
                                    boxstyle="round,pad=0,rounding_size=0.03", ec="#aab7c4", fc="none", lw=0.8))
        arrow(ax, (gx + 2 * gw + gc + 0.05, yc), (px, yc))
        if chain:
            (x1, y1), (x2, y2) = cells[chain[0]], cells[chain[1]]
            arrow(ax, (x1 + gw, y1 + gh / 2), (x2, y2 + gh / 2))
        box(ax, px, yc - ph / 2, pw, ph, planner, GREY, "#f4f6f7")
        box(ax, wx, yc - ph / 2, ww, ph, writer, GREY, "#f4f6f7")
        box(ax, ax_, yc - ph / 2, aw, ph, actor, GREY, "#f4f6f7")
        box(ax, ox, yc - ph / 2, ow, ph, action, PURPLE, "#f4ecf7")
        arrow(ax, (px + pw, yc), (wx, yc))
        arrow(ax, (wx + ww, yc), (ax_, yc))
        arrow(ax, (ax_ + aw, yc), (ox, yc), c=PURPLE)
        if recheck:
            (x, y), side = cells[recheck[0]], recheck[1]
            xa, xt = x + gw * 0.8, ax_ + aw / 2
            if side == "top":
                ya, yl, yt = y + gh, yc + row_h / 2 - 0.015, yc + ph / 2
            else:
                ya, yl, yt = y, yc - row_h / 2 + 0.015, yc - ph / 2
            poly_arrow(ax, [(xa, ya), (xa, yl), (xt, yl), (xt, yt)], BLUE)
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out / f"fig_teams.{ext}", dpi=300)


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "report/phase2/figures"))

"""CONSORT-style cohort flow for the report (numbers from reports/DATA_CARD.md, tier4_preregistration.md and the
four-visit inventory of 16 Oct 2026). Output: reports/fig_consort.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def box(ax, x, y, text, w=3.0, h=0.62, fc="#f4f6f8", ec="#33415c"):
    ax.add_patch(plt.Rectangle((x - w / 2, y - h / 2), w, h, fc=fc, ec=ec, lw=1))
    ax.text(x, y, text, ha="center", va="center", fontsize=7.5)


def arrow(ax, x0, y0, x1, y1):
    ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="->", lw=0.9, color="#33415c"))


def side(ax, x, y, text):
    ax.text(x, y, text, ha="left", va="center", fontsize=6.8, color="#6b7280")


def main():
    fig, ax = plt.subplots(figsize=(13, 6.2))
    ax.set_xlim(0, 14.6); ax.set_ylim(0.8, 7.4); ax.axis("off")
    # I-SPY 2 development column
    X = 1.8
    ax.text(X, 7.15, "I-SPY 2 + ACRIN-6698 (development)", ha="center", fontsize=9, weight="bold")
    steps = [(6.5, "Imaging Cohort 1 clinical sheet\nn = 985"),
             (5.6, "Found in IDC (ispy2 719 + acrin_6698 266)\nn = 985"),
             (4.7, "With a T3 (pre-surgery) MRI\nn = 870"),
             (3.8, "VOLSER masks at T0 and T3, pCR known\nn = 865 (pCR 34%)"),
             (2.9, "Processed by the frozen pipeline\nn = 865 (expert T0 mask 864)")]
    for (y, t) in steps:
        box(ax, X, y, t)
    for (y0, _), (y1, _) in zip(steps[:-1], steps[1:]):
        arrow(ax, X, y0 - 0.31, X, y1 + 0.31)
    side(ax, X + 0.1, 5.15, "115 without a T3 study")
    side(ax, X + 0.1, 4.25, "5 without T0/T3 analysis masks")
    for i, (t, n) in enumerate((("train", "517\n(5 CV folds)"), ("cal", "173"), ("test", "175"))):
        xx = X - 1.15 + i * 1.15
        box(ax, xx, 1.75, f"{t}\n{n}", w=1.0, h=0.62, fc="#e6f2ef")
        arrow(ax, X, 2.59, xx, 2.06)
    ax.text(X, 1.1, "frozen split v1, seed 2026, stratified by subtype × pCR", ha="center", fontsize=6.8, color="#6b7280")
    # four-visit extension
    X2 = 6.6
    ax.text(X2, 7.15, "Four-visit extension (this work)", ha="center", fontsize=9, weight="bold")
    box(ax, X2, 5.6, "The 865 development patients\nVOLSER DCE + mask at each visit", fc="#fdf3e7")
    box(ax, X2, 4.5, "T1 (≈ 3 weeks): 850\nT2 (≈ 12 weeks): 826", fc="#fdf3e7")
    box(ax, X2, 3.4, "All four visits T0–T3\nn = 815", fc="#fdf3e7")
    arrow(ax, X2, 5.29, X2, 4.81); arrow(ax, X2, 4.19, X2, 3.71)
    # I-SPY 1 external column
    X3 = 11.2
    ax.text(X3, 7.15, "I-SPY 1 (external test)", ha="center", fontsize=9, weight="bold")
    ext = [(6.5, "IDC ispy1 collection\nn = 222"),
           (5.6, "MRI1 (T0) and MRI4 (T3) with DCE\n+ VOI FTV segmentation: n = 121"),
           (4.7, "≥ 3 DCE phases at both visits\n(pre-registered): n = 117"),
           (3.8, "pCR and HR / HER2 recorded\nn = 112 (82 residual, 30 pCR)")]
    for (y, t) in ext:
        box(ax, X3, y, t)
    for (y0, _), (y1, _) in zip(ext[:-1], ext[1:]):
        arrow(ax, X3, y0 - 0.31, X3, y1 + 0.31)
    side(ax, X3 + 0.1, 6.05, "101 missing a visit or series")
    side(ax, X3 + 0.1, 5.15, "4 with 1–2 phases")
    side(ax, X3 + 0.1, 4.25, "5 without labels")
    fig.tight_layout()
    fig.savefig(ROOT / "reports/fig_consort.png", dpi=150)


if __name__ == "__main__":
    main()

"""Showcase-poster figures (Inter font, sized 1:1 for the A1 template): poster/fig/sol_flow.png (two real patients through ANCHOR)
and poster/fig/evidence.png (miss rate against the 10% target). Data: app/demo_cases/*.anchor.npz, reports/tier3_gate.md,
tier4_final.md, e2_summary.md."""
import json
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib import font_manager as fm
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from scipy.stats import beta

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

for w in ("Regular", "Medium", "SemiBold", "Bold"):
    fm.fontManager.addfont(f"/usr/share/fonts/opentype/inter/Inter-{w}.otf")
plt.rcParams["font.family"] = "Inter"

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "poster" / "fig"
INK, MUTED, TEAL, RED, GOLD, GREEN, CYAN, MAROON = "#1f2a37", "#5b6673", "#157a6e", "#b03a2e", "#ffd400", "#39d353", "#00e5ff", "#510604"
LAM = 0.4764258751172245


def norm(a):
    a = np.asarray(a, float); lo, hi = np.percentile(a, 1), np.percentile(a, 99.5)
    return np.clip((a - lo) / (hi - lo + 1e-9), 0, 1)


def box(m, sp, half=55):
    m = np.asarray(m, bool)
    (y0, x0), (y1, x1) = np.argwhere(m).min(0), np.argwhere(m).max(0)
    cy, cx = (y0 + y1) // 2, (x0 + x1) // 2
    h = int(max(half / sp[0], (max(y1 - y0, x1 - x0) // 2) + 10))
    return slice(max(cy - h, 0), cy + h), slice(max(cx - h, 0), cx + h)


def flow():
    """Two real patients through ANCHOR: cancer left (surgery) and no cancer left (clear for biopsy work-up)."""
    W, H = 14.3, 6.1
    fig = plt.figure(figsize=(W, H), facecolor="none")
    S, rows_y = 2.5, [2.85, 0.1]                         # image side (in) and bottom edge of each row
    xs = [0.1, 3.05, 6.0]
    heads = ["Before chemo,\ntumour outlined", "Before surgery", "Tumour bed,\nwhat is left?"]
    cases = (("ISPY2-157270", "surgery"), ("ISPY2-755914", "clear"))
    for r, (cid, kind) in enumerate(cases):
        z = np.load(ROOT / f"app/demo_cases/{cid}.anchor.npz"); m = json.loads(str(z["meta"]))
        b0, b3 = box(z["t0_prior"], z["spacing_t0"]), box(z["bed"], z["spacing_t3"])
        for i, x in enumerate(xs):
            ax = fig.add_axes([x / W, rows_y[r] / H, S / W, S / H]); ax.axis("off")
            if i == 0:
                ax.imshow(norm(z["t0_early"][b0]), cmap="gray"); ax.contour(z["t0_prior"][b0], [0.5], colors=GREEN, linewidths=3)
            elif i == 1:
                ax.imshow(norm(z["t3_early"][b3]), cmap="gray")
            else:
                ax.imshow(norm(z["t3_early"][b3]), cmap="gray"); ax.contour(z["bed"][b3], [0.5], colors=GOLD, linewidths=2.6)
                ax.contour(z["t3_ftv"][b3], [0.5], colors=CYAN, linewidths=1.8)
            if r == 0:
                fig.text(x / W, (rows_y[0] + S + 0.08) / H, heads[i], ha="left", va="bottom", fontsize=19, color=INK, linespacing=1.1)
        for x in (xs[0] + S + 0.07, xs[1] + S + 0.07):
            fig.patches.append(FancyArrowPatch((x / W, (rows_y[r] + S / 2) / H), ((x + 0.3) / W, (rows_y[r] + S / 2) / H), transform=fig.transFigure,
                                               arrowstyle="-|>", mutation_scale=22, color=MUTED, lw=3))
        s = m["scores"]["fused"]
        truth = "At surgery: no cancer left" if m.get("y") == 0 else "At surgery: cancer was still there"
        col = TEAL if kind == "clear" else RED
        cx, cw, ch, cy = 9.0, 5.25, S, rows_y[r]
        card = fig.add_axes([cx / W, cy / H, cw / W, ch / H]); card.set_xlim(0, 1); card.set_ylim(0, 1); card.axis("off")
        card.add_patch(FancyBboxPatch((0.01, 0.01), 0.98, 0.98, boxstyle="round,pad=0,rounding_size=0.05", fc="#eef6f5" if kind == "clear" else "#fdecea", ec=col, lw=2.5))
        card.text(0.06, 0.93, "CLEAR for biopsy\nwork-up" if kind == "clear" else "SURGERY\nas planned", fontsize=25, fontweight="bold", color=col, va="top", linespacing=1.05)
        bx0, bx1, by = 0.06, 0.94, 0.40
        card.add_patch(plt.Rectangle((bx0, by), (bx1 - bx0) * LAM, 0.085, fc=TEAL, ec="none"))
        card.add_patch(plt.Rectangle((bx0 + (bx1 - bx0) * LAM, by), (bx1 - bx0) * (1 - LAM), 0.085, fc=RED, ec="none", alpha=0.85))
        card.plot([bx0 + (bx1 - bx0) * LAM] * 2, [by - 0.035, by + 0.12], color=INK, lw=3)
        card.plot([bx0 + (bx1 - bx0) * s], [by + 0.16], marker="v", ms=14, color=INK)
        card.text(0.06, 0.30, f"score {s:.2f}, cut-off {LAM:.2f}", fontsize=19, color=INK, va="top")
        card.text(0.06, 0.06, truth, fontsize=18, color=MUTED, va="bottom")
    fig.savefig(OUT / "sol_flow.png", dpi=200, transparent=True, bbox_inches="tight", pad_inches=0.05); plt.close(fig)


def cp(k, n, a=0.05):
    return (beta.ppf(a / 2, k, n - k + 1) if k else 0.0, beta.ppf(1 - a / 2, k + 1, n - k) if k < n else 1.0)


def dots(name, k, color, k2=0, color2=None, base="#c9ced4", n=100):
    """Patient dots, 10 per row: first k coloured (then k2 in a second colour), the rest grey. 1.3 in wide."""
    rows = -(-n // 10)
    fig = plt.figure(figsize=(1.3, 1.3 * rows / 10), facecolor="none"); ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    ax.set_xlim(-0.6, 9.6); ax.set_ylim(-0.6, rows - 0.4)
    for i in range(n):
        r, c = divmod(i, 10)
        col = color if i < k else (color2 if (color2 and i < k + k2) else base)
        ax.add_patch(plt.Circle((c, rows - 1 - r), 0.40, color=col, lw=0))
    fig.savefig(OUT / f"dots_{name}.png", dpi=300, transparent=True); plt.close(fig)


def results():
    """What We Learned chart: cancers missed (lower is better, 10% target line) and cancer-free patients cleared (higher is better)."""
    titles = []
    fig, (a, b) = plt.subplots(2, 1, figsize=(6.9, 3.4), facecolor="none", gridspec_kw={"height_ratios": [3, 2], "hspace": 0.55})
    A = [("Usual cut-off", 30.7, RED), ("ANCHOR, held-out", 5.2, TEAL), ("ANCHOR, new trial", 9.8, TEAL)]
    B = [("Retrained finder", 12, "#9aa3ad"), ("ANCHOR", 33, TEAL)]
    for ax, data, title, arrow in ((a, A, "Cancers missed, %", "\u2193"), (b, B, "Cancer-free patients cleared, %", "\u2191")):
        n = len(data)
        for i, (lab, v, col) in enumerate(data):
            y = n - 1 - i
            ax.barh(y, v, color=col, height=0.62, zorder=3)
            ax.text(44.5, y, f"{v:g}%", ha="right", va="center", fontsize=19, fontweight="bold", color=col if col != "#9aa3ad" else INK)
        ax.set_yticks(range(n)); ax.set_yticklabels([d[0] for d in data][::-1], fontsize=16.5, color=INK)
        ax.set_xlim(0, 45); ax.set_ylim(-0.55, n - 0.45); ax.set_xticks([]); ax.tick_params(axis="y", length=0)
        for sp in ("top", "right", "bottom"):
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_color("#8a94a3")
        t = ax.set_title(title, fontsize=17, fontweight="bold", color=MAROON, loc="left", pad=5, x=-0.52)
        titles.append((ax, t, arrow))
    a.axvline(10, ymin=0, ymax=1.0, color=INK, ls="--", lw=2.2, zorder=4)
    a.text(10.6, 2.55, "10% target", ha="left", va="center", fontsize=15, color=INK, fontweight="bold")
    a.set_ylim(-0.55, 2.95)
    fig.subplots_adjust(left=0.34, right=0.995, top=0.92, bottom=0.02)
    fig.canvas.draw()
    for ax, t, arrow in titles:  # arrow right after its title
        bb = t.get_window_extent(fig.canvas.get_renderer())
        x1 = ax.transAxes.inverted().transform((bb.x1 + 12, bb.y0))[0]
        ax.text(x1, 1.0, arrow, transform=ax.transAxes, ha="left", va="bottom", fontsize=24, fontweight="bold", color=TEAL)
    fig.savefig(OUT / "results.png", dpi=200, transparent=True); plt.close(fig)


def mini():
    """Two small bar pairs for the secondary findings (BPE feature, Siamese network). Numbers: paper Tables ext / cal."""
    titles = []
    fig, (a, b) = plt.subplots(2, 1, figsize=(6.9, 2.45), facecolor="none", gridspec_kw={"hspace": 0.75})
    A = [("With BPE", 22.0, RED), ("Without BPE", 12.2, TEAL)]
    B = [("Measurements only", 34, TEAL), ("With Siamese", 33, TEAL)]
    for ax, data, title, arrow in ((a, A, "Tissue enhancement (BPE): cancers missed, %", "\u2193"), (b, B, "Siamese network: cancer-free cleared, %", "\u2191")):
        n = len(data)
        for i, (lab, v, col) in enumerate(data):
            y = n - 1 - i
            ax.barh(y, v, color=col, height=0.62, zorder=3)
            ax.text(44.5, y, f"{v:g}%", ha="right", va="center", fontsize=19, fontweight="bold", color=col)
        ax.set_yticks(range(n)); ax.set_yticklabels([d[0] for d in data][::-1], fontsize=16.5, color=INK)
        ax.set_xlim(0, 45); ax.set_ylim(-0.55, n - 0.45); ax.set_xticks([]); ax.tick_params(axis="y", length=0)
        for sp in ("top", "right", "bottom"):
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_color("#8a94a3")
        t = ax.set_title(title, fontsize=17, fontweight="bold", color=MAROON, loc="left", pad=5, x=-0.52)
        titles.append((ax, t, arrow))
    fig.subplots_adjust(left=0.34, right=0.995, top=0.9, bottom=0.02)
    fig.canvas.draw()
    for ax, t, arrow in titles:
        bb = t.get_window_extent(fig.canvas.get_renderer())
        x1 = ax.transAxes.inverted().transform((bb.x1 + 12, bb.y0))[0]
        ax.text(x1, 1.0, arrow, transform=ax.transAxes, ha="left", va="bottom", fontsize=24, fontweight="bold", color=TEAL)
    fig.savefig(OUT / "mini.png", dpi=200, transparent=True); plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    flow()
    results()
    mini()
    dots("third", 32, TEAL); dots("all", 100, MAROON); dots("tenth3", 31, RED); dots("cleared60", 19, TEAL, n=60)

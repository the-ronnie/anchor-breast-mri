"""Report figure: what the demo app shows for one case, rendered with the app's own functions (app/anchor_demo.py).
Case: I-SPY 2 299840 (registration failure -> DEFER). Output: report/figures/fig_demo.png (panels rendered at 300 dpi)."""
import importlib.util
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
os.environ.setdefault("ANCHOR_DEMO_DPI", "300")  # print-resolution panels for the report
spec = importlib.util.spec_from_file_location("demo", ROOT / "app/anchor_demo.py")
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)


def main():
    c = D.load_case(D.CASES / "ISPY2-299840.anchor.npz"); m = c["meta"]
    imgs = D.render(c)
    g, _ = D.decision(m, 0.10, True)
    fig = plt.figure(figsize=(14, 8.2), facecolor="#0f1419")
    for i, (k, t) in enumerate((("Registration", "4 · Registration: the two scans do not align (QC Dice 0.00)"),
                                ("Tumour bed", "5 · Tumour bed placed from the failed registration"),
                                ("Models", "8 · Siamese CNN: what the score depends on (occlusion)"))):
        ax = fig.add_axes([0.01 + (i % 2) * 0.5, 0.52 - (i // 2) * 0.46, 0.48, 0.42]); ax.imshow(imgs[k]); ax.axis("off")
        ax.set_title(t, color="#e6e6e6", fontsize=11, loc="left")
    ax = fig.add_axes([0.51, 0.24, 0.48, 0.16]); ax.imshow(g); ax.axis("off")
    ax.set_title("9 · Certified decision", color="#e6e6e6", fontsize=11, loc="left")
    fig.text(0.51, 0.15, "DEFER: registration failed, so the tumour bed may be misplaced;\nstandard work-up.", color="#f2e6c0", fontsize=13, fontweight="bold")
    fig.text(0.51, 0.07, f"The score alone ({m['scores']['fused']:.2f} < 0.476) would have cleared this patient, who had residual cancer\n"
             "at surgery (pathology revealed). The registration-QC rule (C1) defers instead.", color="#8a94a3", fontsize=10.5)
    fig.savefig(ROOT / "report/figures/fig_demo.png", dpi=220, facecolor="#0f1419"); plt.close(fig)


if __name__ == "__main__":
    main()

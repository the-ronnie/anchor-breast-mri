"""ANCHOR demo: replay the pipeline on a case file, step by step, ending in the certified rule-out decision.

Load a case file (app/demo_cases/*.anchor.npz, built by scripts/demo_build.py from the real pipeline run with
--demo-stages) by upload or from the list, press Run. Each step's panel is filled in turn: input scans, contrast
kinetics, baseline tumour, registration, tumour bed, segmenter check, features, models, certified decision.
The stage images are the saved outputs of the ANCHOR pipeline for that patient; the decision, the threshold and the
alpha slider are computed live from the I-SPY 2 calibration scores (conformal risk control).
Run:  python app/anchor_demo.py   (then open the printed local URL)
"""
import io
import json
import os
import sys
import time
from pathlib import Path

import gradio as gr
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402

CASES = Path(os.environ.get("ANCHOR_DEMO_CASES", ROOT / "app/demo_cases"))
REF = json.loads((CASES / "reference.json").read_text()) if (CASES / "reference.json").exists() else {}
CAL_POS = np.array(REF.get("cal_pos_fused", []))
QC_MIN = 0.1  # registration-QC deferral (C1)
STEPS = ["Input scans", "Contrast kinetics", "Baseline tumour", "Registration", "Tumour bed", "Segmenter check",
         "Features", "Models", "Certified decision"]
BG, FG, MUTED = "#0f1419", "#e6e6e6", "#8a94a3"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "text.color": FG, "axes.labelcolor": FG,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#2a3340", "font.size": 9})


# ----------------------------------------------------------------------------------------------- rendering helpers
def norm(img, lo=1, hi=99.5):
    img = np.asarray(img, float)
    a, b = np.percentile(img, lo), np.percentile(img, hi)
    return np.clip((img - a) / (b - a + 1e-9), 0, 1)


def to_array(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=int(os.environ.get("ANCHOR_DEMO_DPI", 110)), facecolor=BG, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    buf.seek(0)
    return plt.imread(buf)


def panel(n, w=7.2, h=3.0):
    fig, ax = plt.subplots(1, n, figsize=(w, h))
    for a in np.atleast_1d(ax):
        a.axis("off")
    return fig, np.atleast_1d(ax)


def show(a, img, title, cmap="gray", **kw):
    a.imshow(img, cmap=cmap, **kw)
    a.set_title(title, fontsize=9, color=FG)


def outline(a, mask, color, lw=1.2):
    if np.asarray(mask).any():
        a.contour(np.asarray(mask, float), [0.5], colors=color, linewidths=lw)


def zoom_box(mask, spacing, half_mm=65):
    """Slices for a window of about 2 x half_mm around a mask (whole image if the mask is empty)."""
    m = np.asarray(mask, bool)
    if not m.any():
        return slice(None), slice(None)
    (y0, x0), (y1, x1) = np.argwhere(m).min(0), np.argwhere(m).max(0)
    cy, cx = (y0 + y1) // 2, (x0 + x1) // 2
    h = int(max(half_mm / float(spacing[0]), (max(y1 - y0, x1 - x0) // 2) + 10))
    return slice(max(cy - h, 0), cy + h), slice(max(cx - h, 0), cx + h)


def render(c):
    """All step images for one case (rendered once, then revealed step by step)."""
    m = c["meta"]
    out = {}
    fig, ax = plt.subplots(2, 3, figsize=(7.2, 4.9))
    for i, (tp, lab) in enumerate((("t0", "Before chemotherapy (T0)"), ("t3", "Before surgery (T3)"))):
        for j, ph in enumerate(("pre", "early", "late")):
            a = ax[i, j]; a.axis("off")
            show(a, norm(c[f"{tp}_{ph}"]), f"{lab}\n{ph}-contrast" if j == 0 else f"\n{ph}-contrast")
    out["Input scans"] = to_array(fig)

    fig, ax = panel(4, 7.4, 2.4)
    show(ax[0], np.clip(c["t0_pe"], 0, 250), "T0 enhancement (PE)", cmap="inferno")
    show(ax[1], c["t0_ser"], "T0 washout (SER)", cmap="magma", vmin=0, vmax=1.6)
    show(ax[2], np.clip(c["t3_pe"], 0, 250), "T3 enhancement (PE)", cmap="inferno")
    show(ax[3], c["t3_ser"], "T3 washout (SER)", cmap="magma", vmin=0, vmax=1.6)
    out["Contrast kinetics"] = to_array(fig)

    z0 = zoom_box(c["t0_prior"], c["spacing_t0"])
    z3 = zoom_box(c["bed"], c["spacing_t3"])
    Z0 = lambda k: np.asarray(c[k])[z0]  # noqa: E731
    Z3 = lambda k: np.asarray(c[k])[z3]  # noqa: E731
    fig, ax = panel(2)
    show(ax[0], norm(Z0("t0_early")), "T0 early phase"); show(ax[1], norm(Z0("t0_early")), "Tumour outline + enhancing part")
    outline(ax[1], Z0("t0_prior"), "#39ff88", 1.6); outline(ax[1], Z0("t0_ftv"), "#ffcc00", 0.9)
    out["Baseline tumour"] = to_array(fig)

    fig, ax = panel(2)
    t3 = norm(Z3("t3_early"))
    for a, key, msk, title in ((ax[0], "t0_on_t3_unregistered", "prior_unregistered", "Before registration"),
                               (ax[1], "t0_on_t3_registered", "bed0", "After registration (ANTs SyN)")):
        fused = np.dstack([norm(Z3(key)), t3, norm(Z3(key))])  # magenta = T0, green = T3; grey where they agree
        a.imshow(fused); a.set_title(title, fontsize=9, color=FG); outline(a, Z3(msk), "#ffffff", 1.2)
    out["Registration"] = to_array(fig)

    fig, ax = panel(2)
    show(ax[0], t3, "T3 early phase"); show(ax[1], t3, "Tumour bed + residual enhancement")
    outline(ax[1], Z3("bed"), "#ffd400", 1.5); outline(ax[1], Z3("t3_ftv"), "#00e5ff", 1.0)
    resid = np.asarray(Z3("t3_ftv"), bool) & np.asarray(Z3("bed"), bool)
    if resid.any():
        ax[1].imshow(np.ma.masked_where(~resid, resid), cmap="cool", alpha=0.6)
    out["Tumour bed"] = to_array(fig)

    fig, ax = panel(2)
    show(ax[0], t3, "Segmenter's 'tumour' (nnU-Net)"); outline(ax[0], Z3("t3_nn"), "#ff4d4d", 1.4)
    show(ax[1], t3, "Actual enhancing tissue"); outline(ax[1], Z3("t3_ftv"), "#00e5ff", 1.2)
    out["Segmenter check"] = to_array(fig)

    fig, ax = panel(2)
    show(ax[0], norm(c["crop_t3"].astype(float)), "CNN input (T3 crop)")
    outline(ax[0], c["crop_bed"], "#ffd400", 1.0)
    if "occl" in c:  # occlusion: drop in P(residual) when each region is blanked (X5b); Grad-CAM proved unfaithful
        v = np.clip(c["occl"].astype(float), 0, None)
        show(ax[1], norm(c["crop_t3"].astype(float)), "What the score depends on")
        ax[1].imshow(np.ma.masked_less(v / (v.max() + 1e-9), 0.2), cmap="jet", alpha=0.45, vmin=0, vmax=1)
    else:
        cam = c["cam"].astype(float)
        show(ax[1], norm(c["crop_t3"].astype(float)), "Grad-CAM (approximate)")
        ax[1].imshow(np.ma.masked_less(cam / (cam.max() + 1e-9), 0.25), cmap="jet", alpha=0.45, vmin=0, vmax=1)
    outline(ax[1], c["crop_bed"], "#ffffff", 0.8)
    out["Models"] = to_array(fig)
    return out


def gauge(score, lam, alpha):
    fig, a = plt.subplots(figsize=(9, 1.5))
    a.axvspan(0, lam, color="#1f6f4a", alpha=0.85); a.axvspan(lam, 1, color="#6b2430", alpha=0.85)
    a.axvline(lam, color=FG, lw=1.2); a.text(lam, 1.12, f"certified threshold λ = {lam:.3f}  (α = {alpha:.0%})", ha="center", fontsize=8.5,
                                                 color=FG, transform=a.get_xaxis_transform())
    a.plot([score], [0.5], marker="v", ms=15, color="#ffffff", transform=a.get_xaxis_transform())
    a.text(score, -0.35, f"ANCHOR score {score:.3f}", ha="center", fontsize=9, color=FG, transform=a.get_xaxis_transform())
    a.text(lam / 2, 0.5, "clear", ha="center", va="center", color="#cfe9dc", fontsize=9, transform=a.get_xaxis_transform())
    a.text((1 + lam) / 2, 0.5, "surgery", ha="center", va="center", color="#f2d0d5", fontsize=9, transform=a.get_xaxis_transform())
    a.set_xlim(0, 1); a.set_yticks([]); a.set_xticks([0, 0.25, 0.5, 0.75, 1]); a.spines[:].set_visible(False)
    return to_array(fig)


# ----------------------------------------------------------------------------------------------- HTML pieces
def chips(done, active=None):
    s = []
    for i, name in enumerate(STEPS):
        cls = "done" if i < done else ("active" if i == active else "todo")
        s.append(f'<div class="chip {cls}"><span>{i + 1}</span>{name}</div>')
    pct = int(100 * done / len(STEPS))
    return f'<div class="chips">{"".join(s)}</div><div class="bar"><div style="width:{pct}%"></div></div>'


def features_html(m):
    names = {"T0_ftv_ml": "Tumour volume before (mL)", "T3_ftv_ml": "Tumour volume after (mL)", "pch_ftv_ml": "Volume change (%)",
             "bed_resid_ftv_ml": "Residual enhancement in bed (mL)", "bed_resid_frac_of_T0_ftv": "Residue / original volume",
             "bed_T3_pe_mean": "Bed enhancement (PE, %)", "bed_T3_ser_mean": "Bed washout (SER)",
             "T3_ftv_frac_inside_bed": "Share of T3 tumour inside bed", "reg_qc_voi_dice": "Registration QC (Dice)"}
    ref = REF.get("feature_medians_train", {})
    rows = []
    for k, lab in names.items():
        v = m["features"].get(k)
        r = ref.get(k, {})
        f = lambda x: "–" if x is None or not np.isfinite(x) else (f"{x:.0f}" if abs(x) >= 100 else f"{x:.2f}")  # noqa: E731
        rows.append(f"<tr><td>{lab}</td><td class='v'>{f(v)}</td><td>{f(r.get('pCR'))}</td><td>{f(r.get('residual'))}</td></tr>")
    return ("<table class='feat'><tr><th>Feature (15 in the model)</th><th>This patient</th><th>Typical pCR</th><th>Typical residual</th></tr>"
            + "".join(rows) + "</table>")


def decision(m, alpha, reveal):
    s = m["scores"]
    lam = crc_threshold(CAL_POS, alpha)
    qc = m["features"].get("reg_qc_voi_dice")
    if s["fused"] < lam and qc is not None and qc < QC_MIN:
        dec, cls, why = "DEFER", "defer", "Registration failed, so the tumour bed may be misplaced: standard work-up."
    elif s["fused"] < lam:
        dec, cls, why = "CLEAR for biopsy work-up", "clear", "Residual cancer excluded at the certified miss rate; confirm with image-guided biopsy."
    else:
        dec, cls, why = "SURGERY", "surgery", "Residual cancer cannot be excluded at this miss rate."
    html = (f"<div class='decision {cls}'><div class='d1'>{dec}</div><div class='d2'>{why}</div>"
            f"<div class='d3'>Guarantee: among patients who still have cancer, at most {alpha:.0%} are cleared on average "
            f"(conformal risk control, calibrated on I-SPY 2; held on I-SPY 2 test, I-SPY 1 and NACT-Pilot at α = 10%).</div></div>")
    if reveal and m.get("y") is not None:
        truth = "residual cancer at surgery" if m["y"] == 1 else "pathologic complete response (no cancer left)"
        rcb = f" (RCB class {int(m['rcb'])})" if m.get("rcb") is not None else ""
        html += f"<div class='truth'>Pathology: <b>{truth}</b>{rcb}</div>"
    return gauge(s["fused"], lam, alpha), html


def models_html(m):
    s = m["scores"]
    f = lambda x: "–" if x is None else f"{x:.3f}"  # noqa: E731
    v2 = f"<tr><td>ANCHOR v2 (adds T1 / T2 trajectory)</td><td class='v'>{f(s.get('v2'))}</td></tr>" if s.get("v2") is not None else ""
    return ("<table class='feat'><tr><th>Model</th><th>Risk of residual cancer</th></tr>"
            f"<tr><td>Tabular (volume, shape, tumour bed)</td><td class='v'>{f(s['tab'])}</td></tr>"
            f"<tr><td>Siamese CNN (T0 vs T3 images)</td><td class='v'>{f(s['deep'])}</td></tr>"
            f"<tr><td><b>ANCHOR (fused)</b></td><td class='v'><b>{f(s['fused'])}</b></td></tr>{v2}</table>")


# ----------------------------------------------------------------------------------------------- app logic
def load_case(path):
    z = np.load(path, allow_pickle=False)
    c = {k: z[k] for k in z.files if k != "meta"}
    c["meta"] = json.loads(str(z["meta"]))
    return c


def case_list():
    return sorted(p.name for p in CASES.glob("*.anchor.npz"))


def header_md(m):
    return (f"### Patient {m['pid']} · {m['cohort']} · {m['subtype']}\n"
            f"<span class='muted'>Stages: saved outputs of the ANCHOR pipeline for this patient "
            f"(full run ≈ {int(m['pipeline_sec'] or 200) // 60 + 1} min per patient on the cluster); decision computed live.</span>")


def run(upload, pick, speed, alpha, reveal):
    path = upload if upload else (CASES / pick if pick else None)
    blank = [None] * 7
    if path is None:
        yield [chips(0), "Upload a case file or pick one from the list.", *blank, "", "", None, ""]
        return
    c = load_case(path)
    m = c["meta"]
    yield [chips(0, 0), header_md(m), *blank, "", "", None, ""]
    imgs = render(c)
    dt = {"Presentation (fast)": 0.45, "Explain (slow)": 1.4}.get(speed, 0.45)
    order = ["Input scans", "Contrast kinetics", "Baseline tumour", "Registration", "Tumour bed", "Segmenter check", "Models"]
    shown = {}
    feat, mods, g, dec = "", "", None, ""
    for i, step in enumerate(STEPS):
        yield [chips(i, i), header_md(m), *[shown.get(k) for k in order], feat, mods, g, dec]
        time.sleep(dt)
        if step in imgs:
            shown[step] = imgs[step]
        if step == "Features":
            feat = features_html(m)
        if step == "Models":
            mods = models_html(m)
        if step == "Certified decision":
            g, dec = decision(m, alpha, reveal)
    yield [chips(len(STEPS)), header_md(m), *[shown.get(k) for k in order], feat, mods, g, dec]


def redecide(upload, pick, alpha, reveal):
    path = upload if upload else (CASES / pick if pick else None)
    if path is None:
        return None, ""
    return decision(load_case(path)["meta"], alpha, reveal)


CSS = """
.gradio-container {background:#0b0f14 !important; max-width: 1280px !important}
.chips {display:flex; gap:6px; flex-wrap:wrap; margin:4px 0 6px}
.chip {padding:6px 10px; border-radius:16px; font-size:13px; border:1px solid #2a3340; color:#8a94a3; transition: all .25s}
.chip span {display:inline-block; width:18px; height:18px; line-height:18px; text-align:center; border-radius:50%;
            background:#1c2430; margin-right:6px; font-size:11px}
.chip.done {color:#cfe9dc; border-color:#1f6f4a; background:#11241b}
.chip.done span {background:#1f6f4a}
.chip.active {color:#fff; border-color:#4aa3ff; background:#10233a; box-shadow:0 0 10px #4aa3ff66}
.chip.active span {background:#4aa3ff}
.bar {height:4px; background:#1c2430; border-radius:2px; overflow:hidden}
.bar div {height:100%; background:linear-gradient(90deg,#1f6f4a,#4aa3ff); transition: width .4s}
.feat {width:100%; border-collapse:collapse; font-size:13px}
.feat th {text-align:left; color:#8a94a3; font-weight:500; border-bottom:1px solid #2a3340; padding:4px 6px}
.feat td {padding:4px 6px; border-bottom:1px solid #161d26}
.feat td.v {color:#fff; font-weight:600}
.decision {border-radius:10px; padding:14px 16px; margin-top:6px}
.decision .d1 {font-size:24px; font-weight:700; letter-spacing:.5px}
.decision .d2 {font-size:14px; margin-top:4px}
.decision .d3 {font-size:12px; margin-top:8px; opacity:.75}
.decision.clear {background:#11241b; border:1px solid #1f6f4a; color:#cfe9dc}
.decision.surgery {background:#2a1216; border:1px solid #6b2430; color:#f2d0d5}
.decision.defer {background:#2a2410; border:1px solid #8a7420; color:#f2e6c0}
.truth {margin-top:8px; padding:10px 14px; border-radius:8px; background:#141b24; border:1px dashed #2a3340; font-size:14px}
.muted {color:#8a94a3; font-size:12px}
.ptitle p {margin:6px 0 2px !important; color:#cdd6e0; font-size:13.5px}
"""

with gr.Blocks(title="ANCHOR demo") as demo:
    gr.Markdown("# ANCHOR · certified MRI rule-out of residual breast cancer after chemotherapy")
    with gr.Row():
        upload = gr.File(label="Upload case file (.anchor.npz)", file_types=[".npz"], type="filepath", scale=2)
        with gr.Column(scale=2):
            pick = gr.Dropdown(case_list(), label="…or pick a case", value=(case_list() or [None])[0])
            speed = gr.Radio(["Presentation (fast)", "Explain (slow)"], value="Presentation (fast)", label="Playback")
        with gr.Column(scale=1):
            go = gr.Button("Run ANCHOR", variant="primary", size="lg")
            alpha = gr.Slider(0.02, 0.20, value=0.10, step=0.01, label="Allowed miss rate α")
            reveal = gr.Checkbox(False, label="Reveal pathology")
    prog = gr.HTML(chips(0))
    head = gr.Markdown()

    def box(title, **kw):
        gr.Markdown(f"**{title}**", elem_classes="ptitle")
        return gr.Image(show_label=False, interactive=False, buttons=[], **kw)
    with gr.Row():
        with gr.Column():
            i1 = box("1 · Input scans: dynamic contrast-enhanced MRI before and after chemotherapy", height=360)
        with gr.Column():
            i2 = box("2 · Contrast kinetics: how fast tissue takes up and washes out contrast", height=150)
            i3 = box("3 · Baseline tumour (expert outline, enhancing part)", height=170)
    with gr.Row():
        with gr.Column():
            i4 = box("4 · Registration: align T0 to T3 (magenta = T0, green = T3)", height=240)
        with gr.Column():
            i5 = box("5 · Tumour bed: where the tumour was (yellow) and what still enhances (cyan)", height=240)
    with gr.Row():
        with gr.Column():
            i6 = box("6 · Why not just segment? A pre-treatment segmenter still sees 'tumour' (red)", height=240)
        with gr.Column():
            gr.Markdown("**7 · Features (patient vs typical I-SPY 2 patients)**", elem_classes="ptitle")
            feat = gr.HTML()
    with gr.Row():
        with gr.Column():
            i8 = box("8 · Models: what the Siamese CNN score depends on (occlusion)", height=240)
        with gr.Column():
            gr.Markdown("**8 · Model scores**", elem_classes="ptitle")
            mods = gr.HTML()
    gr.Markdown("**9 · Certified decision**", elem_classes="ptitle")
    g = gr.Image(show_label=False, interactive=False, buttons=[], height=150)
    dec = gr.HTML()
    outs = [prog, head, i1, i2, i3, i4, i5, i6, i8, feat, mods, g, dec]
    go.click(run, [upload, pick, speed, alpha, reveal], outs)
    for comp in (alpha, reveal):
        comp.change(redecide, [upload, pick, alpha, reveal], [g, dec])

if __name__ == "__main__":
    print("cases:", case_list())
    demo.launch(server_name=os.environ.get("GRADIO_SERVER_NAME", "127.0.0.1"), css=CSS, theme=gr.themes.Base(primary_hue="blue", neutral_hue="slate"))

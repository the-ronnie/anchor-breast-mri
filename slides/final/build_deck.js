// Final presentation deck for ANCHOR (16:9, 19 slides, speaker notes on every slide).
//
// Build:
//   python3 scripts/fig_deck.py                      # slide figures -> slides/final/fig/
//   npm install pptxgenjs react-icons react react-dom sharp   (once, anywhere; point NODE_PATH at its node_modules)
//   node slides/final/build_deck.js                  # -> slides/final/ANCHOR_presentation.pptx
// Optional: APPLY_THEME=/path/to/apply_theme.js writes the palette into the deck's theme as well.
// All colours are written as hex, so the deck looks the same with or without that step.

const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");

const ROOT = path.resolve(__dirname, "..", "..");
const FIG = path.join(__dirname, "fig");
const OUT = path.join(__dirname, "ANCHOR_presentation.pptx");

// ---------- palette and type ----------
const INK = "1F2A37", DARK = "0E3B36", TINT = "EEF4F3", TEAL = "157A6E", RED = "B03A2E",
  MUTED = "6B7480", LIGHT = "B8C0C8", WHITE = "FFFFFF", AMBER = "C98B2B", PALE = "CFE3DF";
const HEAD = "Century Schoolbook", BODY = "Arial";
const THEME = {
  name: "ANCHOR", headFontFace: HEAD, bodyFontFace: BODY,
  colors: { dk1: INK, lt1: WHITE, dk2: DARK, lt2: TINT, accent1: TEAL, accent2: RED, accent3: MUTED,
    accent4: AMBER, accent5: "2A9D8F", accent6: LIGHT, hlink: TEAL, folHlink: DARK },
};

const W = 13.333, H = 7.5, MX = 0.6;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "ANCHOR: an MRI rule-out of residual breast cancer after chemotherapy";
pres.author = "Ekansh Goyal, Rohan Agarwal";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "DARK",
  background: { color: DARK },
  objects: [],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: MX, y: 0.42, w: W - 2 * MX, h: 0.75,
      fontFace: HEAD, fontSize: 28, bold: true, color: INK, align: "left", valign: "top", margin: 0 }, text: "" } },
    { text: { text: "ANCHOR  ·  Topics in AI for Healthcare, IIIT Hyderabad",
      options: { x: MX, y: H - 0.42, w: 7, h: 0.25, fontFace: BODY, fontSize: 10, color: MUTED, margin: 0 } } },
  ],
  slideNumber: { x: W - MX - 0.6, y: H - 0.42, w: 0.6, h: 0.25, fontFace: BODY, fontSize: 10, color: MUTED, align: "right" },
});

// ---------- helpers ----------
const imgSize = {};
async function loadSizes(files) {
  for (const f of files) { const m = await sharp(f).metadata(); imgSize[f] = [m.width, m.height]; }
}
// place an image inside a box, keeping its aspect ratio
function fit(slide, file, x, y, w, h, { align = "c", valign = "t", name } = {}) {
  const [iw, ih] = imgSize[file];
  let dw = w, dh = (w * ih) / iw;
  if (dh > h) { dh = h; dw = (h * iw) / ih; }
  const dx = align === "l" ? x : align === "r" ? x + w - dw : x + (w - dw) / 2;
  const dy = valign === "t" ? y : valign === "b" ? y + h - dh : y + (h - dh) / 2;
  slide.addImage({ path: file, x: dx, y: dy, w: dw, h: dh, altText: name || path.basename(file), objectName: name });
  return { x: dx, y: dy, w: dw, h: dh };
}
function txt(slide, text, opts) {
  slide.addText(text, { fontFace: BODY, fontSize: 16, color: INK, margin: 0, valign: "top", isTextBox: true, ...opts });
}
function card(slide, x, y, w, h, fill = TINT, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill, width: 0 },
    rectRadius: 0.08, objectName: name });
}
const iconCache = {};
async function iconPng(name, color = "#FFFFFF") {
  const key = name + color;
  if (!iconCache[key]) {
    const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[name], { color, size: 256 }));
    iconCache[key] = "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
  }
  return iconCache[key];
}
async function iconCircle(slide, name, x, y, d = 0.62, fill = TEAL) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill, width: 0 } });
  const pad = d * 0.25;
  slide.addImage({ data: await iconPng(name), x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad, altText: name });
}
function stat(slide, x, y, w, big, label, color = TEAL, bigSize = 44) {
  txt(slide, big, { x, y, w, h: 0.8, fontFace: HEAD, fontSize: bigSize, bold: true, color });
  txt(slide, label, { x, y: y + 0.82, w, h: 0.75, fontSize: 14, color: INK });
}
function content(title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}
const chartText = { catAxisLabelFontFace: BODY, valAxisLabelFontFace: BODY, dataLabelFontFace: BODY,
  titleFontFace: BODY, catAxisLabelColor: INK, valAxisLabelColor: MUTED, catAxisLabelFontSize: 13,
  valAxisLabelFontSize: 11, dataLabelFontSize: 13, dataLabelColor: INK, titleFontSize: 15, titleColor: INK };

async function build() {
  const files = ["mri_0.png", "mri_1.png", "mri_2.png", "crc_threshold.png", "recertify_simple.png"]
    .map((f) => path.join(FIG, f));
  const SEG = path.join(FIG, "segshift.png");
  const EVID = path.join(FIG, "evidence.png");
  const OCC = path.join(FIG, "occlusion.png");
  const SOL = path.join(FIG, "two_patients.png");
  await loadSizes([...files, SEG, EVID, OCC, SOL]);
  const [MRI0, MRI1, MRI2, CRC, RECERT] = files;

  // ===== 1. Title =====
  pres.addSection({ title: "Problem" });
  {
    const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Problem" });
    txt(s, "ANCHOR", { x: MX + 0.1, y: 1.25, w: 8.2, h: 1.1, fontFace: HEAD, fontSize: 60, bold: true, color: WHITE });
    txt(s, "An MRI rule-out of residual breast cancer after chemotherapy, with a controlled miss rate",
      { x: MX + 0.1, y: 2.5, w: 8.2, h: 1.3, fontSize: 26, color: PALE });
    txt(s, "Ekansh Goyal   ·   Rohan Agarwal", { x: MX + 0.1, y: 4.55, w: 8.2, h: 0.45, fontSize: 20, bold: true, color: WHITE });
    txt(s, [
      { text: "Topics in AI for Healthcare, IIIT Hyderabad", options: { breakLine: true } },
      { text: "Clinical partner: MNJ Institute of Oncology, Hyderabad" },
    ], { x: MX + 0.1, y: 5.1, w: 8.2, h: 0.8, fontSize: 16, color: PALE, paraSpaceAfter: 4 });
    const labels = ["Before chemotherapy", "Before surgery", "Tumour bed and what is left"];
    [MRI0, MRI1, MRI2].forEach((f, i) => {
      const y = 0.55 + i * 2.2, sz = 2.0;
      s.addImage({ path: f, x: W - MX - sz, y, w: sz, h: sz, altText: labels[i] });
      txt(s, labels[i], { x: W - MX - sz - 2.35, y: y + sz - 0.35, w: 2.2, h: 0.3, fontSize: 12, color: PALE, align: "right" });
    });
    s.addNotes("ANCHOR is a decision rule on breast MRI after chemotherapy. It decides which patients could be sent for a biopsy instead of going straight to surgery, and it is built so that the share of residual cancers it misses stays at a target we choose in advance, here 10 per cent. The images on the right are one real patient: before chemotherapy, before surgery, and the region where the tumour used to be.");
  }

  // ===== 2. The problem =====
  {
    const s = content("After chemotherapy, a third have no cancer left", "Problem");
    // 10 x 10 dot grid: 34 pCR
    const gx = MX, gy = 1.6, step = 0.39, d = 0.29;
    for (let i = 0; i < 100; i++) {
      const r = Math.floor(i / 10), c = i % 10;
      const col = i < 34 ? TEAL : "D5DADF";
      s.addShape(pres.shapes.OVAL, { x: gx + c * step, y: gy + r * step, w: d, h: d, fill: { color: col }, line: { color: col, width: 0 } });
    }
    txt(s, [
      { text: "34 of every 100", options: { bold: true, color: TEAL, breakLine: true } },
      { text: "patients in I-SPY 2 had no invasive cancer left in the breast or lymph nodes at surgery (pathologic complete response, pCR)." },
    ], { x: gx, y: gy + 10 * step + 0.1, w: 4.6, h: 1.0, fontSize: 14 });

    const rows = [
      ["FaProcedures", "All of them still have surgery", "Whether a patient had a complete response is only known once the tissue has been removed."],
      ["FaSyringe", "Trials are testing biopsy instead", "Omission trials select exceptional responders with imaging, then confirm with an image-guided biopsy."],
      ["FaSearch", "MRI models report the wrong number", "Published models give an AUROC. It does not say how many cancers a chosen cut-off would miss, or whether that holds at another hospital."],
    ];
    let y = 1.75;
    for (const [ic, head, body] of rows) {
      await iconCircle(s, ic, 6.15, y, 0.62);
      txt(s, head, { x: 7.0, y: y - 0.02, w: 5.7, h: 0.4, fontSize: 19, bold: true });
      txt(s, body, { x: 7.0, y: y + 0.42, w: 5.7, h: 0.9, fontSize: 15, color: "374151" });
      y += 1.5;
    }
    s.addNotes("In the I-SPY 2 trial, about a third of patients had a complete pathological response: no cancer left after chemotherapy. All of them still had surgery, because today you only find out from the surgical specimen. Several trials now test whether exceptional responders can skip surgery if imaging and a biopsy both say there is no cancer. MRI is the obvious first filter, but the MRI models in the literature are judged by AUROC, which does not tell you how many cancers a decision would miss.");
  }

  // ===== 3. Framing =====
  pres.addSection({ title: "Method" });
  {
    const s = content("We frame it as a rule-out with a fixed miss rate", "Method");
    // decision diagram
    card(s, MX, 1.85, 2.9, 1.5, TINT);
    txt(s, [{ text: "MRI before and after chemotherapy", options: { breakLine: true } }, { text: "ANCHOR score 0 to 1", options: { bold: true } }],
      { x: MX + 0.2, y: 2.05, w: 2.5, h: 1.2, fontSize: 15, valign: "middle" });
    s.addShape(pres.shapes.LINE, { x: MX + 2.9, y: 2.6, w: 0.75, h: -0.62, line: { color: MUTED, width: 2, endArrowType: "triangle" } });
    s.addShape(pres.shapes.LINE, { x: MX + 2.9, y: 2.6, w: 0.75, h: 0.62, line: { color: MUTED, width: 2, endArrowType: "triangle" } });
    card(s, MX + 3.75, 1.5, 3.3, 0.95, TEAL);
    txt(s, [{ text: "Below threshold: CLEAR", options: { bold: true, breakLine: true } }, { text: "image-guided biopsy work-up" }],
      { x: MX + 3.95, y: 1.58, w: 3.0, h: 0.8, fontSize: 15, color: WHITE, valign: "middle" });
    card(s, MX + 3.75, 2.75, 3.3, 0.95, RED);
    txt(s, [{ text: "Above threshold", options: { bold: true, breakLine: true } }, { text: "surgery as planned" }],
      { x: MX + 3.95, y: 2.83, w: 3.0, h: 0.8, fontSize: 15, color: WHITE, valign: "middle" });

    // two definitions
    const defs = [
      ["Miss rate (FNR)", "Share of patients with residual cancer who are cleared.", "Fixed in advance at 10%.", RED],
      ["Yield", "Share of cancer-free patients who are cleared.", "This is what a better model should raise.", TEAL],
    ];
    defs.forEach(([h, a, b, col], i) => {
      const x = MX + i * 3.55, y = 4.25;
      card(s, x, y, 3.35, 2.25, TINT);
      txt(s, h, { x: x + 0.25, y: y + 0.22, w: 2.9, h: 0.45, fontFace: HEAD, fontSize: 21, bold: true, color: col });
      txt(s, a, { x: x + 0.25, y: y + 0.8, w: 2.9, h: 0.7, fontSize: 15 });
      txt(s, b, { x: x + 0.25, y: y + 1.5, w: 2.9, h: 0.6, fontSize: 15, bold: true });
    });
    txt(s, "Why not AUROC?", { x: 8.15, y: 1.55, w: 4.6, h: 0.45, fontFace: HEAD, fontSize: 22, bold: true, color: INK });
    txt(s, [
      { text: "AUROC averages over every possible cut-off. A patient only meets one.", options: { bullet: true, breakLine: true } },
      { text: "For a rule that sends people away from surgery, the miss rate at that cut-off is the number that matters.", options: { bullet: true, breakLine: true } },
      { text: "It has to hold where the rule is used: other scanners, protocols and patient mix.", options: { bullet: true } },
    ], { x: 8.15, y: 2.15, w: 4.55, h: 3.2, fontSize: 16, paraSpaceAfter: 10 });
    s.addNotes("We treat the MRI as a rule-out test. Each patient gets a score. Below a threshold, the patient is cleared, meaning sent for a biopsy work-up rather than straight to surgery. Above it, surgery as planned. Two numbers describe the rule: the miss rate, the share of residual cancers that get cleared, which we fix at 10 per cent before looking at results; and the yield, the share of cancer-free patients who get cleared, which is what a better model should increase.");
  }

  // ===== 4. Data =====
  {
    const s = content("Three public cohorts: one to build, two to test once", "Method");
    const cohorts = [
      ["I-SPY 2 / ACRIN-6698", "Development", "865", "patients", ["571 residual cancer, 294 pCR", "517 train · 173 calibration · 175 test", "4 MRI visits, 6–8 DCE phases", "Scanners: 555 GE, 212 Siemens, 98 Philips"], TEAL],
      ["I-SPY 1 / ACRIN 6657", "External test 1", "112", "patients", ["82 residual cancer, 30 pCR", "Enrolled 2002–2006, older protocol", "3–6 DCE phases", "Tested once, pre-registered"], DARK],
      ["Breast-MRI-NACT-Pilot", "External test 2", "46", "patients", ["41 residual cancer, 5 pCR", "UCSF pilot study", "At least 3 DCE phases", "Tested once, pre-registered"], DARK],
    ];
    const cw = 3.85, gap = 0.3;
    cohorts.forEach(([name, role, n, unit, lines, col], i) => {
      const x = MX + i * (cw + gap), y = 1.7;
      card(s, x, y, cw, 4.6, TINT);
      txt(s, role.toUpperCase(), { x: x + 0.3, y: y + 0.28, w: cw - 0.6, h: 0.3, fontSize: 12, bold: true, color: col, charSpacing: 1 });
      txt(s, name, { x: x + 0.3, y: y + 0.62, w: cw - 0.6, h: 0.45, fontSize: 18, bold: true });
      txt(s, [{ text: n, options: { fontFace: HEAD, fontSize: 54, bold: true, color: col } }, { text: "  " + unit, options: { fontSize: 16, color: MUTED } }],
        { x: x + 0.3, y: y + 1.15, w: cw - 0.6, h: 1.0, valign: "bottom" });
      txt(s, lines.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < lines.length - 1 } })),
        { x: x + 0.3, y: y + 2.4, w: cw - 0.6, h: 2.0, fontSize: 14, paraSpaceAfter: 6 });
    });
    txt(s, "All from The Cancer Imaging Archive. Expert pre-treatment outlines and nnU-Net weights from MAMA-MIA.",
      { x: MX, y: 6.5, w: W - 2 * MX, h: 0.4, fontSize: 13, color: MUTED });
    s.addNotes("Everything uses public data. We built the model on 865 patients from I-SPY 2, with a frozen split into training, calibration and test. The two external cohorts were each opened once, under an analysis plan written beforehand. I-SPY 1 is older, from 2002 to 2006, with fewer contrast phases, so it tests transfer across era and protocol. NACT-Pilot is small and has only five complete responders.");
  }

  // ===== 5. Segmentation fails =====
  {
    const s = content("Segmenters keep finding tumour after it has gone", "Method");
    fit(s, SEG, MX, 1.6, 6.6, 4.4, { name: "Segmentation shift across visits" });
    txt(s, "Share of patients with segmented “tumour” above 0.1 mL, I-SPY 2, four MRI visits", { x: MX, y: 6.05, w: 6.6, h: 0.5, fontSize: 12, color: MUTED });
    const items = [
      ["90%", "of patients with no cancer left still had “tumour” segmented on the pre-surgery scan (MAMA-MIA nnU-Net).", RED],
      ["95%", "after we retrained nnU-Net on 517 post-treatment scans. It did not help.", RED],
      ["66%", "of these patients have trial FTV above 0.1 mL. Enhancing tissue stays whether or not cancer does, so the label itself is wrong.", AMBER],
    ];
    items.forEach(([big, label, col], i) => {
      const y = 1.6 + i * 1.55;
      txt(s, big, { x: 7.65, y, w: 1.75, h: 0.75, fontFace: HEAD, fontSize: 40, bold: true, color: col });
      txt(s, label, { x: 9.45, y: y + 0.06, w: 3.3, h: 1.35, fontSize: 14 });
    });
    card(s, 7.65, 6.0, 5.1, 0.6, TINT);
    txt(s, "So ANCHOR does not segment the tumour after treatment.", { x: 7.85, y: 6.0, w: 4.8, h: 0.6, fontSize: 15, bold: true, color: TEAL, valign: "middle" });
    s.addNotes("Most pipelines start by segmenting the tumour. We checked what that does after chemotherapy. The public MAMA-MIA segmenter, trained on untreated tumours, still finds tumour in 90 per cent of patients who have none left. The obvious fix is to train on post-treatment scans, so we did that, pre-registered, on 517 scans. It found tumour in 95 per cent. The reason is the label: the trial's own enhancing-volume measurement is positive in two thirds of complete responders, because enhancing tissue stays after the cancer is gone.");
  }

  // ===== 6. Pipeline =====
  {
    const s = content("ANCHOR measures what is left where the tumour was", "Method");
    const sz = 2.95, y = 1.5, gapI = 0.42;
    const caps = [["1", "Before chemotherapy", "expert tumour outline (green)"], ["2", "Before surgery", "same breast, months later"], ["3", "Tumour bed", "outline carried forward (yellow); enhancing tissue (cyan)"]];
    [MRI0, MRI1, MRI2].forEach((f, i) => {
      const x = MX + i * (sz + gapI);
      s.addImage({ path: f, x, y, w: sz, h: sz, altText: caps[i][1] });
      if (i < 2) s.addShape(pres.shapes.LINE, { x: x + sz + 0.07, y: y + sz / 2, w: gapI - 0.14, h: 0, line: { color: MUTED, width: 2.5, endArrowType: "triangle" } });
      txt(s, [{ text: caps[i][0] + "  " + caps[i][1], options: { bold: true, breakLine: true } }, { text: caps[i][2], options: { color: "374151" } }],
        { x, y: y + sz + 0.15, w: sz, h: 0.9, fontSize: 14 });
    });
    const steps = [
      ["Tumour-bed features", "Residual enhancement inside the bed and its kinetics. Here: 2.13 mL left."],
      ["Siamese 3D CNN", "One ResNet-18 encodes both scans; the head sees the pre-surgery scan and the change."],
      ["Score and threshold", "Score 0.81 is above the 0.476 threshold: surgery. Pathology: cancer was still there."],
    ];
    steps.forEach(([h, b], i) => {
      const x = 10.5, yy = 1.5 + i * 1.38;
      card(s, x, yy, 2.23, 1.23, i === 2 ? TEAL : TINT);
      txt(s, h, { x: x + 0.16, y: yy + 0.1, w: 1.95, h: 0.35, fontSize: 14, bold: true, color: i === 2 ? WHITE : INK });
      txt(s, b, { x: x + 0.16, y: yy + 0.42, w: 1.95, h: 0.8, fontSize: 11, color: i === 2 ? WHITE : "374151" });
    });
    txt(s, "Registration: ANTs SyN, pre-treatment to pre-surgery scan. Bed: pre-treatment outline warped forward and widened by 5 mm. The pipeline was frozen before any external test.",
      { x: MX, y: 6.0, w: W - 2 * MX, h: 0.6, fontSize: 13, color: MUTED });
    s.addNotes("Instead of segmenting, ANCHOR remembers where the tumour was. We register the pre-treatment scan to the pre-surgery scan and carry the expert outline forward, widened by 5 millimetres: the tumour bed. Then two models look at it. A small logistic model uses features of the enhancement left inside the bed. A Siamese 3D CNN compares the two scans. A logistic stacker combines them into one score. This patient scores 0.81, above the threshold of 0.476, so surgery goes ahead, and pathology confirmed residual cancer.");
  }

  // ===== 7. Two patients =====
  {
    const s = content("Two real patients, two decisions", "Method");
    fit(s, SOL, MX + 0.4, 1.5, W - 2 * MX - 0.8, 5.25, { name: "Two patients: surgery and clear" });
    s.addNotes("Here are two real I-SPY 2 patients through the same steps. Top: enhancement persists inside the bed, the score is 0.81, the patient goes to surgery, and cancer was found. Bottom: the bed is empty, the score is 0.25, the patient would be cleared for a biopsy work-up, and at surgery there was indeed no cancer left.");
  }

  // ===== 8. CRC =====
  {
    const s = content("The lowest-scoring residual cancers set the threshold", "Method");
    fit(s, CRC, MX, 1.5, W - 2 * MX, 3.5, { name: "Calibration scores and threshold" });
    const cols = [
      ["The rule", "Sort the 114 calibration patients with residual cancer by score. The threshold is the 11th lowest: k = ⌊α(n+1)⌋ = ⌊0.10 × 115⌋."],
      ["What it promises", "Conformal risk control: the expected miss rate for new patients is at most 10%, if they resemble the calibration patients."],
      ["What it does not", "The same rate inside every subgroup, or at a hospital whose patients differ. Those need the checks on the next slides."],
    ];
    cols.forEach(([h, b], i) => {
      const cw = 3.85, x = MX + i * (cw + 0.3), y = 5.2;
      card(s, x, y, cw, 1.6, TINT);
      txt(s, h, { x: x + 0.22, y: y + 0.15, w: cw - 0.44, h: 0.35, fontSize: 16, bold: true, color: i === 2 ? RED : TEAL });
      txt(s, b, { x: x + 0.22, y: y + 0.55, w: cw - 0.44, h: 1.0, fontSize: 13 });
    });
    s.addNotes("This is how the threshold is chosen. Take the calibration patients who had residual cancer, 114 of them, and sort their scores. The threshold is the 11th lowest, so 10 of the 114 fall below it. Conformal risk control says that, on average over calibration sets, a new patient with residual cancer is cleared with probability at most 10 per cent, as long as new patients are exchangeable with the calibration patients. Note that only residual-cancer patients set the threshold, so it does not depend on how common complete response is. It is a promise on average, not inside each subgroup.");
  }

  // ===== 9. Held-out results =====
  pres.addSection({ title: "Results" });
  {
    const s = content("5% of residual cancers missed on held-out patients", "Results");
    const st = [["5.2%", "of residual cancers missed (6 of 115); target 10%", TEAL], ["32%", "of cancer-free patients cleared (19 of 60)", TEAL],
      ["0.846", "AUROC on the 175 held-out patients", INK], ["0.76", "negative predictive value of the cleared group", INK]];
    st.forEach(([b, l, c], i) => stat(s, MX + (i % 2) * 3.0, 1.75 + Math.floor(i / 2) * 2.15, 2.75, b, l, c));
    s.addChart(pres.charts.BAR, [{ name: "Missed", labels: ["Usual (Youden) cut-off", "ANCHOR threshold"], values: [0.307, 0.088] }], {
      x: 6.9, y: 1.55, w: 5.85, h: 4.6, barDir: "bar", chartColors: [RED, TEAL], catAxisOrientation: "maxMin",
      showTitle: true, title: "Residual cancers missed, same model, calibration set", showLegend: false,
      showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%", valAxisLabelFormatCode: "0%",
      valAxisMaxVal: 0.4, valAxisMinVal: 0, valGridLine: { color: "E3E7EB", size: 0.75 }, catGridLine: { style: "none" },
      catAxisLineShow: false, valAxisLineShow: false, barGapWidthPct: 60, ...chartText, catAxisLabelFontSize: 14,
    });
    txt(s, "A Youden cut-off maximises sensitivity plus specificity and clears 75% of cancer-free patients, but misses almost a third of cancers.",
      { x: 6.9, y: 6.2, w: 5.85, h: 0.6, fontSize: 12, color: MUTED });
    s.addNotes("On the 175 held-out test patients the rule missed 6 of 115 residual cancers, 5.2 per cent, below the 10 per cent target, while clearing a third of the cancer-free patients. The chart shows why the threshold matters. With the same model, the usual Youden cut-off would miss 31 per cent of cancers. The CRC threshold missed 8.8 per cent on the calibration set.");
  }

  // ===== 10. AUROC vs yield =====
  {
    const s = content("Higher AUROC did not mean more patients cleared", "Results");
    const labels = ["Clinical only", "Multi-feature (published style)", "Tumour-bed tabular", "Siamese CNN only", "ANCHOR (fused)"];
    const common = { barDir: "bar", showLegend: false, showValue: true, dataLabelPosition: "outEnd", catGridLine: { style: "none" },
      valGridLine: { color: "E3E7EB", size: 0.75 }, catAxisLineShow: false, valAxisLineShow: false, barGapWidthPct: 55, showTitle: true,
      catAxisOrientation: "maxMin", ...chartText };
    s.addChart(pres.charts.BAR, [{ name: "AUROC", labels, values: [0.704, 0.734, 0.774, 0.708, 0.786] }], {
      ...common, x: MX, y: 1.55, w: 6.15, h: 4.3, chartColors: [MUTED], title: "AUROC (calibration set)",
      valAxisMinVal: 0.5, valAxisMaxVal: 0.85, dataLabelFormatCode: "0.000", valAxisLabelFormatCode: "0.00",
    });
    s.addChart(pres.charts.BAR, [{ name: "Yield", labels, values: [0.32, 0.29, 0.34, 0.19, 0.33] }], {
      ...common, x: 6.75, y: 1.55, w: 6.0, h: 4.3, chartColors: [TEAL], title: "Cancer-free patients cleared at a 10% miss rate",
      valAxisMinVal: 0, valAxisMaxVal: 0.45, dataLabelFormatCode: "0%", valAxisLabelFormatCode: "0%", catAxisHidden: true,
    });
    card(s, MX, 6.0, W - 2 * MX, 0.75, TINT);
    txt(s, "The threshold is set by the lowest-scoring residual cancers. Better average separation only helps if it moves that low tail. Yield: mean over 200 calibration half-splits.",
      { x: MX + 0.25, y: 6.0, w: W - 2 * MX - 0.5, h: 0.75, fontSize: 14, valign: "middle" });
    s.addNotes("This was the most surprising pattern. Adding the CNN raised AUROC from 0.774 to 0.786, a significant gain over the published-style model, but it cleared no more patients than the tabular model alone, and the CNN on its own was the worst at the target miss rate. The reason is that the threshold is set by the few residual cancers with the lowest scores. A model can separate the groups better on average without changing that tail.");
  }

  // ===== 11. External =====
  {
    const s = content("The miss rate held on two external cohorts", "Results");
    fit(s, EVID, MX, 1.5, 8.3, 5.2, { name: "Miss rate across evaluations", valign: "t" });
    const pts = [
      ["8 of 82", "residual cancers missed on I-SPY 1 (9.8%, 95% CI 4.3–18.3%), with 60% of cancer-free patients cleared", TEAL],
      ["0 of 41", "missed on NACT-Pilot (only 5 pCR, so no yield estimate)", TEAL],
      ["22–23%", "missed by models using a site-specific background-enhancement feature, which is why ANCHOR leaves it out", RED],
    ];
    pts.forEach(([b, l, c], i) => {
      const y = 1.6 + i * 1.65;
      txt(s, b, { x: 9.2, y, w: 3.55, h: 0.6, fontFace: HEAD, fontSize: 30, bold: true, color: c });
      txt(s, l, { x: 9.2, y: y + 0.62, w: 3.55, h: 0.95, fontSize: 13 });
    });
    s.addNotes("Both external tests were pre-registered and run once. On I-SPY 1, ANCHOR missed 8 of 82 residual cancers, 9.8 per cent, right at the target, with a wide confidence interval up to 18 per cent. On NACT-Pilot it missed none of 41. Re-splitting I-SPY 2 two hundred times gives a mean miss rate equal to the target, as the theory predicts. In orange: the Youden cut-off, and a model that used a background-enhancement feature whose definition depends on the site; that one broke on I-SPY 1, which is why it was excluded before the test.");
  }

  // ===== 12. Radiologist =====
  {
    const s = content("ANCHOR and the radiologist miss different cancers", "Results");
    const labels = ["Radiologist: no residual tumour on MRI", "ANCHOR, threshold matched to that yield", "Both must agree"];
    const common = { barDir: "bar", showLegend: false, showValue: true, dataLabelPosition: "outEnd", catGridLine: { style: "none" },
      valGridLine: { color: "E3E7EB", size: 0.75 }, catAxisLineShow: false, valAxisLineShow: false, barGapWidthPct: 50, showTitle: true,
      catAxisOrientation: "maxMin", ...chartText };
    s.addChart(pres.charts.BAR, [{ name: "Missed", labels, values: [6, 6, 2] }], {
      ...common, x: MX, y: 1.55, w: 6.6, h: 3.6, chartColors: [RED], title: "Residual cancers missed (of 82)",
      valAxisMinVal: 0, valAxisMaxVal: 8, dataLabelFormatCode: "0", valAxisLabelFormatCode: "0",
    });
    s.addChart(pres.charts.BAR, [{ name: "Cleared", labels, values: [0.45, 0.45, 0.31] }], {
      ...common, x: 7.3, y: 1.55, w: 5.45, h: 3.6, chartColors: [TEAL], title: "Cancer-free patients cleared",
      valAxisMinVal: 0, valAxisMaxVal: 0.6, dataLabelFormatCode: "0%", valAxisLabelFormatCode: "0%", catAxisHidden: true,
    });
    const notes = [
      ["NPV 0.82", "when both agree, against 0.68 for either alone. Its miss rate can never exceed ANCHOR's."],
      ["0.76 vs 0.64", "AUROC at 12 weeks: automated volume change against the radiologist's diameter change."],
    ];
    notes.forEach(([b, l], i) => {
      const x = MX + i * 6.15, y = 5.4;
      card(s, x, y, 5.95, 1.35, TINT);
      txt(s, b, { x: x + 0.25, y: y + 0.18, w: 2.2, h: 1.0, fontFace: HEAD, fontSize: 24, bold: true, color: TEAL, valign: "middle" });
      txt(s, l, { x: x + 2.5, y: y + 0.18, w: 3.25, h: 1.0, fontSize: 13, valign: "middle" });
    });
    s.addNotes("I-SPY 1 records the radiologist's tumour diameter, so we could compare with current practice. This is descriptive, after the one-shot test. A radiologic complete response missed 6 of 82 and cleared 45 per cent. ANCHOR, with its threshold set to the same yield, did exactly the same. But they miss different patients: requiring both to agree missed only 2 of 82, with a negative predictive value of 0.82. So ANCHOR is best seen as a second reader, not a replacement.");
  }

  // ===== 13. Subgroups =====
  pres.addSection({ title: "Limits and deployment" });
  {
    const s = content("Protection is uneven across subgroups", "Limits and deployment");
    // reports/y1_fairness.md: frozen ANCHOR, one pooled threshold, 200 re-splits of I-SPY 2 cal + test
    const groups = [
      ["Receptor subtype", ["HR+/HER2−", "HR+/HER2+", "Triple-negative", "HR−/HER2+ *"], [0.017, 0.115, 0.172, 0.353]],
      ["Scanner vendor", ["GE", "Siemens", "Philips"], [0.061, 0.148, 0.155]],
      ["Age", ["Under 40", "40–49", "50–59", "60 and over"], [0.066, 0.111, 0.057, 0.195]],
    ];
    const gw = 3.85, gg = 0.3;
    groups.forEach(([title, labels, values], i) => {
      const x = MX + i * (gw + gg);
      s.addChart(pres.charts.BAR, [{ name: title, labels, values }], {
        x, y: 1.45, w: gw, h: 3.55, barDir: "bar", catAxisOrientation: "maxMin", showTitle: true, title,
        chartColors: values.map((v) => (v > 0.1 ? RED : TEAL)), showLegend: false, showValue: true,
        dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", valAxisLabelFormatCode: "0%", valAxisMinVal: 0,
        valAxisMaxVal: 0.45, valAxisMajorUnit: 0.1, valGridLine: { color: "E3E7EB", size: 0.75 }, catGridLine: { style: "none" },
        catAxisLineShow: false, valAxisLineShow: false, barGapWidthPct: 45, ...chartText,
      });
    });
    txt(s, [
      { text: "Residual cancers missed per group, one pooled threshold (200 re-splits of I-SPY 2). ", options: {} },
      { text: "Red: above the 10% target. ", options: { color: RED, bold: true } },
      { text: "* only 10 residual cancers.", options: {} },
    ], { x: MX, y: 5.05, w: W - 2 * MX, h: 0.3, fontSize: 12, color: MUTED });
    const pts = [
      ["Misses cluster in TN and HER2+", "These are the subtypes where pCR is common, so a rule-out would help them most."],
      ["Fixing it costs yield", "Separate thresholds per subtype restore control but clear only 14% of cancer-free patients."],
      ["Small groups, wide intervals", "A precise subgroup estimate needs about 62 residual cancers in that group."],
    ];
    pts.forEach(([h, b], i) => {
      const x = MX + i * (gw + gg), y = 5.5;
      card(s, x, y, gw, 1.3, TINT);
      txt(s, h, { x: x + 0.22, y: y + 0.14, w: gw - 0.44, h: 0.35, fontSize: 15, bold: true, color: i === 0 ? RED : INK });
      txt(s, b, { x: x + 0.22, y: y + 0.52, w: gw - 0.44, h: 0.7, fontSize: 13 });
    });
    s.addNotes("The 10 per cent is an average over patients, and it is not spread evenly. Misses concentrate in triple-negative and HER2-positive, hormone-receptor-negative disease, which is exactly where complete response is common. Siemens and Philips scanners and women over 60 are also above target. Separate thresholds per subgroup fix the miss rate but clear very few patients at these sample sizes, and the intervals are wide: a precise subgroup estimate needs around 62 residual cancers in that subgroup.");
  }

  // ===== 14. Deployment =====
  {
    const s = content("Five steps to adopt ANCHOR at a new hospital", "Limits and deployment");
    const steps = [
      ["FaUsers", "Weight by local patient mix", "Subtype and age mix, known before any outcome"],
      ["FaDrawPolygon", "Outline the tumour automatically", "Same miss rate as the expert outline; spot-check the first cases"],
      ["FaExclamationTriangle", "Defer failed registrations", "Removed 2 of 8 I-SPY 1 misses"],
      ["FaSyncAlt", "Re-set the threshold locally", "After about 30 patients with pathology"],
      ["FaChartLine", "Monitor the miss rate", "Alarm after a median 66–75 patients if it drifts"],
    ];
    const sw = 2.3, gap = (W - 2 * MX - 5 * sw) / 4;
    for (let i = 0; i < steps.length; i++) {
      const [ic, h, b] = steps[i];
      const x = MX + i * (sw + gap);
      await iconCircle(s, ic, x + sw / 2 - 0.36, 1.55, 0.72);
      txt(s, `${i + 1}  ${h}`, { x, y: 2.4, w: sw, h: 0.65, fontSize: 15, bold: true, align: "center" });
      txt(s, b, { x, y: 3.05, w: sw, h: 0.7, fontSize: 12, color: "374151", align: "center" });
    }
    fit(s, RECERT, MX, 3.95, 4.6, 2.8, { align: "l", name: "Recertification" });
    txt(s, "Step 4 on I-SPY 1", { x: 5.6, y: 4.1, w: 7.1, h: 0.4, fontSize: 17, bold: true });
    txt(s, [
      { text: "A model whose I-SPY 2 threshold broke externally missed 22% of cancers.", options: { bullet: true, breakLine: true } },
      { text: "Re-setting the threshold on 30 labelled local patients brought it to 8%, while still clearing about a third of cancer-free patients.", options: { bullet: true, breakLine: true } },
      { text: "The monitor is anytime-valid: checking after every patient does not inflate false alarms (2% for ANCHOR, against 22% for naive repeated testing).", options: { bullet: true } },
    ], { x: 5.6, y: 4.55, w: 7.1, h: 2.3, fontSize: 14, paraSpaceAfter: 8 });
    s.addNotes("A new hospital, such as MNJ, has different patients and scanners. Each of these five steps was tested. First, re-weight the calibration by the hospital's subtype and age mix, which needs no outcomes. Second, the expert outline can be replaced by an automatic one with the same results. Third, defer patients whose registration fails. Fourth, once about 30 patients have pathology, re-set the threshold locally: the chart shows a broken model repaired this way. Fifth, monitor the miss rate continuously with a test that can be checked after every patient without raising false alarms.");
  }

  // ===== 15. Biopsy pathway =====
  {
    const s = content("Adding a biopsy brings the miss rate to 2–4%", "Limits and deployment");
    const boxes = [
      ["100", "patients after chemotherapy", INK],
      ["13–21", "cleared by ANCHOR and offered an image-guided biopsy", TEAL],
      ["10–15", "surgeries avoided when the biopsy is also negative", TEAL],
    ];
    boxes.forEach(([b, l, c], i) => {
      const x = MX + i * 4.15, y = 1.75, bw = 3.6;
      card(s, x, y, bw, 2.3, TINT);
      txt(s, b, { x: x + 0.3, y: y + 0.25, w: bw - 0.6, h: 1.0, fontFace: HEAD, fontSize: 48, bold: true, color: c });
      txt(s, l, { x: x + 0.3, y: y + 1.3, w: bw - 0.6, h: 0.8, fontSize: 15 });
      if (i < 2) s.addShape(pres.shapes.LINE, { x: x + bw + 0.08, y: y + 1.15, w: 0.4, h: 0, line: { color: MUTED, width: 2.5, endArrowType: "triangle" } });
    });
    const cmp = [
      ["2–4%", "pathway miss rate: ANCHOR triage, then a core biopsy that finds 50% of residual cancers", TEAL],
      ["50%", "miss rate if the same biopsy were offered to everyone instead", RED],
    ];
    cmp.forEach(([b, l, c], i) => {
      const x = MX + i * 6.15, y = 4.45;
      txt(s, b, { x, y, w: 1.9, h: 0.8, fontFace: HEAD, fontSize: 36, bold: true, color: c });
      txt(s, l, { x: x + 2.0, y: y + 0.08, w: 3.9, h: 0.9, fontSize: 14 });
    });
    card(s, MX, 5.65, W - 2 * MX, 1.1, TINT);
    txt(s, "The misses matter: 6 of the 8 residual cancers cleared on I-SPY 1 were moderate or extensive (RCB II–III), and 4 of the 8 had a recurrence or died. Omitting surgery needs both the MRI rule and the biopsy to be negative, as in current trials. Per 100 patients; biopsy errors assumed independent of MRI errors, which is optimistic.",
      { x: MX + 0.25, y: 5.7, w: W - 2 * MX - 0.5, h: 1.0, fontSize: 13, valign: "middle" });
    s.addNotes("ANCHOR is a triage step, not a replacement for surgery. Combined with a core biopsy that finds only half of residual cancers, the whole pathway misses 2 to 4 per cent, compared with 50 per cent if that biopsy were used on everyone. Per 100 patients, 13 to 21 get a biopsy and 10 to 15 avoid surgery. The cancers ANCHOR does miss are mostly substantial, so the biopsy step is not optional.");
  }

  // ===== 16. Interpretability =====
  pres.addSection({ title: "Analysis" });
  {
    const s = content("The CNN's score depends on the tumour bed", "Analysis");
    fit(s, OCC, MX, 1.5, W - 2 * MX, 3.9, { name: "Occlusion and Grad-CAM" });
    const st = [["34%", "of the importance lies in the tumour bed, which is 2.8% of the volume", TEAL],
      ["60 of 60", "patients: deleting the top-ranked regions lowered the risk more than deleting random ones", TEAL],
      ["Withdrawn", "Grad-CAM agreed poorly with occlusion (ρ −0.13 to 0.58 over nine cases) and points away from the bed here", RED]];
    st.forEach(([b, l, c], i) => {
      const x = MX + i * 4.15;
      txt(s, b, { x, y: 5.55, w: 3.8, h: 0.6, fontFace: HEAD, fontSize: 28, bold: true, color: c });
      txt(s, l, { x, y: 6.15, w: 3.8, h: 0.75, fontSize: 13 });
    });
    s.addNotes("To see what the CNN uses, we blanked regions of the input and measured the drop in predicted risk. The score depends on the tumour bed: it is under 3 per cent of the volume but carries a third of the importance, and for this patient the most important region is the residual enhancement. A deletion test on 60 patients confirmed the maps are faithful to the network. Grad-CAM, the usual method, disagreed and pointed away from the bed, so we withdrew it. Faithful to the network does not mean clinically correct; that needs clinicians.");
  }

  // ===== 17. What did not help =====
  {
    const s = content("Bigger image models did not clear more patients", "Analysis");
    const neg = [
      ["Decision-focused training", "no robust gain"], ["Subtype-specific models", "trade misses between subtypes"],
      ["MedicalNet pretraining", "AUROC 0.784 vs 0.786"], ["Four-visit CNN", "I-SPY 1 AUROC 0.64"],
      ["Trajectory features (v2)", "+0.6 points over 200 re-splits"], ["Diffusion MRI (ADC)", "no overall gain"],
      ["Intensity harmonisation", "fixes one cohort, harms another"], ["Post-treatment segmenter", "12% yield vs 33%"],
    ];
    const cw = 3.6, ch = 0.98;
    neg.forEach(([h, b], i) => {
      const x = MX + (i % 2) * (cw + 0.25), y = 1.55 + Math.floor(i / 2) * (ch + 0.2);
      card(s, x, y, cw, ch, TINT);
      txt(s, h, { x: x + 0.2, y: y + 0.13, w: cw - 0.4, h: 0.35, fontSize: 14, bold: true });
      txt(s, b, { x: x + 0.2, y: y + 0.5, w: cw - 0.4, h: 0.35, fontSize: 13, color: "374151" });
    });
    const rx = 8.45;
    txt(s, "Why the yield is bounded", { x: rx, y: 1.55, w: 4.3, h: 0.45, fontFace: HEAD, fontSize: 21, bold: true });
    txt(s, "6 of 14", { x: rx, y: 2.2, w: 4.3, h: 0.8, fontFace: HEAD, fontSize: 44, bold: true, color: RED });
    txt(s, "missed cancers showed no enhancing tissue at all on the pre-surgery scan. No model of that scan can find them.",
      { x: rx, y: 3.0, w: 4.3, h: 1.0, fontSize: 14 });
    txt(s, "23–52%", { x: rx, y: 4.2, w: 4.3, h: 0.8, fontFace: HEAD, fontSize: 44, bold: true, color: AMBER });
    txt(s, "yield of one fixed model across 200 re-splits of I-SPY 2. A single 175-patient test set cannot rank models by yield.",
      { x: rx, y: 5.0, w: 4.3, h: 1.0, fontSize: 14 });
    s.addNotes("We tried many ways to clear more patients, and none worked robustly. ANCHOR v2 with trajectory features looked 10 points better on the test split, but over 200 re-splits the gain was 0.6 points: it was split luck. The yield of a single fixed model varies from 23 to 52 per cent depending on the split. The deeper reason is on the right: 6 of the 14 missed cancers had no enhancing tissue on the scan. More information, such as a biopsy, will help more than a bigger image model.");
  }

  // ===== 18. Limitations =====
  {
    const s = content("What this work does not show", "Analysis");
    card(s, MX, 1.55, 4.3, 5.2, DARK);
    txt(s, "1 in 3", { x: MX + 0.35, y: 2.35, w: 3.6, h: 1.0, fontFace: HEAD, fontSize: 52, bold: true, color: WHITE });
    txt(s, "cleared patients still has some residual disease (NPV ≈ 0.7). ANCHOR is a triage to biopsy, not a replacement for surgery.",
      { x: MX + 0.35, y: 3.5, w: 3.6, h: 2.2, fontSize: 18, color: PALE });
    const lim = [
      ["FaGlobeAmericas", "Narrow external evidence", "Both external cohorts come from the same US trial network. Transfer across health systems is untested."],
      ["FaHospital", "No Indian data yet", "No MNJ patients; the mix correction for an Indian population is simulated from published subtype rates."],
      ["FaLayerGroup", "Small subgroups", "Subgroup miss rates are imprecise; pCR also includes lymph nodes, which a breast region cannot see."],
      ["FaUserMd", "No clinical study", "Retrospective trial data only. No reader study, usability test, scan–rescan study or prospective validation."],
    ];
    for (let i = 0; i < lim.length; i++) {
      const [ic, h, b] = lim[i];
      const y = 1.55 + i * 1.32;
      await iconCircle(s, ic, 5.35, y + 0.05, 0.6);
      txt(s, h, { x: 6.2, y, w: 6.5, h: 0.38, fontSize: 17, bold: true });
      txt(s, b, { x: 6.2, y: y + 0.4, w: 6.5, h: 0.85, fontSize: 14, color: "374151" });
    }
    s.addNotes("The main limit is clinical: about one in three cleared patients still has some residual disease, so ANCHOR cannot by itself justify skipping surgery. The external evidence is narrow, both cohorts are from the I-SPY network in the US, and we have no Indian data yet. Subgroups are small. And all of this is retrospective; no clinician has used the tool.");
  }

  // ===== 19. Conclusion =====
  pres.addSection({ title: "Conclusion" });
  {
    const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Conclusion" });
    txt(s, "Summary", { x: MX + 0.1, y: 0.6, w: 6.0, h: 0.7, fontFace: HEAD, fontSize: 34, bold: true, color: WHITE });
    const sum = [
      "A miss-rate target can be set for MRI after chemotherapy: 5% on held-out data and within the 10% target on two external cohorts.",
      "Follow the tumour bed, do not segment the tumour: segmenters find tumour in at least 90% of complete responders.",
      "ANCHOR is a triage to biopsy. With the radiologist it missed 2 of 82; with a biopsy step the pathway misses 2–4%.",
    ];
    txt(s, sum.map((t, i) => ({ text: t, options: { bullet: { type: "number" }, breakLine: i < sum.length - 1 } })),
      { x: MX + 0.1, y: 1.5, w: 6.1, h: 4.2, fontSize: 18, color: WHITE, paraSpaceAfter: 16 });
    const nx = 7.35;
    card(s, nx, 0.6, W - MX - nx, 4.6, "174C45");
    txt(s, "Next steps with MNJ", { x: nx + 0.35, y: 0.85, w: 4.7, h: 0.5, fontFace: HEAD, fontSize: 22, bold: true, color: WHITE });
    txt(s, [
      { text: "De-identification tool built and tested, so MNJ can share scans without identifiers", options: { bullet: true, breakLine: true } },
      { text: "Validation protocol: weight by local mix, re-set after about 30 patients, monitor continuously", options: { bullet: true, breakLine: true } },
      { text: "About 62 residual cancers (80–90 patients) give an upper bound of 20% on the local miss rate", options: { bullet: true, breakLine: true } },
      { text: "Patient data only after ethics approval", options: { bullet: true } },
    ], { x: nx + 0.35, y: 1.5, w: 4.75, h: 3.6, fontSize: 15, color: PALE, paraSpaceAfter: 12 });
    txt(s, "Thank you. Questions?", { x: MX + 0.1, y: 6.05, w: 6.0, h: 0.5, fontSize: 22, bold: true, color: WHITE });
    txt(s, "Code, reports and pre-registrations: github.com/the-ronnie/anchor-breast-mri", { x: MX + 0.1, y: 6.65, w: 9, h: 0.35, fontSize: 13, color: PALE });
    s.addNotes("To sum up: a miss-rate target for post-chemotherapy MRI is achievable and held on two external cohorts. The key design choice is to follow the tumour bed instead of segmenting the tumour. And the right clinical role is triage to biopsy, ideally together with the radiologist. The next step is a local validation at MNJ. We have built a de-identification tool so the hospital can share scans safely, and written a validation protocol; patient data will only come after ethics approval.");
  }

  await pres.writeFile({ fileName: OUT });
  if (process.env.APPLY_THEME) {
    const { applyTheme } = require(process.env.APPLY_THEME);
    await applyTheme(OUT, THEME);
  }
  console.log("wrote", OUT);
}

build().catch((e) => { console.error(e); process.exit(1); });

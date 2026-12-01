// Final presentation deck for ANCHOR (16:9, 21 main slides + 10 appendix slides, speaker notes on every slide).
// Story: motivation -> use case -> approach -> results as four questions (each with an insight) -> impact and deployment.
//
// Build:
//   python3 scripts/fig_deck.py                      # slide figures -> slides/final/fig/
//   npm install pptxgenjs react-icons react react-dom sharp   (once, anywhere; point NODE_PATH at its node_modules)
//   node slides/final/build_deck.js                  # -> slides/final/ANCHOR_presentation.pptx
// Optional: APPLY_THEME=/path/to/apply_theme.js writes the palette into the deck's theme as well.
// All colours are written as hex, so the deck looks the same with or without that step.

const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");

const FIG = path.join(__dirname, "fig");
const OUT = path.join(__dirname, "ANCHOR_presentation.pptx");
// Public demo link; empty until the Hugging Face Space (deploy/build_hf_space.sh) is deployed.
const DEMO_URL = "";
const DEMO_TEXT = DEMO_URL || "python app/anchor_demo.py (Hugging Face Space ready in deploy/)";

// ---------- palette and type ----------
const INK = "1F2A37", DARK = "0E3B36", TINT = "EEF4F3", TEAL = "157A6E", RED = "B03A2E",
  MUTED = "6B7480", LIGHT = "B8C0C8", WHITE = "FFFFFF", AMBER = "C98B2B", PALE = "CFE3DF", BODYC = "374151",
  REDTINT = "F6E7E5", GREY = "E5E8EB";
const HEAD = "Century Schoolbook", BODY = "Arial";
const THEME = {
  name: "ANCHOR", headFontFace: HEAD, bodyFontFace: BODY,
  colors: { dk1: INK, lt1: WHITE, dk2: DARK, lt2: TINT, accent1: TEAL, accent2: RED, accent3: MUTED,
    accent4: AMBER, accent5: "2A9D8F", accent6: LIGHT, hlink: TEAL, folHlink: DARK },
};

const W = 13.333, H = 7.5, MX = 0.6, CW = W - 2 * MX;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "ANCHOR: an MRI rule-out of residual breast cancer after chemotherapy";
pres.author = "Ekansh Goyal, Rohan Agarwal";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

// ---------- layouts ----------
pres.defineSlideMaster({ title: "DARK", background: { color: DARK }, objects: [] });
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: MX, y: 0.52, w: CW, h: 0.75,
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
function card(slide, x, y, w, h, fill = TINT, name, line) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill },
    line: { color: line || fill, width: line ? 1 : 0 }, rectRadius: 0.08, objectName: name });
}
function arrow(slide, x, y, w, h, color = MUTED, width = 2) {
  const up = h < 0;  // a line going up is drawn as a box from its end point, flipped vertically
  slide.addShape(pres.shapes.LINE, { x, y: up ? y + h : y, w, h: Math.abs(h), flipV: up, line: { color, width, endArrowType: "triangle" } });
}
// a box with a bold heading and a body line, text centred
function node(slide, x, y, w, h, head, body, { fill = TINT, color = INK, sub = BODYC, size = 14, line } = {}) {
  card(slide, x, y, w, h, fill, undefined, line);
  const runs = [{ text: head, options: { bold: true, color, breakLine: !!body } }];
  if (body) runs.push({ text: body, options: { color: sub, fontSize: size - 2 } });
  txt(slide, runs, { x: x + 0.1, y, w: w - 0.2, h, fontSize: size, align: "center", valign: "middle" });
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
// the slide's place in the story, above the title
function content(title, section, kicker) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  txt(s, kicker.toUpperCase(), { x: MX, y: 0.2, w: 8, h: 0.26, fontSize: 11, bold: true, color: TEAL, charSpacing: 1.5 });
  s.addText(title, { placeholder: "title" });
  return s;
}
// the one-line takeaway at the foot of a results slide
async function insight(slide, text, label = "Insight", y = 6.22) {
  card(slide, MX, y, CW, 0.66, DARK);
  slide.addImage({ data: await iconPng("FaLightbulb", "#F2C14E"), x: MX + 0.22, y: y + 0.16, w: 0.34, h: 0.34, altText: "insight" });
  txt(slide, [{ text: label + ":  ", options: { bold: true, color: "F2C14E" } }, { text, options: { color: WHITE } }],
    { x: MX + 0.72, y, w: CW - 0.95, h: 0.66, fontSize: 15, valign: "middle" });
}
// a simple striped table: first row is the header
function table(slide, rows, { x = MX, y = 1.5, w = CW, colW, fontSize = 14, rowH = 0.5 } = {}) {
  const data = rows.map((r, i) => r.map((c) => ({ text: String(c), options: i === 0
    ? { bold: true, color: WHITE, fill: { color: DARK } } : { color: INK, fill: { color: i % 2 ? WHITE : TINT } } })));
  slide.addTable(data, { x, y, w, colW, rowH, fontFace: BODY, fontSize, valign: "middle", border: { type: "solid", pt: 0.5, color: "D5DADF" } });
}
const chartText = { catAxisLabelFontFace: BODY, valAxisLabelFontFace: BODY, dataLabelFontFace: BODY,
  titleFontFace: BODY, catAxisLabelColor: INK, valAxisLabelColor: MUTED, catAxisLabelFontSize: 13,
  valAxisLabelFontSize: 11, dataLabelFontSize: 13, dataLabelColor: INK, titleFontSize: 15, titleColor: INK };
const barCommon = { barDir: "bar", showLegend: false, showValue: true, dataLabelPosition: "outEnd", catGridLine: { style: "none" },
  catAxisLineShow: false, valAxisLineShow: false, showTitle: true, catAxisOrientation: "maxMin", ...chartText };

async function build() {
  const F = (f) => path.join(FIG, f);
  const [MRI0, MRI1, MRI2, CRC, RECERT, SEG, EVID, OCC, SOL, DEMO] = ["mri_0.png", "mri_1.png", "mri_2.png",
    "crc_threshold.png", "recertify_simple.png", "segshift.png", "evidence.png", "occlusion.png", "two_patients.png", "demo.png"].map(F);
  const TRAJ = F("trajectories.png"), CONSORT = F("consort.png");
  await loadSizes([MRI0, MRI1, MRI2, CRC, RECERT, SEG, EVID, OCC, SOL, DEMO, TRAJ, CONSORT]);

  // ======================================================= MOTIVATION
  pres.addSection({ title: "Motivation" });
  // ----- 1. Title -----
  {
    const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Motivation" });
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
    s.addNotes("ANCHOR is a decision rule on breast MRI after chemotherapy. It decides which patients could be offered a biopsy instead of going straight to surgery, and it is built so that the share of residual cancers it misses stays at a target we choose in advance, here 10 per cent. The images are one real patient: before chemotherapy, before surgery, and the region where the tumour used to be.");
  }

  // ----- 2. The clinical problem -----
  {
    const s = content("After chemotherapy, a third have no cancer left", "Motivation", "Motivation");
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
      ["FaSearch", "MRI is the natural first filter", "It is the most accurate imaging test for residual disease, but not specific enough to rule it out on its own."],
    ];
    let y = 1.75;
    for (const [ic, head, body] of rows) {
      await iconCircle(s, ic, 6.15, y, 0.62);
      txt(s, head, { x: 7.0, y: y - 0.02, w: 5.7, h: 0.4, fontSize: 19, bold: true });
      txt(s, body, { x: 7.0, y: y + 0.42, w: 5.7, h: 0.9, fontSize: 15, color: BODYC });
      y += 1.5;
    }
    s.addNotes("In the I-SPY 2 trial, about a third of patients had a complete pathological response: no cancer left after chemotherapy. All of them still had surgery, because today you only find out from the surgical specimen. Several trials now test whether exceptional responders can skip surgery if imaging and a biopsy both say there is no cancer. MRI is the obvious first filter, but on its own it is not specific enough.");
  }

  // ----- 3. Use case: where ANCHOR sits -----
  {
    const s = content("Where ANCHOR fits in the treatment pathway", "Motivation", "Use case");
    const lx = MX, lw = 1.15, x0 = MX + 1.35, bw = 1.95, gap = 0.26, cx = (i) => x0 + i * (bw + gap);
    // lane labels
    card(s, lx, 1.55, lw, 1.1, GREY);
    txt(s, "Today", { x: lx, y: 1.55, w: lw, h: 1.1, fontSize: 15, bold: true, align: "center", valign: "middle" });
    card(s, lx, 3.2, lw, 2.35, PALE);
    txt(s, "With ANCHOR", { x: lx, y: 3.2, w: lw, h: 2.35, fontSize: 15, bold: true, align: "center", valign: "middle", color: DARK });
    // today
    const today = [["Diagnosis", "biopsy and baseline MRI"], ["Chemotherapy", "about six months"], ["Pre-surgery MRI", "read by a radiologist"],
      ["Surgery", "for every patient"], ["Pathology", "1 in 3 had no cancer left"]];
    today.forEach(([h, b], i) => {
      node(s, cx(i), 1.55, bw, 1.1, h, b, i === 4 ? { fill: REDTINT, color: RED } : {});
      if (i < 4) arrow(s, cx(i) + bw + 0.03, 2.1, gap - 0.06, 0);
    });
    // with ANCHOR
    node(s, cx(0), 3.82, bw, 1.1, "Pre-surgery MRI", "same scan, no extra imaging");
    arrow(s, cx(0) + bw + 0.03, 4.37, gap - 0.06, 0);
    node(s, cx(1), 3.82, bw, 1.1, "ANCHOR", "score vs a certified threshold", { fill: TEAL, color: WHITE, sub: PALE });
    arrow(s, cx(1) + bw + 0.03, 4.2, gap - 0.03, -0.62, TEAL);
    arrow(s, cx(1) + bw + 0.03, 4.55, gap - 0.03, 0.55, RED);
    node(s, cx(2), 3.2, bw, 0.95, "Cleared", "score below threshold", { fill: TINT, color: TEAL, line: TEAL });
    arrow(s, cx(2) + bw + 0.03, 3.67, gap - 0.06, 0, TEAL);
    node(s, cx(3), 3.2, bw, 0.95, "Image-guided biopsy", "of the tumour bed", { fill: TINT, color: TEAL, line: TEAL });
    arrow(s, cx(3) + bw + 0.03, 3.67, gap - 0.06, 0, TEAL);
    node(s, cx(4), 3.2, bw, 0.95, "Both negative", "candidate to omit surgery, in a trial", { fill: TEAL, color: WHITE, sub: PALE, size: 13 });
    node(s, cx(2), 4.6, bw, 0.95, "Not cleared", "score above threshold", { fill: REDTINT, color: RED, line: RED });
    arrow(s, cx(2) + bw + 0.03, 5.07, gap - 0.06, 0, RED);
    node(s, cx(3), 4.6, 2 * bw + gap, 0.95, "Surgery as planned", "no change to today's care", { fill: GREY });
    // message
    card(s, MX, 5.85, CW, 0.9, TINT);
    txt(s, [
      { text: "ANCHOR does not decide to skip surgery. ", options: { bold: true, color: TEAL } },
      { text: "It decides who is offered a biopsy work-up first. Users: the breast radiologist and the tumour board; the hospital re-checks the threshold on its own patients." },
    ], { x: MX + 0.25, y: 5.85, w: CW - 0.5, h: 0.9, fontSize: 15, valign: "middle" });
    s.addNotes("This is the use case. Today every patient goes from chemotherapy to surgery, and pathology later shows that a third had no cancer left. With ANCHOR, the same pre-surgery MRI gets a score. If it is below a certified threshold, the patient is cleared, which means offered an image-guided biopsy of the tumour bed. Only if both are negative would surgery be omitted, and today that happens only inside trials. Everyone else has surgery as planned, so for them nothing changes.");
  }

  // ----- 4. The gap -----
  {
    const s = content("A rule-out needs a miss rate, not an AUROC", "Motivation", "The gap");
    txt(s, "Published MRI models report AUROC", { x: MX, y: 1.55, w: 6.0, h: 0.45, fontFace: HEAD, fontSize: 21, bold: true });
    txt(s, [
      { text: "AUROC averages over every possible cut-off. A patient meets only one.", options: { bullet: true, breakLine: true } },
      { text: "It does not say how many residual cancers that cut-off will miss.", options: { bullet: true, breakLine: true } },
      { text: "It does not say whether the cut-off still works at another hospital.", options: { bullet: true } },
    ], { x: MX, y: 2.1, w: 6.0, h: 1.8, fontSize: 16, paraSpaceAfter: 8 });
    txt(s, "What a safe rule-out needs", { x: MX, y: 4.05, w: 6.0, h: 0.45, fontFace: HEAD, fontSize: 21, bold: true });
    const req = [["FaBullseye", "A miss rate fixed in advance"], ["FaHospital", "That holds on another hospital's data"], ["FaMagic", "That works without an expert outline"]];
    for (let i = 0; i < req.length; i++) {
      await iconCircle(s, req[i][0], MX, 4.6 + i * 0.6, 0.46);
      txt(s, req[i][1], { x: MX + 0.62, y: 4.6 + i * 0.6, w: 5.4, h: 0.46, fontSize: 16, valign: "middle" });
    }
    const defs = [
      ["Miss rate (FNR)", "Share of patients with residual cancer who are cleared.", "We fix it at 10% before looking at any result.", RED],
      ["Yield", "Share of cancer-free patients who are cleared.", "This is what a better model should raise.", TEAL],
    ];
    defs.forEach(([h, a, b, col], i) => {
      const x = 7.1, y = 1.55 + i * 2.65;
      card(s, x, y, CW - 6.5, 2.4, TINT);
      txt(s, h, { x: x + 0.3, y: y + 0.25, w: 5, h: 0.5, fontFace: HEAD, fontSize: 24, bold: true, color: col });
      txt(s, a, { x: x + 0.3, y: y + 0.9, w: 5, h: 0.6, fontSize: 16 });
      txt(s, b, { x: x + 0.3, y: y + 1.55, w: 5, h: 0.6, fontSize: 16, bold: true });
    });
    s.addNotes("The models in the literature are judged by AUROC. That averages over all cut-offs, but a patient meets one cut-off, and AUROC does not say how many cancers that cut-off misses, or whether it still holds at another hospital. So we ask for three things: a miss rate fixed in advance, that holds on new data, and that does not need an expert to outline the tumour. Two numbers describe the rule: the miss rate, which we fix at 10 per cent, and the yield, the share of cancer-free patients cleared, which is what a better model should increase.");
  }

  // ======================================================= APPROACH
  pres.addSection({ title: "Approach" });
  // ----- 5. Data -----
  {
    const s = content("Three public cohorts: one to build, two to test once", "Approach", "Data");
    const cohorts = [
      ["I-SPY 2 / ACRIN-6698", "Development", "865", ["571 residual cancer, 294 pCR", "517 train · 173 calibration · 175 test", "4 MRI visits, 6–8 DCE phases", "Scanners: 555 GE, 212 Siemens, 98 Philips"], TEAL],
      ["I-SPY 1 / ACRIN 6657", "External test 1", "112", ["82 residual cancer, 30 pCR", "Enrolled 2002–2006, older protocol", "3–6 DCE phases", "Tested once, pre-registered"], DARK],
      ["Breast-MRI-NACT-Pilot", "External test 2", "46", ["41 residual cancer, 5 pCR", "UCSF pilot study", "At least 3 DCE phases", "Tested once, pre-registered"], DARK],
    ];
    const cw = 3.85, gap = 0.29;
    cohorts.forEach(([name, role, n, lines, col], i) => {
      const x = MX + i * (cw + gap), y = 1.6;
      card(s, x, y, cw, 4.55, TINT);
      txt(s, role.toUpperCase(), { x: x + 0.3, y: y + 0.28, w: cw - 0.6, h: 0.3, fontSize: 12, bold: true, color: col, charSpacing: 1 });
      txt(s, name, { x: x + 0.3, y: y + 0.62, w: cw - 0.6, h: 0.45, fontSize: 18, bold: true });
      txt(s, [{ text: n, options: { fontFace: HEAD, fontSize: 54, bold: true, color: col } }, { text: "  patients", options: { fontSize: 16, color: MUTED } }],
        { x: x + 0.3, y: y + 1.15, w: cw - 0.6, h: 1.0, valign: "bottom" });
      txt(s, lines.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < lines.length - 1 } })),
        { x: x + 0.3, y: y + 2.4, w: cw - 0.6, h: 2.0, fontSize: 14, paraSpaceAfter: 6 });
    });
    txt(s, "All from The Cancer Imaging Archive. Expert pre-treatment outlines and nnU-Net weights from MAMA-MIA. Every look at held-out outcomes was logged (65 entries).",
      { x: MX, y: 6.35, w: CW, h: 0.45, fontSize: 13, color: MUTED });
    s.addNotes("Everything uses public data. We built the model on 865 patients from I-SPY 2, with a frozen split into training, calibration and test. The two external cohorts were each opened once, under an analysis plan written beforehand. I-SPY 1 is older, from 2002 to 2006, with fewer contrast phases, so it tests transfer across era and protocol. NACT-Pilot is small and has only five complete responders.");
  }

  // ----- 6. Segmentation fails -----
  {
    const s = content("Segmenters keep finding tumour after it has gone", "Approach", "First finding");
    fit(s, SEG, MX, 1.55, 6.6, 4.0, { name: "Segmentation shift across visits" });
    txt(s, "Share of patients with segmented “tumour” above 0.1 mL, I-SPY 2, four MRI visits", { x: MX, y: 5.6, w: 6.6, h: 0.45, fontSize: 12, color: MUTED });
    const items = [
      ["90%", "of patients with no cancer left still had “tumour” segmented on the pre-surgery scan (MAMA-MIA nnU-Net).", RED],
      ["95%", "after we retrained nnU-Net on 517 post-treatment scans. It did not help.", RED],
      ["66%", "of these patients have trial FTV above 0.1 mL. Enhancing tissue stays whether or not cancer does, so the label itself is wrong.", AMBER],
    ];
    items.forEach(([big, label, col], i) => {
      const y = 1.55 + i * 1.5;
      txt(s, big, { x: 7.65, y, w: 1.75, h: 0.75, fontFace: HEAD, fontSize: 40, bold: true, color: col });
      txt(s, label, { x: 9.45, y: y + 0.06, w: 3.3, h: 1.35, fontSize: 14 });
    });
    await insight(s, "Do not segment the tumour after treatment. Remember where it was, and measure what is left there.", "Design choice");
    s.addNotes("Most pipelines start by segmenting the tumour. We checked what that does after chemotherapy. The public MAMA-MIA segmenter, trained on untreated tumours, still finds tumour in 90 per cent of patients who have none left. The obvious fix is to train on post-treatment scans, so we did that, pre-registered, on 517 scans. It found tumour in 95 per cent. The reason is the label: the trial's own enhancing-volume measurement is positive in two thirds of complete responders. This finding shaped the design.");
  }

  // ----- 7. Architecture -----
  {
    const s = content("ANCHOR in one picture", "Approach", "Method");
    const sz = 1.85, iy = 1.5;
    const imgs = [[MRI0, "Before chemotherapy", "expert or automatic outline"], [MRI1, "Before surgery", "same breast, months later"], [MRI2, "Tumour bed", "outline carried forward + 5 mm"]];
    imgs.forEach(([f, h, b], i) => {
      const x = MX + i * 2.45;
      s.addImage({ path: f, x, y: iy, w: sz, h: sz, altText: h });
      txt(s, [{ text: h, options: { bold: true, breakLine: true } }, { text: b, options: { color: BODYC, fontSize: 12 } }],
        { x: x - 0.1, y: iy + sz + 0.08, w: sz + 0.2, h: 0.7, fontSize: 13, align: "center" });
    });
    arrow(s, MX + sz + 0.05, iy + sz / 2, 0.5, 0);
    txt(s, "register", { x: MX + sz, y: iy + sz / 2 - 0.32, w: 0.6, h: 0.25, fontSize: 10, color: MUTED, align: "center" });
    arrow(s, MX + 2.45 + sz + 0.05, iy + sz / 2, 0.5, 0);
    txt(s, "warp", { x: MX + 2.45 + sz, y: iy + sz / 2 - 0.32, w: 0.6, h: 0.25, fontSize: 10, color: MUTED, align: "center" });
    // two branches
    const bx = 8.15, bwid = W - MX - bx;
    const by1 = 1.4, by2 = 2.55, bh = 0.95;
    arrow(s, MX + 4.9 + sz + 0.05, iy + sz / 2, bx - (MX + 4.9 + sz) - 0.1, by1 + bh / 2 - (iy + sz / 2));
    arrow(s, MX + 4.9 + sz + 0.05, iy + sz / 2, bx - (MX + 4.9 + sz) - 0.1, by2 + bh / 2 - (iy + sz / 2));
    node(s, bx, by1, bwid, bh, "Tumour-bed features", "enhancement left in the bed, kinetics, subtype → logistic regression", { size: 14 });
    node(s, bx, by2, bwid, bh, "Siamese 3D CNN", "one ResNet-18 encodes both scans; the head sees the pre-surgery scan and the change", { size: 14 });
    arrow(s, bx + bwid / 2, by2 + bh + 0.03, 0, 0.27);
    node(s, bx, 3.8, bwid, 0.75, "Stacker: one score from 0 to 1", "", { fill: DARK, color: WHITE });
    // the tabular branch joins the stacker from the right
    const rx = bx + bwid + 0.12;
    s.addShape(pres.shapes.LINE, { x: bx + bwid, y: by1 + bh / 2, w: 0.12, h: 0, line: { color: MUTED, width: 2 } });
    s.addShape(pres.shapes.LINE, { x: rx, y: by1 + bh / 2, w: 0, h: 3.8 + 0.375 - by1 - bh / 2, line: { color: MUTED, width: 2 } });
    s.addShape(pres.shapes.LINE, { x: bx + bwid + 0.03, y: 3.8 + 0.375, w: 0.09, h: 0, flipH: true, line: { color: MUTED, width: 2, endArrowType: "triangle" } });
    // decision row
    const dy = 4.95, dh = 1.0;
    node(s, MX, dy, 6.8, dh, "Threshold by conformal risk control",
      "11th-lowest score of 114 calibration patients with residual cancer: λ = 0.476. Expected miss rate ≤ 10%.", { size: 14 });
    arrow(s, MX + 6.83, dy + dh / 2, bx - MX - 6.9, 0, INK);
    txt(s, "λ", { x: MX + 6.85, y: dy + dh / 2 - 0.33, w: 0.4, h: 0.28, fontSize: 13, bold: true, align: "center" });
    const half = (bwid - 0.2) / 2;
    node(s, bx, dy, half, dh, "score < λ", "cleared → biopsy", { fill: TEAL, color: WHITE, sub: PALE });
    node(s, bx + half + 0.2, dy, half, dh, "score ≥ λ", "surgery as planned", { fill: RED, color: WHITE, sub: "F6D5D1" });
    arrow(s, bx + bwid / 2, 3.8 + 0.75 + 0.03, 0, dy - 4.58 - 0.03, INK);
    await insight(s, "Frozen before the external tests: registration (ANTs SyN), 5 mm bed, 15 features, CNN weights, threshold.", "Protocol");
    s.addNotes("Here is the whole system. We register the pre-treatment scan to the pre-surgery scan and carry the tumour outline forward, widened by 5 millimetres: the tumour bed. Two models look at it. A logistic model uses the enhancement left inside the bed. A Siamese 3D CNN compares the two scans. A stacker combines them into one score. The threshold comes from conformal risk control on the calibration patients with residual cancer. Below it, the patient is cleared for a biopsy; above it, surgery as planned.");
  }

  // ----- 8. Two patients -----
  {
    const s = content("Two real patients, two decisions", "Approach", "Method, worked example");
    fit(s, SOL, MX + 0.4, 1.5, CW - 0.8, 5.25, { name: "Two patients: surgery and clear" });
    s.addNotes("Here are two real I-SPY 2 patients through the same steps. Top: enhancement persists inside the bed, the score is 0.81, the patient goes to surgery, and cancer was found. Bottom: the bed is empty, the score is 0.25, the patient would be cleared for a biopsy work-up, and at surgery there was indeed no cancer left.");
  }

  // ----- 9. CRC -----
  {
    const s = content("The lowest-scoring residual cancers set the threshold", "Approach", "Method, the guarantee");
    fit(s, CRC, MX, 1.5, CW, 3.4, { name: "Calibration scores and threshold" });
    const cols = [
      ["The rule", "Sort the 114 calibration patients with residual cancer by score. The threshold is the 11th lowest: k = ⌊α(n+1)⌋ = ⌊0.10 × 115⌋."],
      ["What it promises", "Conformal risk control: the expected miss rate for new patients is at most 10%, if they resemble the calibration patients."],
      ["What it does not", "The same rate inside every subgroup, or at a hospital whose patients differ. The results test both."],
    ];
    cols.forEach(([h, b], i) => {
      const cw = 3.85, x = MX + i * (cw + 0.29), y = 5.05;
      card(s, x, y, cw, 1.7, TINT);
      txt(s, h, { x: x + 0.22, y: y + 0.15, w: cw - 0.44, h: 0.35, fontSize: 16, bold: true, color: i === 2 ? RED : TEAL });
      txt(s, b, { x: x + 0.22, y: y + 0.55, w: cw - 0.44, h: 1.1, fontSize: 13 });
    });
    s.addNotes("This is how the threshold is chosen. Take the calibration patients who had residual cancer, 114 of them, and sort their scores. The threshold is the 11th lowest, so 10 of the 114 fall below it. Conformal risk control says that, on average, a new patient with residual cancer is cleared with probability at most 10 per cent, as long as new patients resemble the calibration patients. Only residual-cancer patients set the threshold, so it does not depend on how common complete response is. It is a promise on average, not inside each subgroup, and the results check exactly that.");
  }

  // ======================================================= RESULTS
  pres.addSection({ title: "Results" });
  // ----- 11. Q1 held-out -----
  {
    const s = content("5% of residual cancers missed on held-out patients", "Results", "Q1 · Is the miss rate controlled?");
    const st = [["5.2%", "of residual cancers missed (6 of 115); target 10%", TEAL], ["32%", "of cancer-free patients cleared (19 of 60)", TEAL],
      ["0.846", "AUROC on the 175 held-out patients", INK], ["0.76", "negative predictive value of the cleared group", INK]];
    st.forEach(([b, l, c], i) => stat(s, MX + (i % 2) * 3.0, 1.6 + Math.floor(i / 2) * 2.1, 2.75, b, l, c));
    s.addChart(pres.charts.BAR, [{ name: "Missed", labels: ["Usual (Youden) cut-off", "ANCHOR threshold"], values: [0.307, 0.088] }], {
      ...barCommon, x: 6.9, y: 1.5, w: 5.85, h: 3.95, chartColors: [RED, TEAL],
      title: "Residual cancers missed, same model, calibration set",
      dataLabelFormatCode: "0.0%", valAxisLabelFormatCode: "0%", valAxisMaxVal: 0.4, valAxisMinVal: 0,
      valGridLine: { color: "E3E7EB", size: 0.75 }, barGapWidthPct: 60, catAxisLabelFontSize: 14,
    });
    txt(s, "A Youden cut-off maximises sensitivity plus specificity and clears 75% of cancer-free patients, but misses almost a third of cancers (29% on the test set).",
      { x: 6.9, y: 5.5, w: 5.85, h: 0.6, fontSize: 12, color: MUTED });
    await insight(s, "The threshold, not the model, decides how many cancers are missed: same score, 3.5 times fewer misses.");
    s.addNotes("On the 175 held-out test patients the rule missed 6 of 115 residual cancers, 5.2 per cent, below the 10 per cent target, while clearing a third of the cancer-free patients. The chart shows why the threshold matters. With the same model, the usual Youden cut-off misses 31 per cent of cancers on the calibration set and 29 per cent on the test set. The CRC threshold missed 8.8 per cent on calibration.");
  }

  // ----- 12. Q2 external -----
  {
    const s = content("The miss rate held on two external cohorts", "Results", "Q2 · Does it hold elsewhere?");
    fit(s, EVID, MX, 1.5, 8.3, 4.6, { name: "Miss rate across evaluations", valign: "t" });
    const pts = [
      ["8 of 82", "residual cancers missed on I-SPY 1 (9.8%, 95% CI 4.3–18.3%), with 60% of cancer-free patients cleared", TEAL],
      ["0 of 41", "missed on NACT-Pilot (only 5 pCR, so no yield estimate); 2 of 41 with automatic outlines", TEAL],
      ["22–23%", "missed by models using a site-specific background-enhancement feature", RED],
    ];
    pts.forEach(([b, l, c], i) => {
      const y = 1.5 + i * 1.55;
      txt(s, b, { x: 9.2, y, w: 3.55, h: 0.6, fontFace: HEAD, fontSize: 30, bold: true, color: c });
      txt(s, l, { x: 9.2, y: y + 0.6, w: 3.55, h: 0.9, fontSize: 13 });
    });
    await insight(s, "Transfer came from choosing transportable features: models with a site-dependent feature broke on I-SPY 1.");
    s.addNotes("Both external tests were pre-registered and run once. On I-SPY 1, ANCHOR missed 8 of 82 residual cancers, 9.8 per cent, right at the target, with a wide confidence interval up to 18 per cent. On NACT-Pilot it missed none of 41, and 2 of 41 when the expert outline was replaced by an automatic one. Re-splitting I-SPY 2 two hundred times gives a mean miss rate equal to the target, as the theory predicts. In orange: the Youden cut-off, and a model that used a background-enhancement feature whose definition depends on the site; that one broke on I-SPY 1, which is why it was excluded before the test.");
  }

  // ----- 13. Q3 radiologist -----
  {
    const s = content("ANCHOR and the radiologist miss different cancers", "Results", "Q3 · Versus the radiologist");
    const labels = ["Radiologist: no residual tumour on MRI", "ANCHOR, threshold matched to that yield", "Both must agree"];
    s.addChart(pres.charts.BAR, [{ name: "Missed", labels, values: [6, 6, 2] }], {
      ...barCommon, x: MX, y: 1.45, w: 6.6, h: 3.3, chartColors: [RED], title: "Residual cancers missed (of 82)", barGapWidthPct: 50,
      valAxisMinVal: 0, valAxisMaxVal: 8, dataLabelFormatCode: "0", valAxisLabelFormatCode: "0", valGridLine: { color: "E3E7EB", size: 0.75 },
    });
    s.addChart(pres.charts.BAR, [{ name: "Cleared", labels, values: [0.45, 0.45, 0.31] }], {
      ...barCommon, x: 7.3, y: 1.45, w: 5.45, h: 3.3, chartColors: [TEAL], title: "Cancer-free patients cleared", barGapWidthPct: 50,
      valAxisMinVal: 0, valAxisMaxVal: 0.6, dataLabelFormatCode: "0%", valAxisLabelFormatCode: "0%", catAxisHidden: true,
      valGridLine: { color: "E3E7EB", size: 0.75 },
    });
    const notes = [
      ["NPV 0.82", "when both agree, against 0.68 for either alone. Its miss rate can never exceed ANCHOR's."],
      ["0.76 vs 0.64", "AUROC at 12 weeks: automated volume change against the radiologist's diameter change."],
    ];
    notes.forEach(([b, l], i) => {
      const x = MX + i * 6.15, y = 4.9;
      card(s, x, y, 5.95, 1.15, TINT);
      txt(s, b, { x: x + 0.25, y, w: 2.2, h: 1.15, fontFace: HEAD, fontSize: 24, bold: true, color: TEAL, valign: "middle" });
      txt(s, l, { x: x + 2.5, y, w: 3.25, h: 1.15, fontSize: 13, valign: "middle" });
    });
    await insight(s, "ANCHOR is most useful as a second reader, not a replacement: the two make different mistakes.");
    s.addNotes("I-SPY 1 records the radiologist's tumour diameter, so we could compare with current practice. This is descriptive, after the one-shot test. A radiologic complete response missed 6 of 82 and cleared 45 per cent. ANCHOR, with its threshold set to the same yield, did exactly the same, automatically and with a threshold from another cohort. But they miss different patients: requiring both to agree missed only 2 of 82, with a negative predictive value of 0.82. So ANCHOR is best seen as a second reader.");
  }

  // ----- 14. Q4a: against baselines and published methods -----
  {
    const s = content("Higher AUROC did not mean more patients cleared", "Results", "Q4 · Against baselines and published methods");
    // reports/tier1_baselines.md, tier2_rule_out.md, h4_t3_segmenter.md, x6_deep_variants.md (calibration split, CRC at 10%)
    const rows = [
      ["Clinical variables", 0.704, 0.32], ["FTV, pre-surgery (Hylton 2012)", 0.662, 0.23], ["Multi-feature (Li 2020)", 0.734, 0.29],
      ["Radiomics, L1 (Braman 2017)", 0.730, 0.31], ["nnU-Net volumes (MAMA-MIA)", 0.708, 0.25], ["nnU-Net, post-NAC label", 0.595, 0.12],
      ["Siamese 3D CNN", 0.708, 0.19], ["Siamese CNN, MedicalNet init.", 0.709, 0.10], ["ANCHOR-tab (ours)", 0.774, 0.34], ["ANCHOR (ours)", 0.786, 0.33],
    ];
    const labels = rows.map((r) => r[0]), ours = rows.map((r) => r[0].includes("ours"));
    s.addChart(pres.charts.BAR, [{ name: "AUROC", labels, values: rows.map((r) => r[1]) }], {
      ...barCommon, x: MX, y: 1.4, w: 6.35, h: 4.7, chartColors: ours.map((o) => (o ? INK : "A7AFB8")), title: "AUROC (calibration set)",
      barGapWidthPct: 40, valAxisMinVal: 0.5, valAxisMaxVal: 0.85, dataLabelFormatCode: "0.000", valAxisLabelFormatCode: "0.00",
      valGridLine: { color: "E3E7EB", size: 0.75 }, catAxisLabelFontSize: 12, dataLabelFontSize: 11,
    });
    s.addChart(pres.charts.BAR, [{ name: "Yield", labels, values: rows.map((r) => r[2]) }], {
      ...barCommon, x: 6.95, y: 1.4, w: 5.8, h: 4.7, chartColors: ours.map((o) => (o ? TEAL : "A9CFC9")),
      title: "pCR patients cleared at a 10% miss rate", barGapWidthPct: 40, valAxisMinVal: 0, valAxisMaxVal: 0.45,
      dataLabelFormatCode: "0%", valAxisLabelFormatCode: "0%", catAxisHidden: true, valGridLine: { color: "E3E7EB", size: 0.75 }, dataLabelFontSize: 11,
    });
    await insight(s, "Best AUROC, but yield is set by the lowest-scoring cancers, so the gain over baselines is small.");
    s.addNotes("Here ANCHOR is compared with re-implementations of the published approaches, all thresholded the same way at a 10 per cent miss rate on the calibration set: clinical variables, functional tumour volume as in Hylton, the multi-feature model of Li and colleagues, L1 radiomics, nnU-Net segmentation volumes from MAMA-MIA, an nnU-Net retrained on post-treatment scans, and our Siamese CNN with and without MedicalNet pretraining. ANCHOR has the highest AUROC, 0.786, and on the held-out test set 0.846 against 0.784 for the published multi-feature model. But the yield barely moves: the threshold is set by the lowest-scoring residual cancers, and a model can separate the groups better on average without changing that tail. Segmentation-based models are the weakest.");
  }


  // ----- 15. Q4b subgroups -----
  {
    const s = content("Protection is uneven across subgroups", "Results", "Q4 · Where does it fall short?");
    // reports/y1_fairness.md: frozen ANCHOR, one pooled threshold, 200 re-splits of I-SPY 2 cal + test
    const groups = [
      ["Receptor subtype", ["HR+/HER2−", "HR+/HER2+", "Triple-negative", "HR−/HER2+ *"], [0.017, 0.115, 0.172, 0.353]],
      ["Scanner vendor", ["GE", "Siemens", "Philips"], [0.061, 0.148, 0.155]],
      ["Age", ["Under 40", "40–49", "50–59", "60 and over"], [0.066, 0.111, 0.057, 0.195]],
    ];
    const gw = 3.85, gg = 0.29;
    groups.forEach(([title, labels, values], i) => {
      s.addChart(pres.charts.BAR, [{ name: title, labels, values }], {
        ...barCommon, x: MX + i * (gw + gg), y: 1.4, w: gw, h: 3.2, title, chartColors: values.map((v) => (v > 0.1 ? RED : TEAL)),
        dataLabelFormatCode: "0%", valAxisLabelFormatCode: "0%", valAxisMinVal: 0, valAxisMaxVal: 0.45, valAxisMajorUnit: 0.1,
        valGridLine: { color: "E3E7EB", size: 0.75 }, barGapWidthPct: 45,
      });
    });
    txt(s, [
      { text: "Residual cancers missed per group, one pooled threshold (200 re-splits of I-SPY 2). " },
      { text: "Red: above the 10% target. ", options: { color: RED, bold: true } },
      { text: "* only 10 residual cancers." },
    ], { x: MX, y: 4.65, w: CW, h: 0.3, fontSize: 12, color: MUTED });
    const pts = [
      ["Misses cluster in TN and HER2+", "The subtypes where pCR is common, so where a rule-out would help most."],
      ["Fixing it costs yield", "Per-subtype thresholds restore control but clear only 14% of cancer-free patients."],
      ["Small groups, wide intervals", "A precise subgroup estimate needs about 62 residual cancers in that group."],
    ];
    pts.forEach(([h, b], i) => {
      const x = MX + i * (gw + gg), y = 5.05;
      card(s, x, y, gw, 1.02, TINT);
      txt(s, h, { x: x + 0.2, y: y + 0.1, w: gw - 0.4, h: 0.32, fontSize: 14, bold: true, color: i === 0 ? RED : INK });
      txt(s, b, { x: x + 0.2, y: y + 0.44, w: gw - 0.4, h: 0.55, fontSize: 12 });
    });
    await insight(s, "The 10% is an average. A new site should also monitor the miss rate by subtype and scanner.");
    s.addNotes("The 10 per cent is an average over patients, and it is not spread evenly. Misses concentrate in triple-negative and HER2-positive, hormone-receptor-negative disease, which is exactly where complete response is common. Siemens and Philips scanners and women over 60 are also above target. Separate thresholds per subgroup fix the miss rate but clear very few patients at these sample sizes, and the intervals are wide.");
  }

  // ----- 16. Interpretability -----
  {
    const s = content("The CNN's score depends on the tumour bed", "Results", "Q4 · Can we trust the CNN?");
    fit(s, OCC, MX, 1.45, CW, 3.45, { name: "Occlusion and Grad-CAM" });
    const st = [["34%", "of the importance lies in the tumour bed, which is 2.8% of the volume", TEAL],
      ["60 of 60", "patients: deleting the top-ranked regions lowered the risk more than deleting random ones", TEAL],
      ["Withdrawn", "Grad-CAM agreed poorly with occlusion and points away from the bed here", RED]];
    st.forEach(([b, l, c], i) => {
      const x = MX + i * 4.15;
      txt(s, b, { x, y: 4.98, w: 3.8, h: 0.55, fontFace: HEAD, fontSize: 26, bold: true, color: c });
      txt(s, l, { x, y: 5.5, w: 3.8, h: 0.65, fontSize: 13 });
    });
    await insight(s, "Check an explanation before showing it: the standard method (Grad-CAM) pointed the wrong way.");
    s.addNotes("To see what the CNN uses, we blanked regions of the input and measured the drop in predicted risk. The score depends on the tumour bed: it is under 3 per cent of the volume but carries a third of the importance, and for this patient the most important region is the residual enhancement. A deletion test on 60 patients confirmed the maps are faithful to the network. Grad-CAM, the usual method, disagreed and pointed away from the bed, so we withdrew it.");
  }

  // ----- 17. What did not help -----
  {
    const s = content("Bigger image models did not clear more patients", "Results", "Q4 · Why is the yield bounded?");
    const neg = [
      ["Decision-focused training", "no robust gain"], ["Subtype-specific models", "trade misses between subtypes"],
      ["MedicalNet pretraining", "AUROC 0.784 vs 0.786"], ["Four-visit CNN", "I-SPY 1 AUROC 0.64"],
      ["Trajectory features (v2)", "+0.6 points over 200 re-splits"], ["Diffusion MRI (ADC)", "no overall gain"],
      ["Intensity harmonisation", "fixes one cohort, harms another"], ["Post-treatment segmenter", "12% yield vs 33%"],
    ];
    const cw = 3.6, ch = 0.92;
    neg.forEach(([h, b], i) => {
      const x = MX + (i % 2) * (cw + 0.25), y = 1.45 + Math.floor(i / 2) * (ch + 0.17);
      card(s, x, y, cw, ch, TINT);
      txt(s, h, { x: x + 0.2, y: y + 0.11, w: cw - 0.4, h: 0.35, fontSize: 14, bold: true });
      txt(s, b, { x: x + 0.2, y: y + 0.48, w: cw - 0.4, h: 0.35, fontSize: 13, color: BODYC });
    });
    const rx = 8.45;
    txt(s, "6 of 14", { x: rx, y: 1.45, w: 4.3, h: 0.8, fontFace: HEAD, fontSize: 44, bold: true, color: RED });
    txt(s, "missed cancers showed no enhancing tissue at all on the pre-surgery scan. No model of that scan can find them.",
      { x: rx, y: 2.25, w: 4.3, h: 1.0, fontSize: 14 });
    txt(s, "23–52%", { x: rx, y: 3.5, w: 4.3, h: 0.8, fontFace: HEAD, fontSize: 44, bold: true, color: AMBER });
    txt(s, "yield of one fixed model across 200 re-splits of I-SPY 2. A single 175-patient test set cannot rank models by yield.",
      { x: rx, y: 4.3, w: 4.3, h: 1.0, fontSize: 14 });
    await insight(s, "The limit is what the scan shows, not model size. Extra information, such as a biopsy, will help more.");
    s.addNotes("We tried many ways to clear more patients, and none worked robustly. ANCHOR v2 with trajectory features looked 10 points better on the test split, but over 200 re-splits the gain was 0.6 points: it was split luck. The yield of a single fixed model varies from 23 to 52 per cent depending on the split. The deeper reason is that 6 of the 14 missed cancers had no enhancing tissue on the scan. More information, such as a biopsy, will help more than a bigger image model.");
  }

  // ======================================================= IMPACT AND DEPLOYMENT
  pres.addSection({ title: "Impact and deployment" });
  // ----- 18. Impact -----
  {
    const s = content("Per 100 patients: 10–15 surgeries avoided, 2–4% missed", "Impact and deployment", "Impact");
    const boxes = [["100", "patients finish chemotherapy", INK], ["13–21", "cleared by ANCHOR and offered an image-guided biopsy", TEAL],
      ["10–15", "surgeries avoided when the biopsy is also negative", TEAL]];
    boxes.forEach(([b, l, c], i) => {
      const x = MX + i * 4.15, y = 1.55, bw = 3.6;
      card(s, x, y, bw, 2.2, TINT);
      txt(s, b, { x: x + 0.3, y: y + 0.22, w: bw - 0.6, h: 1.0, fontFace: HEAD, fontSize: 48, bold: true, color: c });
      txt(s, l, { x: x + 0.3, y: y + 1.25, w: bw - 0.6, h: 0.8, fontSize: 15 });
      if (i < 2) arrow(s, x + bw + 0.08, y + 1.1, 0.4, 0);
    });
    const cmp = [["2–4%", "pathway miss rate: ANCHOR triage, then a core biopsy that finds 50% of residual cancers", TEAL],
      ["50%", "miss rate if the same biopsy were offered to everyone instead", RED]];
    cmp.forEach(([b, l, c], i) => {
      const x = MX + i * 6.15, y = 4.05;
      txt(s, b, { x, y, w: 1.9, h: 0.8, fontFace: HEAD, fontSize: 36, bold: true, color: c });
      txt(s, l, { x: x + 2.0, y: y + 0.08, w: 3.9, h: 0.9, fontSize: 14 });
    });
    txt(s, "Modelled per 100 patients; assumes biopsy errors are independent of MRI errors, which is optimistic. 6 of the 8 cancers cleared on I-SPY 1 were RCB II–III, so the biopsy step is not optional.",
      { x: MX, y: 5.2, w: CW, h: 0.65, fontSize: 13, color: MUTED });
    await insight(s, "ANCHOR's value is triage: it picks who gets a biopsy, and the pathway as a whole keeps misses low.", "Impact");
    s.addNotes("This is the impact, modelled per 100 patients. ANCHOR clears 13 to 21 for an image-guided biopsy, and 10 to 15 avoid surgery when the biopsy is also negative. Combined with a core biopsy that finds only half of residual cancers, the whole pathway misses 2 to 4 per cent, compared with 50 per cent if that biopsy were used on everyone. The cancers ANCHOR does miss are mostly substantial, so the biopsy step is not optional.");
  }

  // ----- 19. What the clinician sees -----
  {
    const s = content("What the clinician sees", "Impact and deployment", "Deployment, the tool");
    fit(s, DEMO, MX, 1.45, 7.7, 4.6, { align: "l", name: "Demo application" });
    txt(s, "Demo on nine saved patients; the decision is computed live. " + (DEMO_URL || "Run: python app/anchor_demo.py"),
      { x: MX, y: 5.98, w: 7.7, h: 0.25, fontSize: 11, color: MUTED });
    const pts = [
      ["FaTrafficLight", "Three answers, not a probability", "Clear, defer, or surgery. The score is under-confident, so it is shown as a band."],
      ["FaShieldAlt", "Safety checks come first", "Failed registration or impossible inputs defer the patient (1.4% of I-SPY 2 patients)."],
      ["FaEye", "It shows why", "Tumour bed, enhancement left inside it, and where the CNN looked."],
    ];
    for (let i = 0; i < pts.length; i++) {
      const y = 1.5 + i * 1.5;
      await iconCircle(s, pts[i][0], 8.6, y, 0.55);
      txt(s, pts[i][1], { x: 9.3, y: y - 0.02, w: 3.45, h: 0.4, fontSize: 15, bold: true });
      txt(s, pts[i][2], { x: 9.3, y: y + 0.4, w: 3.45, h: 0.95, fontSize: 13, color: BODYC });
    }
    await insight(s, "Here the score alone (0.28) would have cleared a residual cancer; the registration check deferred it instead.", "Example");
    s.addNotes("This is the demo application a radiologist would see. It gives one of three answers: clear, defer, or surgery, not a raw probability, because the score is under-confident. Safety checks run first. In this case the two scans did not register, so the tumour bed may be in the wrong place. The score alone, 0.28, would have cleared this patient, who did have residual cancer. The registration check deferred the patient to standard work-up instead.");
  }

  // ----- 20. Deployment playbook -----
  {
    const s = content("Adopting ANCHOR at a new hospital", "Impact and deployment", "Deployment, the protocol");
    const phases = [
      ["FaUsers", "Before the first patient", "Weight the threshold by the local subtype and age mix. No outcomes needed."],
      ["FaDrawPolygon", "First cases", "Automatic tumour outline; spot-check it. Miss rate stayed within target."],
      ["FaExclamationTriangle", "Every patient", "Defer failed registrations. Removed 2 of 8 I-SPY 1 misses."],
      ["FaSyncAlt", "After about 30 patients", "Re-set the threshold on local patients with pathology."],
      ["FaChartLine", "Always", "Monitor the miss rate; alarm after a median 66–75 patients if it drifts."],
    ];
    const sw = 2.3, gap = (CW - 5 * sw) / 4, ly = 1.82;
    s.addShape(pres.shapes.LINE, { x: MX + sw / 2, y: ly, w: CW - sw, h: 0, line: { color: PALE, width: 3 } });
    for (let i = 0; i < phases.length; i++) {
      const [ic, h, b] = phases[i];
      const x = MX + i * (sw + gap);
      await iconCircle(s, ic, x + sw / 2 - 0.36, ly - 0.36, 0.72);
      txt(s, h, { x, y: 2.3, w: sw, h: 0.35, fontSize: 15, bold: true, align: "center", color: TEAL });
      txt(s, b, { x, y: 2.68, w: sw, h: 0.95, fontSize: 12, color: BODYC, align: "center" });
    }
    fit(s, RECERT, MX, 3.75, 4.3, 2.4, { align: "l", name: "Recertification" });
    txt(s, "Re-setting the threshold, tested on I-SPY 1", { x: 5.3, y: 3.8, w: 7.4, h: 0.4, fontSize: 17, bold: true });
    txt(s, [
      { text: "A model whose I-SPY 2 threshold broke externally missed 22% of cancers.", options: { bullet: true, breakLine: true } },
      { text: "Re-set on 30 labelled local patients, it missed 8%, while still clearing about a third of cancer-free patients.", options: { bullet: true, breakLine: true } },
      { text: "The monitor can be checked after every patient without inflating false alarms (2% for ANCHOR, against 22% for naive repeated testing).", options: { bullet: true } },
    ], { x: 5.3, y: 4.25, w: 7.4, h: 1.9, fontSize: 14, paraSpaceAfter: 6 });
    await insight(s, "At MNJ, about 80–90 patients (62 with residual cancer) give a 20% upper bound on the local miss rate.", "For MNJ");
    s.addNotes("A new hospital, such as MNJ, has different patients and scanners. Each of these steps was tested. Before any outcome is known, re-weight the threshold by the hospital's subtype and age mix. The expert outline can be replaced by an automatic one with the same results. Defer patients whose registration fails. Once about 30 patients have pathology, re-set the threshold locally: the chart shows a broken model repaired this way. And monitor the miss rate continuously with a test that can be checked after every patient without raising false alarms.");
  }

  // ----- 21. Limitations -----
  {
    const s = content("What this work does not show", "Impact and deployment", "Limitations");
    card(s, MX, 1.5, 4.3, 5.25, DARK);
    txt(s, "1 in 3", { x: MX + 0.35, y: 2.3, w: 3.6, h: 1.0, fontFace: HEAD, fontSize: 52, bold: true, color: WHITE });
    txt(s, "cleared patients still has some residual disease (NPV ≈ 0.7). ANCHOR is a triage to biopsy, not a replacement for surgery.",
      { x: MX + 0.35, y: 3.45, w: 3.6, h: 2.2, fontSize: 18, color: PALE });
    const lim = [
      ["FaGlobeAmericas", "Narrow external evidence", "Both external cohorts come from the same US trial network. Transfer across health systems is untested."],
      ["FaHospital", "No Indian data yet", "No MNJ patients; the mix correction for an Indian population is simulated from published subtype rates."],
      ["FaLayerGroup", "Small subgroups", "Subgroup miss rates are imprecise; pCR also includes lymph nodes, which a breast region cannot see."],
      ["FaUserMd", "No clinical study", "Retrospective trial data only. No reader study, usability test, scan–rescan study or prospective validation."],
    ];
    for (let i = 0; i < lim.length; i++) {
      const [ic, h, b] = lim[i];
      const y = 1.5 + i * 1.32;
      await iconCircle(s, ic, 5.35, y + 0.05, 0.6);
      txt(s, h, { x: 6.2, y, w: 6.5, h: 0.38, fontSize: 17, bold: true });
      txt(s, b, { x: 6.2, y: y + 0.4, w: 6.5, h: 0.85, fontSize: 14, color: BODYC });
    }
    s.addNotes("The main limit is clinical: about one in three cleared patients still has some residual disease, so ANCHOR cannot by itself justify skipping surgery. The external evidence is narrow, both cohorts are from the I-SPY network in the US, and we have no Indian data yet. Subgroups are small. And all of this is retrospective; no clinician has used the tool.");
  }

  // ----- Closing -----
  {
    const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Impact and deployment" });
    txt(s, "Thank you", { x: MX + 0.1, y: 1.3, w: 6.2, h: 1.1, fontFace: HEAD, fontSize: 54, bold: true, color: WHITE });
    txt(s, "Questions?", { x: MX + 0.1, y: 2.45, w: 6.2, h: 0.7, fontSize: 28, color: PALE });
    const links = [["FaPlayCircle", DEMO_URL ? "Live demo" : "Demo", DEMO_TEXT], ["FaGithub", "Code, reports, pre-registrations", "github.com/the-ronnie/anchor-breast-mri"],
      ["FaFilePdf", "Paper (MICCAI format)", "paper/ANCHOR_paper_MICCAI.pdf in the repository"]];
    for (let i = 0; i < links.length; i++) {
      const y = 3.75 + i * 0.95;
      await iconCircle(s, links[i][0], MX + 0.1, y, 0.6, "2A6B62");
      txt(s, [{ text: links[i][1], options: { bold: true, color: WHITE, breakLine: true } }, { text: links[i][2], options: { color: PALE, fontSize: 14 } }],
        { x: MX + 0.9, y: y - 0.05, w: 5.8, h: 0.75, fontSize: 16 });
    }
    const nx = 7.35;
    card(s, nx, 1.3, W - MX - nx, 4.9, "174C45");
    txt(s, "Next steps with MNJ", { x: nx + 0.35, y: 1.55, w: 4.7, h: 0.5, fontFace: HEAD, fontSize: 22, bold: true, color: WHITE });
    txt(s, [
      { text: "De-identification tool built and tested, so MNJ can share scans without identifiers", options: { bullet: true, breakLine: true } },
      { text: "Validation protocol: weight by local mix, re-set after about 30 patients, monitor continuously", options: { bullet: true, breakLine: true } },
      { text: "About 62 residual cancers (80–90 patients) give an upper bound of 20% on the local miss rate", options: { bullet: true, breakLine: true } },
      { text: "Patient data only after ethics approval", options: { bullet: true } },
    ], { x: nx + 0.35, y: 2.2, w: 4.75, h: 3.8, fontSize: 15, color: PALE, paraSpaceAfter: 12 });
    s.addNotes("Thank you. The demo runs from the repository, and the code, every report and every pre-registration are on GitHub. The next step is a local validation at MNJ: we have built a de-identification tool so the hospital can share scans safely, and written a validation protocol; patient data will only come after ethics approval. The backup slides after this one cover the method details, the full tables and reproducibility, if questions go there.");
  }

  // ======================================================= APPENDIX (backup slides for questions)
  pres.addSection({ title: "Appendix" });
  {
    const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Appendix" });
    txt(s, "APPENDIX", { x: MX + 0.1, y: 0.6, w: 6, h: 0.3, fontSize: 13, bold: true, color: PALE, charSpacing: 2 });
    txt(s, "Backup slides for questions", { x: MX + 0.1, y: 0.95, w: 11, h: 0.8, fontFace: HEAD, fontSize: 36, bold: true, color: WHITE });
    const items = ["A1  How the threshold is set and what it guarantees", "A2  Implementation details", "A3  The rule as a diagnostic test",
      "A4  Ablation study", "A5  Robustness to shifts", "A6  The four-visit study", "A7  Cohort flow", "A8  Trustworthiness (FUTURE-AI)",
      "A9  Reproducibility and data governance"];
    items.forEach((t, i) => {
      const x = MX + 0.1 + Math.floor(i / 5) * 6.1, y = 2.2 + (i % 5) * 0.85;
      txt(s, t, { x, y, w: 5.9, h: 0.6, fontSize: 18, color: i % 2 ? PALE : WHITE, valign: "middle" });
    });
    s.addNotes("Backup slides, shown only if a question needs them.");
  }

  // ----- A1. CRC -----
  {
    const s = content("How the threshold is set, and what it guarantees", "Appendix", "A1 · Conformal risk control");
    card(s, MX, 1.5, CW, 1.55, DARK);
    txt(s, [
      { text: "λ̂ = k-th lowest score among the n₁ calibration patients with residual cancer,  k = ⌊α (n₁ + 1)⌋", options: { bold: true, color: WHITE, breakLine: true } },
      { text: "If a new patient with residual cancer is exchangeable with them:  E[ FNR ] ≤ α.   I-SPY 2: n₁ = 114, k = 11, λ̂ = 0.476.", options: { color: PALE } },
    ], { x: MX + 0.35, y: 1.5, w: CW - 0.7, h: 1.55, fontSize: 18, valign: "middle", paraSpaceAfter: 8 });
    const v = [
      ["High-probability version", "Neyman–Pearson umbrella: largest k with Binom(n₁, α).cdf(k − 1) ≤ δ, so P(FNR > α) ≤ δ."],
      ["Per-group (Mondrian)", "Same rule inside each subtype or vendor. Restores control, but clears only 14% of pCR patients."],
      ["Mix-weighted", "Re-weight calibration positives by the hospital's subtype or age mix, known before any outcome."],
      ["Anytime-valid monitor", "Mixture likelihood-ratio e-process; alarm at E ≥ 1/δ keeps false alarms ≤ δ at every look."],
    ];
    v.forEach(([h, b], i) => {
      const x = MX + (i % 2) * 6.15, y = 3.35 + Math.floor(i / 2) * 1.6;
      card(s, x, y, 5.95, 1.4, TINT);
      txt(s, h, { x: x + 0.25, y: y + 0.15, w: 5.45, h: 0.4, fontSize: 16, bold: true, color: TEAL });
      txt(s, b, { x: x + 0.25, y: y + 0.58, w: 5.45, h: 0.75, fontSize: 14 });
    });
    s.addNotes("The rule: sort the calibration patients with residual cancer by score and take the k-th lowest. Conformal risk control guarantees that the expected miss rate on a new exchangeable patient is at most alpha. The guarantee is in expectation; the Neyman-Pearson version bounds the probability that the realised miss rate exceeds alpha. Per-group thresholds, mix weighting and the e-process monitor handle subgroups and new hospitals.");
  }

  // ----- A2. Implementation -----
  {
    const s = content("Implementation details", "Appendix", "A2 · Implementation");
    table(s, [
      ["Component", "Setting"],
      ["Registration", "ANTsPy: rigid → affine → SyN, on the early post-contrast phase; QC = Dice of warped vs pre-surgery VOI"],
      ["Tumour bed", "Expert (or nnU-Net) pre-treatment mask warped to the pre-surgery scan, dilated by 5 mm"],
      ["Tabular branch", "L2 logistic regression on 15 features + subtype; median imputation; penalty by 4-fold CV log loss"],
      ["Siamese CNN", "Shared 3D ResNet-18 (MONAI); 96³ crops at 1 mm; 3 DCE phases + bed mask per visit; head on [f₃, f₃ − f₀]"],
      ["Training", "AdamW, lr 3·10⁻⁴, weight decay 10⁻⁴, cosine, 40 epochs, batch 8, class-weighted BCE, mixed precision"],
      ["Inference", "5 seeds × left–right flip; stacker on out-of-fold logits (weights 0.87 / 0.27)"],
      ["Hardware, time", "NVIDIA RTX 2080 Ti 11 GB (IIIT Ada cluster); about 1 minute per patient with an automatic outline"],
      ["Protocol", "Frozen at a git tag before external tests; 7 pre-registrations; 65 logged looks at held-out outcomes"],
    ], { colW: [2.4, CW - 2.4], fontSize: 14, rowH: 0.56 });
    s.addNotes("The implementation details, for questions about reproducibility. Everything runs on a single 11 GB GPU, and the whole pipeline takes about a minute per patient with an automatic outline.");
  }

  // ----- A3. Diagnostic test -----
  {
    const s = content("The frozen rule as a diagnostic test", "Appendix", "A3 · Sensitivity, specificity, NPV");
    table(s, [
      ["Cohort", "Residual / pCR", "Sensitivity (95% CI)", "Specificity (95% CI)", "NPV (95% CI)", "PPV"],
      ["I-SPY 2 calibration", "114 / 59", "91.2% (84.5–95.7)", "32.2% (20.6–45.6)", "0.66 (0.46–0.82)", "0.72"],
      ["I-SPY 2 held-out test", "115 / 60", "94.8% (89.0–98.1)", "31.7% (20.3–45.0)", "0.76 (0.55–0.91)", "0.73"],
      ["I-SPY 1 (external)", "82 / 30", "90.2% (81.7–95.7)", "60.0% (40.6–77.3)", "0.69 (0.48–0.86)", "0.86"],
      ["NACT-Pilot (external)", "41 / 5", "100% (91.4–100)", "20.0% (0.5–71.6)", "1.00 (0.03–1.00)", "0.91"],
    ], { colW: [2.6, 1.6, 2.25, 2.25, 2.1, 1.33], fontSize: 15, rowH: 0.58 });
    txt(s, "Positive = residual disease; cleared = test-negative. Sensitivity = 1 − FNR; specificity = yield. NACT-Pilot has only 5 pCR patients, so its specificity and NPV are not interpretable. A Youden cut-off on the test split reaches 81.7% specificity but only 71.3% sensitivity (33 of 115 cancers missed).",
      { x: MX, y: 4.6, w: CW, h: 1.0, fontSize: 14, color: BODYC });
    s.addNotes("Read as a diagnostic test with residual disease as positive: sensitivity is one minus the miss rate, specificity is the yield. The NPV of about 0.7 is why ANCHOR is a triage to biopsy and not a replacement for surgery.");
  }

  // ----- A4. Ablation -----
  {
    const s = content("Ablation: one component changed at a time", "Appendix", "A4 · Ablation study");
    table(s, [
      ["Component", "Variant", "Cal AUROC", "Cal FNR", "Cal yield", "I-SPY 1 missed", "I-SPY 1 yield"],
      ["–", "ANCHOR (default)", "0.786", "0.097", "33%", "8/82", "60%"],
      ["Threshold", "Youden cut-off", "0.786", "0.307", "75%", "–", "–"],
      ["Outline", "automatic (nnU-Net)", "0.792", "0.097", "32%", "8/82", "60%"],
      ["Protocol", "no late phase", "0.781", "0.097", "34%", "8/82", "47%"],
      ["CNN init.", "MedicalNet", "0.784", "0.099", "33%", "10/82", "63%"],
      ["Branch", "tabular only", "0.774", "0.098", "34%", "10/82", "70%"],
      ["Branch", "tabular + BPE proxy", "0.774", "0.099", "36%", "18/82", "70%"],
      ["Branch", "CNN only", "0.708", "0.094", "19%", "5/82", "13%"],
      ["Bed margin", "0 mm / 10 mm", "0.769 / 0.756", "0.098", "35% / 31%", "10/82 / 11/82", "63% / 70%"],
    ], { colW: [1.7, 2.6, 1.6, 1.3, 1.5, 1.8, 1.63], fontSize: 14, rowH: 0.47 });
    s.addNotes("Changing one component at a time. The threshold matters most. The automatic outline, dropping the late phase, MedicalNet initialisation and the bed margin barely matter. Adding the site-dependent background-enhancement features changes nothing on calibration data but doubles the external miss rate.");
  }

  // ----- A5. Robustness -----
  {
    const s = content("Robustness to shifts a new hospital would bring", "Appendix", "A5 · Robustness");
    table(s, [
      ["Shift", "Result (FNR at α = 0.10)"],
      ["Acquisition (13 synthetic shifts)", "Noise, blur, resolution, enhancement, late-phase timing, bias field: fused FNR ≤ 0.096"],
      ["Late-phase kinetics + 0.2", "Tabular I-SPY 1 FNR 12.2% → 25.6%; recertification with 30 patients restored 8%"],
      ["Subtype mix (more TN / HER2+)", "Pooled FNR 0.11–0.12; mix-weighted CRC restores ≤ 0.10 for ≤ 4 points of yield, also for an Indian mix"],
      ["Age ≥ 60", "0.20 (fused); smaller residual tumours and lower BPE; age-mix weighting gives 0.093–0.095"],
      ["Scanner vendor", "GE 0.05–0.06; Siemens and Philips 0.14–0.17, also with a vendor held out"],
      ["Treatment arm", "HER2-targeted arms 0.16 (through HER2 status); immunotherapy arm 0 of 33"],
      ["Registration failure", "Deferring Dice < 0.1 removes 2 of 8 I-SPY 1 misses, at the cost of one pCR patient"],
    ], { colW: [3.4, CW - 3.4], fontSize: 14, rowH: 0.6 });
    s.addNotes("These are the shifts a new hospital would bring. Image-level acquisition changes do not break the guarantee. Late-phase kinetic timing is the main weakness, and local recertification repairs it. The patient mix matters, and mix weighting handles it before any outcome is known.");
  }

  // ----- A6. Four visits -----
  {
    const s = content("The four-visit study", "Appendix", "A6 · Longitudinal MRI");
    fit(s, TRAJ, MX, 1.45, 7.4, 4.75, { align: "l", name: "FTV trajectories" });
    const pts = [["40× vs 17×", "median fall in tumour volume, pCR vs residual; the groups separate at 3 weeks in every subtype", TEAL],
      ["10%", "of pCR patients cleared already at 12 weeks by a staged rule, total FNR 0.096 over 200 re-splits", TEAL],
      ["+0.6 points", "of yield from 7 trajectory features (ANCHOR v2) over 200 re-splits: not worth the complexity", AMBER]];
    pts.forEach(([b, l, c], i) => {
      const y = 1.5 + i * 1.55;
      txt(s, b, { x: 8.4, y, w: 4.35, h: 0.6, fontFace: HEAD, fontSize: 28, bold: true, color: c });
      txt(s, l, { x: 8.4, y: y + 0.6, w: 4.35, h: 0.85, fontSize: 13 });
    });
    s.addNotes("I-SPY 2 has four MRI visits. Tumour volume falls far more in complete responders, and the groups separate already at three weeks. A staged rule can clear some patients at 12 weeks without raising the total miss rate. But adding trajectory features to ANCHOR gained only 0.6 points of yield over 200 re-splits.");
  }

  // ----- A7. Cohort flow -----
  {
    const s = content("Cohort flow", "Appendix", "A7 · Data");
    fit(s, CONSORT, MX, 1.45, CW, 5.3, { name: "Cohort flow" });
    s.addNotes("How we got from the public collections to the analysed cohorts, for questions about inclusion and exclusion.");
  }

  // ----- A8. FUTURE-AI -----
  {
    const s = content("Trustworthiness: FUTURE-AI status", "Appendix", "A8 · FUTURE-AI");
    table(s, [
      ["Principle", "Done / partial / not", "Main evidence and main gap"],
      ["General (7)", "2 / 5 / 0", "Risk management and evaluation plan done; one clinical partner, no regulatory classification"],
      ["Fairness (3)", "2 / 1 / 0", "Six attributes analysed; protection uneven across age, subtype and vendor"],
      ["Universality (4)", "2 / 2 / 0", "Two external cohorts, but from the same US trial network"],
      ["Traceability (6)", "3 / 3 / 0", "Risk file, documentation and QC done; logging never run in a hospital"],
      ["Usability (5)", "0 / 3 / 2", "Requirements and user guide drafted; no usability or clinical utility study"],
      ["Robustness (3)", "2 / 1 / 0", "13 image-level and several feature-level shifts tested; no scan–rescan study"],
      ["Explainability (2)", "0 / 2 / 0", "Occlusion checked by a deletion test; no evaluation with clinicians"],
    ], { colW: [2.3, 2.1, CW - 4.4], fontSize: 14, rowH: 0.58 });
    s.addNotes("We mapped the work to the 30 FUTURE-AI recommendations: 11 done, 17 partly done, 2 not done. The gaps are mostly about clinical use: usability, clinical utility and evaluation with clinicians.");
  }

  // ----- A9. Reproducibility -----
  {
    const s = content("Reproducibility and data governance", "Appendix", "A9 · Reproducibility");
    const rows = [
      ["FaLock", "Held-out data protected", "Thresholds from calibration only; test split opened at logged gates; 65 access-log entries."],
      ["FaClipboardCheck", "Pre-registered external tests", "Seven written pre-registrations; I-SPY 1 and NACT-Pilot each tested once."],
      ["FaCodeBranch", "Frozen and public", "Models frozen at a git tag; code, frozen predictions and per-experiment reports on GitHub."],
      ["FaDatabase", "Public data only", "TCIA (I-SPY 1, I-SPY 2, NACT-Pilot) and MAMA-MIA masks (CC BY-NC 4.0)."],
      ["FaUserShield", "Ready for MNJ, safely", "DICOM de-identification tool built and self-tested; no patient data before ethics approval."],
    ];
    for (let i = 0; i < rows.length; i++) {
      const y = 1.5 + i * 0.98;
      await iconCircle(s, rows[i][0], MX, y, 0.6);
      txt(s, rows[i][1], { x: MX + 0.85, y: y - 0.02, w: 11, h: 0.38, fontSize: 17, bold: true });
      txt(s, rows[i][2], { x: MX + 0.85, y: y + 0.38, w: 11, h: 0.5, fontSize: 14, color: BODYC });
    }
    s.addNotes("For questions about how much to trust the numbers: held-out data were protected and every look was logged, external tests were pre-registered and run once, the models were frozen before testing, and everything is public except the MNJ work, which waits for ethics approval.");
  }

  await pres.writeFile({ fileName: OUT });
  if (process.env.APPLY_THEME) {
    const { applyTheme } = require(process.env.APPLY_THEME);
    await applyTheme(OUT, THEME);
  }
  console.log("wrote", OUT);
}

build().catch((e) => { console.error(e); process.exit(1); });

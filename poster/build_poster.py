"""Fill the Healthcare & Social Impact showcase poster TEMPLATE (A1 landscape pptx) with the ANCHOR content.
Keeps the template's header, logos, section boxes, section names and positions; replaces the guide text with content, sets the font to Inter.
Usage: python poster/build_poster.py TEMPLATE.pptx OUT.pptx      (figures: python3 scripts/fig_poster.py)
Then:  soffice --headless --convert-to pdf OUT.pptx  (the submission PDF)"""
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "poster" / "fig"
FONT = "Inter"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
C = lambda h: RGBColor.from_string(h)  # noqa: E731
MAROON, INK, TEAL, RED, BLUEBG, WHITE, MUTED = C("510604"), C("1F2A37"), C("157A6E"), C("B03A2E"), C("E4EAF3"), C("FFFFFF"), C("5B6673")

prs = Presentation(sys.argv[1])
slide = prs.slides[0]
by_id = {sh.shape_id: sh for sh in slide.shapes}


def drop(sid):
    el = by_id[sid]._element; el.getparent().remove(el)


def set_font_all(shape):
    for p in shape.text_frame.paragraphs:
        for r in p.runs:
            r.font.name = FONT
            rpr = r._r.get_or_add_rPr()
            for tag in ("ea", "cs"):
                for e in rpr.findall(f"{{{A}}}{tag}"):
                    rpr.remove(e)


def retext(shape, text, size=None):
    """Replace a template text box's text, keeping its first run's formatting."""
    p0 = shape.text_frame.paragraphs[0]
    for p in shape.text_frame.paragraphs[1:]:
        p._p.getparent().remove(p._p)
    for r in p0.runs[1:]:
        r._r.getparent().remove(r._r)
    p0.runs[0].text = text
    if size:
        p0.runs[0].font.size = Pt(size)
    set_font_all(shape)


def tb(x, y, w, h, paras, size=24, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None, space_after=0, bullet=False):
    """paras: list of paragraphs; each paragraph is a str or a list of (text, {bold,color,size,italic}) runs."""
    s = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name: s.name = name
    tf = s.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.space_after = Pt(space_after)
        if bullet:
            ppr = p._p.get_or_add_pPr(); ppr.set("marL", str(int(Inches(0.38)))); ppr.set("indent", str(int(-Inches(0.38))))
            bf = etree.SubElement(ppr, f"{{{A}}}buFont"); bf.set("typeface", "Arial")
            bc = etree.SubElement(ppr, f"{{{A}}}buChar"); bc.set("char", "•")
        for text, fmt in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run(); r.text = text
            r.font.name = FONT; r.font.size = Pt(fmt.get("size", size)); r.font.bold = fmt.get("bold", bold)
            r.font.italic = fmt.get("italic", False); r.font.color.rgb = fmt.get("color", color)
    return s


def rect(x, y, w, h, fill=WHITE, line=None, lw=1.5, rounded=True, name=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if name: s.name = name
    if rounded: s.adjustments[0] = 0.08
    if fill is None: s.fill.background()
    else: s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None: s.line.fill.background()
    else: s.line.color.rgb = line; s.line.width = Pt(lw)
    s.shadow.inherit = False
    return s


def down_arrow(cx, y, w=0.42, h=0.26, color=MUTED):
    s = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(cx - w / 2), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = color; s.line.fill.background(); s.shadow.inherit = False
    return s


def pic(name, x, y, w=None, h=None):
    p = slide.shapes.add_picture(str(FIG / name), Inches(x), Inches(y), width=Inches(w) if w else None, height=Inches(h) if h else None)
    p.name = name
    return p


def numbered(x, y, n, size=0.6, fs=24):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(size), Inches(size))
    c.fill.solid(); c.fill.fore_color.rgb = MAROON; c.line.fill.background(); c.shadow.inherit = False
    tf = c.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = str(n); r.font.size = Pt(fs); r.font.bold = True; r.font.name = FONT; r.font.color.rgb = WHITE


# ------------------------------------------------------------------ template text: header and headings
retext(by_id[8], "When Can Surgery Be Safely Avoided?")
retext(by_id[5], "Breast cancer gone after chemotherapy, yet surgery anyway? ANCHOR reads MRI to help the right patients avoid that surgery.")
by_id[5].width = Inches(20.4)
for sid in (17, 20, 23, 10, 86, 57, 58):
    set_font_all(by_id[sid])
retext(by_id[28], "IMPACT AND WHAT’S NEXT")
retext(by_id[2], "Topics in AI for Healthcare")
by_id[10].width = Inches(6.9); by_id[86].width = Inches(6.9)
for sid in (18, 25, 33, 60, 11, 87, 52):
    drop(sid)

# ------------------------------------------------------------------ THE PROBLEM & CONTEXT
tb(0.75, 5.35, 8.8, 0.9, ["Patients have chemotherapy before breast cancer surgery. For some, that surgery may not be needed."], size=22)
for x, big, img, cap in ((0.75, "1 in 3", "dots_third.png", "have no cancer left afterwards"),
                         (3.80, "All", "dots_all.png", "still have surgery"),
                         (6.85, "3 in 10", "dots_tenth3.png", "remaining cancers missed by a typical MRI cut-off")):
    rect(x, 6.3, 2.8, 3.3, WHITE, name="Stat tile")
    tb(x + 0.2, 6.38, 2.5, 0.7, [big], size=34, color=MAROON, bold=True)
    pic(img, x + 0.2, 7.1, w=1.25)
    tb(x + 0.2, 8.45, 2.45, 1.1, [cap], size=20)
tb(0.75, 9.75, 8.8, 0.6, ["Who could safely have a biopsy first?"], size=26, bold=True)

# ------------------------------------------------------------------ OUR APPROACH (timeline)
steps = [("Ask the right question.", "Not accuracy alone, but how many cancers a rule would miss: 10% on average."),
         ("Try the obvious.", "Tumour-finding AI still marks a tumour in 9 in 10 patients with no cancer left, even when retrained."),
         ("Follow the old tumour.", "We assume where the tumour was still tells us something after it shrinks, so we measure the tumour bed."),
         ("Build three heads.", "Clinical type, scan measurements, a Siamese 3D network. Pretrained and four-visit versions did not help."),
         ("Set the cut-off safely.", "Chosen on separate patients, so misses average 10%."),
         ("Test it hard.", "Held-out patients, then two other studies. Scanners, subtypes and ages checked.")]
y0, dy = 12.0, 1.68
ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.04), Inches(y0 + 0.3), Inches(0.06), Inches(dy * (len(steps) - 1)))
ln.fill.solid(); ln.fill.fore_color.rgb = C("C9A9A6"); ln.line.fill.background(); ln.shadow.inherit = False
for i, (lead, rest) in enumerate(steps):
    y = y0 + i * dy
    numbered(0.78, y, i + 1, size=0.6, fs=22)
    tb(1.65, y - 0.03, 7.8, 1.3, [[(lead, {"bold": True, "size": 23})], [(rest, {"size": 21})]], size=21)

# ------------------------------------------------------------------ OUR SOLUTION
tb(10.38, 5.25, 14.3, 0.5, ["For radiologists, surgeons and oncologists deciding who goes to biopsy first. It never decides alone."], size=21)
tb(10.38, 5.8, 4.0, 0.4, ["WHAT IS NEW"], size=19, color=MAROON, bold=True)
for i, t in enumerate(("Tumour bed, not tumour finding", "Siamese 3D network reads both scans", "Cut-off set for a 10% miss target")):
    x = 10.38 + i * 4.85
    rect(x, 6.2, 4.6, 0.9, WHITE, line=MAROON, lw=2, name="Novelty chip")
    tb(x + 0.2, 6.2, 4.2, 0.9, [t], size=20, bold=True, color=MAROON, anchor=MSO_ANCHOR.MIDDLE)
pic("sol_flow.png", 10.55, 7.2, w=12.9)


def key(x, y, color, label, kind="line", w=2.6):
    if kind == "line":
        r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.12), Inches(0.5), Inches(0.1))
    else:
        r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.04), Inches(0.42), Inches(0.26))
    r.fill.solid(); r.fill.fore_color.rgb = color; r.line.fill.background(); r.shadow.inherit = False
    tb(x + 0.62, y, w, 0.4, [label], size=18, color=INK, anchor=MSO_ANCHOR.MIDDLE)


kx = 10.45
for color, label, kind, wd in ((C("39D353"), "Tumour before chemo", "line", 3.1), (C("FFD400"), "Tumour bed", "line", 1.6),
                               (C("00E5FF"), "Enhancement left", "line", 2.4), (TEAL, "Below cut-off", "box", 1.9), (RED, "Above cut-off", "box", 1.9)):
    key(kx, 12.62, color, label, kind, wd)
    kx += wd + 0.7

# ------------------------------------------------------------------ HOW IT WORKS (three heads)
X, Wd = 10.34, 6.66


def step(y, h, title, sub=None, fill=BLUEBG, color=INK, x=X, w=Wd, tsz=20, ssz=18):
    rect(x, y, w, h, fill, name="Step")
    paras = [[(title, {"bold": True, "size": tsz})]]
    if sub: paras.append([(sub, {"size": ssz})])
    tb(x + 0.1, y, w - 0.2, h, paras, size=tsz, color=color, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


step(14.5, 0.85, "A clinician loads two MRI scans", "lined up by image registration, alignment checked")
down_arrow(X + Wd / 2, 15.37, h=0.2)
step(15.6, 0.85, "Tumour bed", "old outline carried over, plus 5 mm")
hg = 0.13
from pptx.enum.shapes import MSO_CONNECTOR


def icon(kind, cx, y, col):
    def shp(kindshape, x, yy, w, h, fill=col):
        r = slide.shapes.add_shape(kindshape, Inches(x), Inches(yy), Inches(w), Inches(h))
        r.fill.solid(); r.fill.fore_color.rgb = fill; r.line.fill.background(); r.shadow.inherit = False
        return r
    if kind == "person":
        shp(MSO_SHAPE.OVAL, cx - 0.11, y, 0.22, 0.22)
        shp(MSO_SHAPE.ROUND_2_SAME_RECTANGLE, cx - 0.24, y + 0.26, 0.48, 0.28)
    elif kind == "ruler":
        shp(MSO_SHAPE.RECTANGLE, cx - 0.34, y + 0.12, 0.68, 0.3)
        for k in range(7):
            shp(MSO_SHAPE.RECTANGLE, cx - 0.30 + k * 0.1, y + 0.12, 0.03, 0.14 if k % 2 else 0.2, fill=WHITE)
    else:  # two scans feeding one shared network (Siamese)
        pts = [(cx - 0.34, y + 0.0), (cx - 0.34, y + 0.38), (cx + 0.18, y + 0.19)]
        for (x1, y1) in pts[:2]:
            ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1 + 0.08), Inches(y1 + 0.08), Inches(pts[2][0] + 0.08), Inches(pts[2][1] + 0.08))
            ln.line.color.rgb = col; ln.line.width = Pt(3)
        for (x1, y1) in pts:
            shp(MSO_SHAPE.OVAL, x1, y1, 0.17, 0.17)


heads = [("Clinical", "tumour type (HR and HER2 status)", 1.75, C("E8E1F0"), "person", C("6B4E8C")),
         ("Measurements", "volume and change, diameter, shape, bed enhancement", 2.75, C("DDEBDD"), "ruler", C("3E7A3E")),
         ("Siamese 3D network", "reads both scans and the bed", 1.9, C("F6E3C8"), "net", C("B7791F"))]
hx = X
for t, sub_, w_, fillc, ik, icol in heads:
    down_arrow(hx + w_ / 2, 16.45, w=0.3, h=0.2)
    rect(hx, 16.68, w_, 2.4, fillc, name="Step")
    icon(ik, hx + w_ / 2, 16.8, icol)
    tb(hx + 0.08, 17.45, w_ - 0.16, 1.6, [[(t, {"bold": True, "size": 19})], [(sub_, {"size": 18})]], size=19, align=PP_ALIGN.CENTER)
    down_arrow(hx + w_ / 2, 19.1, w=0.3, h=0.2)
    hx += w_ + hg
step(19.32, 0.75, "One combined score", "about a minute per patient on a GPU")
down_arrow(X + Wd / 2, 20.09, h=0.18)
step(20.4, 0.75, "Cut-off for a 10% miss target", None, fill=MAROON, color=WHITE)
for i, (lab, col) in enumerate((("Clear", TEAL), ("Defer", C("B7791F")), ("Surgery", RED))):
    ow = (Wd - 2 * 0.13) / 3; hx = X + i * (ow + 0.13)
    rect(hx, 21.38, ow, 0.58, col, name="Outcome")
    tb(hx + 0.05, 21.38, ow - 0.1, 0.58, [lab], size=18, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# ------------------------------------------------------------------ WHAT WE LEARNED (text)
pic("results.png", 18.0, 14.4, w=6.5)
pic("mini.png", 18.0, 17.85, w=6.5)
tb(17.98, 20.55, 6.95, 1.4, [[("Limits.", {"bold": True, "color": MAROON, "size": 22})],
                             [("Cleared patients still need a biopsy. Weaker for triple-negative and HER2+ tumours, some scanners, women 60+. US data only.", {})]], size=20)

# ------------------------------------------------------------------ IMPACT AND WHAT'S NEXT
tb(25.51, 7.75, 6.9, 0.8, ["Who benefits: patients, and the teams caring for them."], size=20)
rect(25.6, 8.65, 6.7, 2.4, WHITE, line=MAROON, lw=2.5, name="Impact callout")
pic("dots_cleared60.png", 25.8, 8.8, w=1.95)
tb(27.9, 8.75, 4.3, 0.6, ["19 of 60"], size=32, color=MAROON, bold=True)
tb(27.9, 9.4, 4.3, 0.9, ["patients with no cancer left cleared for biopsy work-up (held-out test)"], size=18)
tb(25.8, 10.3, 6.35, 0.7, ["6 of 115 cancers missed. New trial (I-SPY 1): 18 of 30 cleared, 8 of 82 missed."], size=18, bold=True, color=MAROON)
tb(25.6, 11.2, 6.7, 0.5, ["What’s next"], size=24, color=MAROON, bold=True)
nxt = ["Run inside hospitals, with ethics approval; scans stay on site.", "Test outside the US trial network, on other scanners.",
       "Pair with a biopsy in a prospective study.", "Improve protection for triple-negative and HER2+ tumours."]
for i, t in enumerate(nxt):
    y = 11.85 + i * 1.0
    numbered(25.6, y + 0.03, i + 1, size=0.5, fs=20)
    tb(26.3, y, 6.0, 0.95, [t], size=21)

# ------------------------------------------------------------------ ACKNOWLEDGMENT, REFERENCES, TEAM
drop(44); drop(45)
by_id[57].top = Inches(16.4)
tb(25.51, 17.0, 6.9, 1.2, [[("Clinical partner: ", {"bold": True}), ("MNJ Institute of Oncology", {})],
                            [("Data: ", {"bold": True}), ("I-SPY 2, I-SPY 1, NACT-Pilot (TCIA); MAMA-MIA tumour masks", {})]], size=18, space_after=3)
by_id[58].top = Inches(18.4)
tb(25.51, 19.05, 6.9, 2.85, ["Angelopoulos et al. Conformal risk control. ICLR 2024.", "He et al. Deep residual learning. CVPR 2016.",
                             "Li et al. Multi-feature MRI. npj Breast Cancer 2020.", "Garrucho et al. MAMA-MIA dataset. Sci Data 2025.",
                             "Kuerer et al. Omitting surgery. Lancet Oncol 2022.", "Pfob et al. Vacuum-assisted biopsy. J Clin Oncol 2022."], size=18, space_after=3)
retext(by_id[3], "Ekansh Goyal, Rohan Agarwal", size=28)
tb(17.0, 22.55, 9.0, 0.6, ["Research prototype, not for clinical use."], size=24, color=MAROON, bold=True)

prs.save(sys.argv[2])
print("saved", sys.argv[2])

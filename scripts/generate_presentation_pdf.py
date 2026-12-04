"""
Generate a 7-page (7-slide, 16:9 widescreen) Research Presentation PDF for BhashaRAG.
Output: D:\sakshi\BhashaRAG_Research_Presentation.pdf
"""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Frame,
)
from reportlab.graphics.shapes import Drawing, Rect, String, Line
from reportlab.graphics.charts.barcharts import VerticalBarChart

OUT_PATH = Path(r"D:\sakshi\BhashaRAG_Research_Presentation.pdf")

# 16:9 Widescreen Slide Size (11 x 6.1875 inches = 792 x 445.5 pt)
SLIDE_W = 11.0 * inch
SLIDE_H = 6.1875 * inch

# Color Palette (Academic Navy, Teal, Slate, Crisp White)
C_NAVY = colors.HexColor("#0F172A")
C_SLATE = colors.HexColor("#1E293B")
C_TEAL = colors.HexColor("#0D9488")
C_TEAL_DARK = colors.HexColor("#115E59")
C_TEAL_LIGHT = colors.HexColor("#CCFBF1")
C_BLUE = colors.HexColor("#2563EB")
C_BG_LIGHT = colors.HexColor("#F8FAFC")
C_CARD = colors.HexColor("#FFFFFF")
C_BORDER = colors.HexColor("#CBD5E1")
C_TEXT = colors.HexColor("#1E293B")
C_MUTED = colors.HexColor("#475569")
C_AMBER = colors.HexColor("#D97706")
C_GREEN = colors.HexColor("#059669")
C_RED = colors.HexColor("#DC2626")

# Styles
S_TITLE_DARK = ParagraphStyle(
    "TitleDark", fontName="Helvetica-Bold", fontSize=24, leading=30, textColor=colors.white
)
S_SUB_DARK = ParagraphStyle(
    "SubDark", fontName="Helvetica", fontSize=12.5, leading=18, textColor=colors.HexColor("#CBD5E1")
)
S_SLIDE_H = ParagraphStyle(
    "SlideH", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=C_NAVY
)
S_SLIDE_SUB = ParagraphStyle(
    "SlideSub", fontName="Helvetica", fontSize=10, leading=13, textColor=C_TEAL_DARK
)
S_CARD_H = ParagraphStyle(
    "CardH", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=C_TEAL_DARK, spaceAfter=4
)
S_BODY = ParagraphStyle(
    "Body", fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=C_TEXT, spaceAfter=3
)
S_BULLET = ParagraphStyle(
    "Bullet", fontName="Helvetica", fontSize=9.2, leading=13, textColor=C_TEXT, leftIndent=10, spaceAfter=3
)
S_TH = ParagraphStyle(
    "TH", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white
)
S_TD = ParagraphStyle(
    "TD", fontName="Helvetica", fontSize=8.3, leading=11, textColor=C_TEXT
)
S_TD_B = ParagraphStyle(
    "TDB", fontName="Helvetica-Bold", fontSize=8.3, leading=11, textColor=C_NAVY
)


def draw_chrome(c: canvas.Canvas, slide_num: int, total: int, kicker: str, dark: bool = False):
    if dark:
        c.setFillColor(C_NAVY)
        c.rect(0, 0, SLIDE_W, SLIDE_H, fill=1, stroke=0)
        c.setFillColor(C_TEAL)
        c.rect(0, SLIDE_H - 6, SLIDE_W, 6, fill=1, stroke=0)
        c.setFillColor(colors.HexColor("#94A3B8"))
        c.setFont("Helvetica", 8)
        c.drawString(40, 18, "BhashaRAG  |  Empirical Multilingual RAG Research")
        c.drawRightString(SLIDE_W - 40, 18, f"Slide {slide_num} / {total}")
    else:
        c.setFillColor(C_BG_LIGHT)
        c.rect(0, 0, SLIDE_W, SLIDE_H, fill=1, stroke=0)
        # Top accent bar
        c.setFillColor(C_NAVY)
        c.rect(0, SLIDE_H - 4, SLIDE_W, 4, fill=1, stroke=0)
        c.setFillColor(C_TEAL)
        c.rect(0, SLIDE_H - 4, 180, 4, fill=1, stroke=0)
        # Kicker
        c.setFillColor(C_TEAL_DARK)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(36, SLIDE_H - 22, kicker.upper())
        # Footer
        c.setStrokeColor(C_BORDER)
        c.setLineWidth(0.5)
        c.line(36, 28, SLIDE_W - 36, 28)
        c.setFillColor(C_MUTED)
        c.setFont("Helvetica", 8)
        c.drawString(36, 15, "BhashaRAG  |  Applied AI & Empirical Evaluation Research")
        c.drawRightString(SLIDE_W - 36, 15, f"Slide {slide_num} / {total}")


def draw_card(c: canvas.Canvas, x: float, y: float, w: float, h: float, title: str, flowables: list, accent=C_TEAL):
    c.setFillColor(C_CARD)
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(0.7)
    c.roundRect(x, y, w, h, 5, fill=1, stroke=1)
    c.setFillColor(accent)
    c.rect(x, y + h - 3.5, w, 3.5, fill=1, stroke=0)

    items = [Paragraph(title, S_CARD_H)] + flowables
    f = Frame(x + 10, y + 6, w - 20, h - 14, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    f.addFromList(items, c)


def draw_header(c: canvas.Canvas, title: str, subtitle: str):
    f = Frame(36, SLIDE_H - 68, SLIDE_W - 72, 44, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    f.addFromList([Paragraph(title, S_SLIDE_H), Paragraph(subtitle, S_SLIDE_SUB)], c)


def make_table(data, col_widths):
    t = Table(data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), C_NAVY),
        ("GRID", (0, 0), (-1, -1), 0.4, C_BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def build_presentation():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(OUT_PATH), pagesize=(SLIDE_W, SLIDE_H))
    total = 7

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    draw_chrome(c, 1, total, "", dark=True)
    c.setFillColor(C_TEAL)
    c.roundRect(44, SLIDE_H - 95, 220, 22, 4, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(54, SLIDE_H - 87, "APPLIED AI & EMPIRICAL EVALUATION")

    f1 = Frame(44, 155, SLIDE_W - 88, 195, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    f1.addFromList([
        Paragraph("BhashaRAG: Factual Reliability, Citation Grounding & Cross-Lingual Consistency in Multilingual RAG", S_TITLE_DARK),
        Spacer(1, 10),
        Paragraph(
            "An empirical investigation of retrieval relevance, OCR/image blind spots, citation support, "
            "and requested-language parity across Indian languages on technical PDFs.",
            S_SUB_DARK,
        ),
    ], c)

    # Bottom metric pills on Slide 1
    pills = [
        ("23 Languages", "English + 22 Scheduled Indic"),
        ("3 Configurations", "Dense vs Hybrid vs En-Pivot"),
        ("N = 26 Survey", "80.8% Citation Demand"),
        ("52 / 52 Tests", "Automated Regression Suite"),
    ]
    pw = (SLIDE_W - 88 - 30) / 4
    for i, (big, small) in enumerate(pills):
        px = 44 + i * (pw + 10)
        c.setFillColor(C_SLATE)
        c.setStrokeColor(C_TEAL)
        c.setLineWidth(0.8)
        c.roundRect(px, 52, pw, 62, 5, fill=1, stroke=1)
        c.setFillColor(C_TEAL_LIGHT)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(px + 12, 88, big)
        c.setFillColor(colors.HexColor("#CBD5E1"))
        c.setFont("Helvetica", 8.8)
        c.drawString(px + 12, 68, small)
    c.showPage()

    # =========================================================================
    # SLIDE 2: RESEARCH PROBLEM, EMPIRICAL MOTIVATION & NOVELTY FRAMING
    # =========================================================================
    draw_chrome(c, 2, total, "01 / Research Motivation & Problem Statement")
    draw_header(c, "Research Problem, Empirical Survey & Contribution Framing",
                "Why multilingual RAG fails silently even when retrieval succeeds")

    draw_card(c, 36, 175, 345, 195, "Core Research Question & Empirical Motivation", [
        Paragraph("<b>Research Question:</b> How do retrieval relevance, factual correctness, citation support, and requested-language parity interact when answering semantically equivalent questions across Indian languages on a fixed document?", S_BODY),
        Paragraph("• <b>Primary User Survey (N = 26):</b> <b>80.8%</b> require page-level citations to trust AI answers; <b>73.1%</b> reject silent language substitution.", S_BULLET),
        Paragraph("• <b>Core Finding:</b> Retrieval hit ≠ answer correctness. Context truncation, 1-chunk/page caps, and unindexed screenshots cause false abstentions and citation drift.", S_BULLET),
    ])

    draw_card(c, 395, 175, 361, 195, "Four Identified Literature Gaps", [
        Paragraph("• <b>Cross-Lingual RRF Collapse:</b> Standard rank-only RRF drops below relevance floors when Indic queries yield zero English BM25 hits.", S_BULLET),
        Paragraph("• <b>Image-Embedded Exhibits:</b> Code snippets, diagrams, and UI dropdowns inside PDFs are invisible to text-layer parsers.", S_BULLET),
        Paragraph("• <b>Single-Metric Evaluation Bias:</b> Reporting only aggregate accuracy hides hallucinations, truncations, and wrong-language fallbacks.", S_BULLET),
        Paragraph("• <b>Cross-Lingual Consistency:</b> Lack of paired testing across equivalent queries in multiple Indic scripts.", S_BULLET),
    ], accent=C_BLUE)

    draw_card(c, 36, 40, 720, 122, "Defensible Research Novelty (Empirical & Evaluative — Not Algorithmic)", [
        Paragraph(
            "This study does <b>not</b> claim a new embedding model, retrieval algorithm, or LLM architecture. "
            "Its contribution is <b>empirical and evaluative</b>: (1) a multi-dimensional evaluation rubric separating execution failures (View B) from answer quality, "
            "(2) a root-cause defect taxonomy across retrieval, OCR, generation, and citation stages, and "
            "(3) controlled before-vs-after pipeline remediation backed by automated regression and statistical tests.",
            S_BODY,
        ),
    ], accent=C_GREEN)
    c.showPage()

    # =========================================================================
    # SLIDE 3: CONTROLLED EXPERIMENTAL DESIGN & EVALUATION FRAMEWORK
    # =========================================================================
    draw_chrome(c, 3, total, "02 / Experimental Methodology")
    draw_header(c, "Controlled Experimental Design & Multi-Dimensional Rubric",
                "Comparing three retrieval/translation pipelines under fixed corpus and scoring rules")

    cfg_tbl = make_table([
        [Paragraph("<b>Config</b>", S_TH), Paragraph("<b>Pipeline Design</b>", S_TH), Paragraph("<b>Research Purpose</b>", S_TH)],
        [Paragraph("Config A: Dense-Only", S_TD_B), Paragraph("Qdrant cosine similarity (multilingual-e5-small) only", S_TD), Paragraph("Baseline cross-lingual semantic retrieval", S_TD)],
        [Paragraph("Config B: Hybrid", S_TD_B), Paragraph("Dense + BM25 + Indic loanword/section anchors + RRF", S_TD), Paragraph("Tests lexical + structural grounding gain", S_TD)],
        [Paragraph("Config C: English-Pivot", S_TD_B), Paragraph("IndicTrans2 (Indic→En) + Hybrid + En LLM + Pivot Back", S_TD), Paragraph("Tests translation pivot vs native generation", S_TD)],
    ], [115, 215, 155])

    draw_card(c, 36, 185, 505, 185, "Three Controlled Configurations (scripts/run_controlled_experiment.py)", [
        cfg_tbl,
        Spacer(1, 5),
        Paragraph("<b>Dataset Scope:</b> 40-question corpus (20 languages × 2 questions; <b>Core 7</b>: en, hi, mr, bn, ta, te, gu vs. <b>Exploratory 13</b>) + 39-reply secondary corpus. Note: 40×7×3 = 840 is the <i>maximum planned</i> matrix, distinct from actual executed runs.", S_BODY),
    ])

    draw_card(c, 553, 185, 203, 185, "4-Bucket Verdict & Error Codes", [
        Paragraph("• <b>Strictly Correct:</b> All claims match PDF.", S_BULLET),
        Paragraph("• <b>Partially Correct:</b> Core right, incomplete.", S_BULLET),
        Paragraph("• <b>Hallucinated:</b> Contradicts/absent from PDF.", S_BULLET),
        Paragraph("• <b>Incorrect:</b> Retrieval miss or truncated.", S_BULLET),
        Paragraph("<b>Taxonomy (§10.1):</b> Q1 (Query), R1 (Retrieval), G1 (Generation), C1 (Citation), L1 (Language), L2 (Meaning), A1 (Abstention).", S_BODY),
    ], accent=C_BLUE)

    draw_card(c, 36, 40, 720, 132, "Evaluation Dimensions & Statistical Validation Protocol", [
        Paragraph("• <b>View A vs View B (§10.2):</b> Separates execution errors (API timeouts, length truncations) from intrinsic answer-quality metrics.", S_BULLET),
        Paragraph("• <b>Six Measured Dimensions:</b> (1) Strict/Lenient Factual Accuracy, (2) Citation Page Precision, (3) Abstention Correctness, (4) Script & IndicLID Compliance, (5) Cross-Lingual Topic Consistency, and (6) Latency (p50/p95) & Token Consumption.", S_BULLET),
        Paragraph("• <b>Statistical Tests:</b> 95% Paired Bootstrap Confidence Intervals (1,000 resamples) and continuity-corrected McNemar's test on paired outcomes.", S_BULLET),
    ], accent=C_TEAL)
    c.showPage()

    # =========================================================================
    # SLIDE 4: EMPIRICAL RESULTS (BEFORE VS AFTER)
    # =========================================================================
    draw_chrome(c, 4, total, "03 / Empirical Findings")
    draw_header(c, "Before-vs-After Evaluation Results Across Batches",
                "Measured impact of retrieval, context-budget, and truncation-guard remediations")

    res_tbl = make_table([
        [Paragraph("<b>Evaluation Metric</b>", S_TH), Paragraph("<b>Initial / Prev. Batch</b>", S_TH), Paragraph("<b>Latest Evaluated Batch</b>", S_TH), Paragraph("<b>Observed Delta</b>", S_TH)],
        [Paragraph("Retrieval Abstention Rate (40-QA)", S_TD_B), Paragraph("40.0% (16 / 40)", S_TD), Paragraph("5.0% (2 / 40)", S_TD), Paragraph("-35.0 pts", S_TD_B)],
        [Paragraph("Lenient Accuracy (Strict + Partial)", S_TD_B), Paragraph("76.9% (81.1% View B)", S_TD), Paragraph("87.5% (35 / 40)", S_TD), Paragraph("+10.6 pts", S_TD_B)],
        [Paragraph("Strict Factual Accuracy", S_TD_B), Paragraph("74.4% (39 replies)", S_TD), Paragraph("67.5% (27 / 40)*", S_TD), Paragraph("*8 partials (D-01)", S_TD)],
        [Paragraph("Complete Delivery (No Truncation)", S_TD_B), Paragraph("92.3% (2 truncated)", S_TD), Paragraph("100.0% (40 / 40)", S_TD), Paragraph("+7.7 pts", S_TD_B)],
        [Paragraph("Hallucination Rate", S_TD_B), Paragraph("5.1% (2 / 39)", S_TD), Paragraph("2.5% (1 / 40)", S_TD), Paragraph("-2.6 pts", S_TD_B)],
        [Paragraph("Cross-Lingual Consistency", S_TD_B), Paragraph("84.6% (11 / 13)", S_TD), Paragraph("92.9% (26 / 28)", S_TD), Paragraph("+8.3 pts", S_TD_B)],
        [Paragraph("Translation Composite Score", S_TD_B), Paragraph("~89.9% - 92.3%", S_TD), Paragraph("96.5% (92.1/97.5/100)", S_TD), Paragraph("+4.2 to +6.6 pts", S_TD_B)],
        [Paragraph("Citation Page Accuracy", S_TD_B), Paragraph("82.4% (28 / 34)", S_TD), Paragraph("72.2% (26 / 36)", S_TD), Paragraph("-10.2 pts (D-05)", S_TD)],
    ], [165, 115, 125, 95])

    draw_card(c, 36, 42, 520, 328, "Quantitative Comparison Across Verified QA Batches", [
        res_tbl,
        Spacer(1, 5),
        Paragraph("<i>Note: Previous batch evaluated 39 replies on an 18p PDF; latest batch evaluated 40 replies on the 42p Social Media PDF prior to the final OCR/heading/citation-filter patch.</i>", S_BODY),
    ])

    # Vector Bar Chart on right side of Slide 4
    d = Drawing(195, 295)
    bc = VerticalBarChart()
    bc.x = 24
    bc.y = 45
    bc.height = 200
    bc.width = 160
    bc.data = [
        [76.9, 92.3, 84.6, 82.4],
        [87.5, 100.0, 92.9, 72.2],
    ]
    bc.categoryAxis.categoryNames = ["Lenient", "Complete", "Consist.", "Citation"]
    bc.categoryAxis.labels.fontSize = 7.5
    bc.valueAxis.valueMin = 0
    bc.valueAxis.valueMax = 105
    bc.valueAxis.valueStep = 25
    bc.valueAxis.labels.fontSize = 7.5
    bc.bars[0].fillColor = colors.HexColor("#94A3B8")
    bc.bars[1].fillColor = C_TEAL
    d.add(bc)
    d.add(String(24, 265, "Batch Progression (%)", fontName="Helvetica-Bold", fontSize=9.5, fillColor=C_NAVY))
    d.add(Rect(24, 15, 8, 8, fillColor=colors.HexColor("#94A3B8"), strokeWidth=0))
    d.add(String(36, 16, "Prev (39)", fontName="Helvetica", fontSize=7.5, fillColor=C_TEXT))
    d.add(Rect(95, 15, 8, 8, fillColor=C_TEAL, strokeWidth=0))
    d.add(String(107, 16, "Latest (40)", fontName="Helvetica", fontSize=7.5, fillColor=C_TEXT))

    draw_card(c, 568, 42, 188, 328, "Key Metric Shift", [d], accent=C_GREEN)
    c.showPage()

    # =========================================================================
    # SLIDE 5: ROOT-CAUSE FAILURE ANALYSIS & TARGETED FIXES
    # =========================================================================
    draw_chrome(c, 5, total, "04 / Error Analysis & Remediation")
    draw_header(c, "Root-Cause Defect Analysis & Implemented Engineering Fixes",
                "Closing the remaining 13 non-strict replies (D-01 to D-08) without hardcoding")

    def_tbl = make_table([
        [Paragraph("<b>Defect</b>", S_TH), Paragraph("<b>Impact (40-QA)</b>", S_TH), Paragraph("<b>Root Cause Identified</b>", S_TH), Paragraph("<b>Implemented Fix</b>", S_TH)],
        [Paragraph("D-01: Image Blind Spot", S_TD_B), Paragraph("7 / 13 non-strict\n(R09, R18 + 5 PC)", S_TD), Paragraph("_plan_ocr skipped sparse-text pages (<200 chars, ratio <0.50); OCR chunks truncated.", S_TD), Paragraph("Run region OCR when ratio>=0.10; dedupe vs text layer; 4k OCR chunk cap.", S_TD)],
        [Paragraph("D-02: Section Misses", S_TD_B), Paragraph("2 replies\n(R10 §17, R38 §10.4)", S_TD), Paragraph("HEADING_RE required X.Y, missing top-level '17. Future Scope'.", S_TD), Paragraph("Extended HEADING_RE for guarded top-level headings (<=60 chars, no punctuation).", S_TD)],
        [Paragraph("D-03 & D-06: Lang/Inv.", S_TD_B), Paragraph("3 wrong-lang (brx/ks)\n+ 1 HALL (R33)", S_TD), Paragraph("'ks' absent from strict_no_sub; ungrounded inventory synthesis.", S_TD), Paragraph("Added 'ks' + 'brx' strict parity; Grounded Inventory rule requiring [Page X].", S_TD)],
        [Paragraph("D-05: Citation Drift", S_TD_B), Paragraph("9 / 36 pointers\n(R12, R32, R01)", S_TD), Paragraph("Citation check was advisory only; never stripped unsupported pages.", S_TD), Paragraph("Drop unsupported citations when supported exist; else 1 citation retry or [].", S_TD)],
        [Paragraph("D-04 / D-08: Misc", S_TD_B), Paragraph("Table / math slips", S_TD), Paragraph("Row-column swaps & fragmented pdfplumber cells.", S_TD), Paragraph("Table row dedupe, Row-Column rule, AST math & operator verifier.", S_TD)],
    ], [95, 95, 240, 260])

    draw_card(c, 36, 128, 720, 242, "Defect-to-Fix Mapping (Verified on Source PDF & Unit Checks)", [def_tbl])

    draw_card(c, 36, 40, 720, 76, "Projected Accuracy Trajectory Upon Re-Indexing & Re-Run", [
        Paragraph(
            "<b>Current:</b> 67.5% strict (87.5% lenient)  →  <b>+ Fix 1 (OCR p22/p39):</b> ~85.0%  →  "
            "<b>+ Fix 2 (HEADING_RE §17/§10.4):</b> ~87.5%  →  <b>+ Fix 3 (ks/brx parity, grounded inventory, citation filter):</b> ~92.5–97.5% projected.",
            S_BODY,
        ),
    ], accent=C_AMBER)
    c.showPage()

    # =========================================================================
    # SLIDE 6: SYSTEM ARCHITECTURE & PRODUCTION RELIABILITY
    # =========================================================================
    draw_chrome(c, 6, total, "05 / System Implementation")
    draw_header(c, "BhashaRAG Architecture & Production Reliability Controls",
                "Modular FastAPI + Qdrant + BM25 + IndicLID + Groq pipeline with deterministic guards")

    # Architecture Flow Diagram
    diag = Drawing(700, 105)
    boxes = [
        ("1. Query & LID", "23-Lang Registry\nIndicLID ftn/ftr\nMixed-script guard"),
        ("2. Hybrid Search", "Dense E5-Small\n+ BM25 + Anchors\n2 chunks/page cap"),
        ("3. Grounded LLM", "gpt-oss-20b\n10.5k ctx / 4k OCR\nFalse-premise rules"),
        ("4. Verifiers", "Script/LID parity\n1x Truncation retry\nCitation + AST math"),
        ("5. API & Cache", "LRU+TTL caches\nrequest_id + /health\nMongo mem fallback"),
    ]
    bw, gap = 126, 16
    for idx, (head, sub) in enumerate(boxes):
        bx = 4 + idx * (bw + gap)
        diag.add(Rect(bx, 18, bw, 76, fillColor=colors.HexColor("#F1F5F9"), strokeColor=C_TEAL, strokeWidth=1.0, rx=4, ry=4))
        diag.add(Rect(bx, 74, bw, 20, fillColor=C_NAVY, strokeWidth=0))
        diag.add(String(bx + 8, 80, head, fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.white))
        for li, ln in enumerate(sub.split("\n")):
            diag.add(String(bx + 8, 58 - li * 13, ln, fontName="Helvetica", fontSize=7.8, fillColor=C_TEXT))
        if idx < len(boxes) - 1:
            ax = bx + bw + 2
            diag.add(Line(ax, 56, ax + gap - 4, 56, strokeColor=C_TEAL_DARK, strokeWidth=1.5))

    draw_card(c, 36, 228, 720, 142, "End-to-End Request Lifecycle", [diag])

    draw_card(c, 36, 42, 352, 174, "Automated Verification Status", [
        Paragraph("• <b>Production Suite (test_production_suite.py):</b> <b>52 / 52</b> passed (all 23 languages, Romanized HI/MR, mixed-script, TTL cache, code protection, repetition collapse, citation stripping, MongoDB 503).", S_BULLET),
        Paragraph("• <b>Integration Suite (test_suite.py):</b> <b>12 / 12</b> passed (MongoDB CRUD, Qdrant 414 pts, 0.79s chat latency, 0.031s cache hit = 25.7× speedup).", S_BULLET),
        Paragraph("• <b>Degraded Mode:</b> In-memory session/upload fallback when MongoDB is stopped; Frontend Send button & Vite build verified.", S_BULLET),
    ], accent=C_GREEN)

    draw_card(c, 404, 42, 352, 174, "Translation Safety & Telemetry Controls", [
        Paragraph("• <b>Explicit Failure Status:</b> translate_with_status() never silently returns English as a fake success; marks ks/sat/mni as capability='limited'.", S_BULLET),
        Paragraph("• <b>Response Metadata:</b> Tracks input_language, requested_response_language, actual_output_language, is_truncated, inspected_sections, input/output tokens, and llm_calls.", S_BULLET),
        Paragraph("• <b>Privacy & Guards:</b> 4,000-char query limit, 30s LLM timeout, and no raw user text in INFO logs.", S_BULLET),
    ], accent=C_BLUE)
    c.showPage()

    # =========================================================================
    # SLIDE 7: LIMITATIONS, NEXT STEPS & CONCLUSION
    # =========================================================================
    draw_chrome(c, 7, total, "06 / Limitations & Conclusion")
    draw_header(c, "Academic Limitations, Re-Test Gate & Conclusion",
                "Scope boundaries required for rigorous dissertation / publication defense")

    draw_card(c, 36, 178, 352, 192, "Explicit Research Limitations", [
        Paragraph("• <b>Single-Corpus Generalizability:</b> Findings are scoped to the evaluated 42-page and 18-page technical PDFs; broader domain generalization requires multi-document benchmarks.", S_BULLET),
        Paragraph("• <b>No Human Adequacy Evaluators:</b> Language checks verify script, IndicLID, and self-consistency; native-speaker semantic fluency remains Future Work (§9.8).", S_BULLET),
        Paragraph("• <b>API Quota Constraints:</b> Groq free-tier daily token limits (TPD) throttled full 120-run sweeps in a single session.", S_BULLET),
        Paragraph("• <b>Low-Resource LLM Weights:</b> Bodo, Kashmiri, Santali, and Manipuri fluency remains bounded by foundation model pre-training.", S_BULLET),
    ], accent=C_AMBER)

    draw_card(c, 404, 178, 352, 192, "Immediate Next Steps (Release & Publication Gate)", [
        Paragraph("• <b>1. Re-Index Corpus:</b> Restart uvicorn and re-upload the 42-page PDF so Page 22/39 OCR and §17/§10.4 heading anchors populate Qdrant.", S_BULLET),
        Paragraph("• <b>2. Execute 3-Config Study:</b> Run scripts/run_controlled_experiment.py (--core-only then --full) to log Config A vs B vs C.", S_BULLET),
        Paragraph("• <b>3. Statistical Sign-Off:</b> Report 95% Paired Bootstrap CIs and McNemar's p-values from the logged JSONL records.", S_BULLET),
        Paragraph("• <b>4. Unconditional Pass Gate:</b> ≥90% strict accuracy, ≥90% citation precision, 0 truncations, and 0 fabricated inventories.", S_BULLET),
    ], accent=C_TEAL)

    draw_card(c, 36, 42, 720, 122, "Final Conclusion", [
        Paragraph(
            "<b>BhashaRAG</b> demonstrates that building a functional multilingual RAG system is only the starting point: "
            "meaningful reliability requires <b>multi-dimensional stage-by-stage evaluation</b>. By diagnosing and fixing context truncation, "
            "per-page chunk caps, image-embedded OCR blind spots, and unverified citations, the project establishes a reproducible empirical methodology "
            "suitable for an MSc dissertation or applied NLP research submission.",
            S_BODY,
        ),
    ], accent=C_NAVY)
    c.showPage()

    c.save()
    print(f"Generated 7-page presentation at: {OUT_PATH}")


if __name__ == "__main__":
    build_presentation()

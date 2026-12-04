"""
Generate a clean, spacious, easy-to-explain 7-slide (16:9) PowerPoint (.pptx) for BhashaRAG.
Output: D:\sakshi\BhashaRAG_Research_Presentation.pptx
"""

from pathlib import Path
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

OUT_PATH = Path(r"D:\sakshi\BhashaRAG_Research_Presentation_Clean.pptx")

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# Palette
C_NAVY = RGBColor(0x0F, 0x17, 0x2A)
C_SLATE = RGBColor(0x1E, 0x29, 0x3B)
C_TEAL = RGBColor(0x0D, 0x94, 0x88)
C_TEAL_DARK = RGBColor(0x11, 0x5E, 0x59)
C_TEAL_LIGHT = RGBColor(0xCC, 0xFB, 0xF1)
C_BLUE = RGBColor(0x25, 0x63, 0xEB)
C_BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)
C_CARD = RGBColor(0xFF, 0xFF, 0xFF)
C_ROW_ALT = RGBColor(0xF1, 0xF5, 0xF9)
C_BORDER = RGBColor(0xCB, 0xD5, 0xE1)
C_TEXT = RGBColor(0x1E, 0x29, 0x3B)
C_MUTED = RGBColor(0x64, 0x74, 0x8B)
C_GREEN = RGBColor(0x05, 0x96, 0x69)
C_AMBER = RGBColor(0xD9, 0x77, 0x06)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_SUB_LIGHT = RGBColor(0xCB, 0xD5, 0xE1)


def set_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_chrome(slide, num: int, total: int, kicker: str, title: str, subtitle: str):
    set_bg(slide, C_BG_LIGHT)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_W, Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_NAVY
    bar.line.fill.background()

    bar_t = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(3.2), Inches(0.08))
    bar_t.fill.solid()
    bar_t.fill.fore_color.rgb = C_TEAL
    bar_t.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.22), Inches(12.1), Inches(1.1))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = kicker.upper()
    r0.font.name = "Calibri"
    r0.font.size = Pt(11)
    r0.font.bold = True
    r0.font.color.rgb = C_TEAL_DARK

    p1 = tf.add_paragraph()
    r1 = p1.add_run()
    r1.text = title
    r1.font.name = "Calibri"
    r1.font.size = Pt(26)
    r1.font.bold = True
    r1.font.color.rgb = C_NAVY

    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = subtitle
    r2.font.name = "Calibri"
    r2.font.size = Pt(14)
    r2.font.color.rgb = C_MUTED

    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.05), Inches(12.1), Inches(0.3))
    fp = ft.text_frame.paragraphs[0]
    fr = fp.add_run()
    fr.text = f"BhashaRAG Research Presentation                                                                                                                         Slide {num} of {total}"
    fr.font.name = "Calibri"
    fr.font.size = Pt(10.5)
    fr.font.color.rgb = C_MUTED


def add_card(slide, x, y, w, h, title: str, accent=C_TEAL):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = C_CARD
    card.line.color.rgb = C_BORDER
    card.line.width = Pt(1)

    top = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.07))
    top.fill.solid()
    top.fill.fore_color.rgb = accent
    top.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.25), Inches(y + 0.2), Inches(w - 0.5), Inches(h - 0.35))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = "Calibri"
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = C_TEAL_DARK
    p.space_after = Pt(10)
    return tf


def add_point(tf, lead: str, body: str, size: float = 13.5, space: float = 10):
    p = tf.add_paragraph()
    p.space_after = Pt(space)
    if lead:
        r0 = p.add_run()
        r0.text = f"•  {lead} "
        r0.font.name = "Calibri"
        r0.font.size = Pt(size)
        r0.font.bold = True
        r0.font.color.rgb = C_NAVY
        r1 = p.add_run()
        r1.text = body
        r1.font.name = "Calibri"
        r1.font.size = Pt(size)
        r1.font.color.rgb = C_TEXT
    else:
        r1 = p.add_run()
        r1.text = body
        r1.font.name = "Calibri"
        r1.font.size = Pt(size)
        r1.font.color.rgb = C_TEXT


def style_table(table, col_widths, font_size=12):
    for i, w in enumerate(col_widths):
        table.columns[i].width = Inches(w)
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.12)
            cell.margin_right = Inches(0.12)
            cell.margin_top = Inches(0.06)
            cell.margin_bottom = Inches(0.06)
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = C_NAVY
            elif r_idx % 2 == 1:
                cell.fill.fore_color.rgb = C_WHITE
            else:
                cell.fill.fore_color.rgb = C_ROW_ALT
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.name = "Calibri"
                    run.font.size = Pt(font_size)
                    if r_idx == 0:
                        run.font.bold = True
                        run.font.color.rgb = C_WHITE
                    elif c_idx == 0:
                        run.font.bold = True
                        run.font.color.rgb = C_NAVY
                    else:
                        run.font.color.rgb = C_TEXT


def build_pptx():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]
    total = 7

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, C_NAVY)
    top_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_W, Inches(0.1))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = C_TEAL
    top_bar.line.fill.background()

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.95), Inches(3.8), Inches(0.45))
    badge.fill.solid()
    badge.fill.fore_color.rgb = C_TEAL
    badge.line.fill.background()
    bp = badge.text_frame.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    br = bp.add_run()
    br.text = "APPLIED AI & EMPIRICAL EVALUATION"
    br.font.name = "Calibri"
    br.font.size = Pt(12)
    br.font.bold = True
    br.font.color.rgb = C_WHITE

    tb1 = s1.shapes.add_textbox(Inches(0.8), Inches(1.7), Inches(11.7), Inches(2.7))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p_t = tf1.paragraphs[0]
    rt = p_t.add_run()
    rt.text = "BhashaRAG: Measuring & Fixing Reliability in Multilingual Document QA"
    rt.font.name = "Calibri"
    rt.font.size = Pt(38)
    rt.font.bold = True
    rt.font.color.rgb = C_WHITE
    p_t.space_after = Pt(18)

    p_s = tf1.add_paragraph()
    rs = p_s.add_run()
    rs.text = "An empirical study of retrieval, citation grounding, OCR blind spots, and language parity across Indian languages."
    rs.font.name = "Calibri"
    rs.font.size = Pt(18)
    rs.font.color.rgb = C_SUB_LIGHT

    pills = [
        ("23 Languages", "English + 22 Indic"),
        ("3 Pipelines", "Dense, Hybrid, En-Pivot"),
        ("N = 26 Survey", "80.8% Want Citations"),
        ("52 / 52 Tests", "Automated Checks Pass"),
    ]
    for idx, (big, sub) in enumerate(pills):
        px = 0.8 + idx * 3.0
        card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(px), Inches(5.05), Inches(2.78), Inches(1.3))
        card.fill.solid()
        card.fill.fore_color.rgb = C_SLATE
        card.line.color.rgb = C_TEAL
        card.line.width = Pt(1.5)
        ctf = card.text_frame
        ctf.word_wrap = True
        ctf.margin_left = Inches(0.18)
        ctf.margin_top = Inches(0.18)
        cp0 = ctf.paragraphs[0]
        cr0 = cp0.add_run()
        cr0.text = big
        cr0.font.name = "Calibri"
        cr0.font.size = Pt(22)
        cr0.font.bold = True
        cr0.font.color.rgb = C_TEAL_LIGHT
        cp1 = ctf.add_paragraph()
        cr1 = cp1.add_run()
        cr1.text = sub
        cr1.font.name = "Calibri"
        cr1.font.size = Pt(12.5)
        cr1.font.color.rgb = C_SUB_LIGHT

    # =========================================================================
    # SLIDE 2: WHY THIS RESEARCH MATTERS
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_chrome(s2, 2, total, "01 / Research Motivation",
               "Why Multilingual RAG Fails Even When Retrieval Works",
               "User trust depends on exact page citations and staying in the user's language")

    tf2_l = add_card(s2, 0.6, 1.45, 5.9, 3.25, "What Users Told Us (Survey, N = 26)")
    add_point(tf2_l, "80.8% Need Citations:", "Users only trust AI answers when backed by exact page numbers.", 14, 12)
    add_point(tf2_l, "73.1% Reject Substitution:", "Replying in Hindi or English instead of the user's language breaks trust.", 14, 12)
    add_point(tf2_l, "Core Question:", "How do retrieval, OCR, citations, and language parity interact across Indian languages?", 14, 6)

    tf2_r = add_card(s2, 6.8, 1.45, 5.93, 3.25, "Key Gaps Found in Existing RAG", accent=C_BLUE)
    add_point(tf2_r, "Cross-Lingual Drop:", "Standard keyword + rank scores collapse when Indic queries hit English PDFs.", 14, 12)
    add_point(tf2_r, "Screenshot Blind Spot:", "Code snippets and dropdowns inside images are missed by text-only parsing.", 14, 12)
    add_point(tf2_r, "Hidden Failures:", "A single accuracy score hides truncations, hallucinations, and wrong citations.", 14, 6)

    tf2_b = add_card(s2, 0.6, 4.95, 12.13, 1.85, "Our Research Contribution (Empirical, Not New Models)", accent=C_GREEN)
    add_point(tf2_b, "", "We do not claim a new LLM or embedding model. Our contribution is a reproducible evaluation framework, a stage-by-stage failure taxonomy, and measured before-vs-after pipeline fixes.", 14.5, 4)

    # =========================================================================
    # SLIDE 3: HOW WE TESTED IT (METHODOLOGY)
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_chrome(s3, 3, total, "02 / Experimental Design",
               "Controlled 3-Pipeline Comparison & Scoring Rubric",
               "Testing the same questions under three setups with strict verification rules")

    add_card(s3, 0.6, 1.45, 7.6, 3.25, "Three Controlled Pipelines")
    t3 = s3.shapes.add_table(4, 3, Inches(0.85), Inches(2.08), Inches(7.1), Inches(2.2)).table
    rows3 = [
        ("Setup", "How It Works", "What It Tests"),
        ("A: Dense-Only", "Qdrant multilingual-e5-small only", "Pure semantic search"),
        ("B: Hybrid (Ours)", "Dense + BM25 + Section Anchors", "Adding keyword & section match"),
        ("C: English-Pivot", "Translate -> Search/LLM -> Translate", "Pivot vs native generation"),
    ]
    for ri, row in enumerate(rows3):
        for ci, val in enumerate(row):
            t3.cell(ri, ci).text = val
    style_table(t3, [1.8, 3.1, 2.2], font_size=12)

    tf3_r = add_card(s3, 8.45, 1.45, 4.28, 3.25, "4-Bucket Answer Rubric", accent=C_BLUE)
    add_point(tf3_r, "Strictly Correct:", "Every key claim matches PDF.", 13.5, 10)
    add_point(tf3_r, "Partially Correct:", "Core right, minor gap.", 13.5, 10)
    add_point(tf3_r, "Hallucinated:", "Fact contradicts or absent.", 13.5, 10)
    add_point(tf3_r, "Incorrect:", "Missed answer or cut off.", 13.5, 4)

    tf3_b = add_card(s3, 0.6, 4.95, 12.13, 1.85, "Rigorous Reporting Rules", accent=C_TEAL)
    add_point(tf3_b, "Core 7 vs Exploratory:", "7 primary languages separated from 13 exploratory low-resource languages.", 13.5, 8)
    add_point(tf3_b, "View A vs View B + Stats:", "Truncated runs flagged separately; compared via 95% Paired Bootstrap & McNemar's test.", 13.5, 4)

    # =========================================================================
    # SLIDE 4: BEFORE VS AFTER RESULTS
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_chrome(s4, 4, total, "03 / Empirical Results",
               "Measurable Gains Across Evaluated QA Batches",
               "Fixing chunk truncation and per-page limits cut abstentions and eliminated cut-offs")

    add_card(s4, 0.6, 1.45, 7.25, 5.35, "Before vs. After Metrics")
    t4 = s4.shapes.add_table(8, 4, Inches(0.85), Inches(2.08), Inches(6.75), Inches(4.3)).table
    rows4 = [
        ("Metric", "Before", "Latest", "Change"),
        ("Abstentions (40-QA)", "40.0% (16/40)", "5.0% (2/40)", "-35.0 pts"),
        ("Lenient Accuracy", "76.9% (39-QA)", "87.5% (35/40)", "+10.6 pts"),
        ("Complete (No Cut-Off)", "92.3% (2 cut)", "100.0% (40/40)", "+7.7 pts"),
        ("Cross-Lingual Match", "84.6% (11/13)", "92.9% (26/28)", "+8.3 pts"),
        ("Hallucination Rate", "5.1% (2/39)", "2.5% (1/40)", "-2.6 pts"),
        ("Translation Score", "~91%", "96.5%", "+5.5 pts"),
        ("Citation Page Match", "82.4%", "72.2%", "-10.2 (D-05)"),
    ]
    for ri, row in enumerate(rows4):
        for ci, val in enumerate(row):
            t4.cell(ri, ci).text = val
    style_table(t4, [2.35, 1.55, 1.6, 1.25], font_size=12)

    add_card(s4, 8.1, 1.45, 4.63, 5.35, "Visual Comparison (%)", accent=C_GREEN)
    chart_data = CategoryChartData()
    chart_data.categories = ["Lenient", "Complete", "Consist.", "Citation"]
    chart_data.add_series("Before (39)", (76.9, 92.3, 84.6, 82.4))
    chart_data.add_series("Latest (40)", (87.5, 100.0, 92.9, 72.2))
    chart = s4.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(8.3), Inches(2.1), Inches(4.23), Inches(4.4), chart_data
    ).chart
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.font.size = Pt(11)
    chart.value_axis.maximum_scale = 105.0
    chart.value_axis.minimum_scale = 0.0
    chart.value_axis.tick_labels.font.size = Pt(10)
    chart.category_axis.tick_labels.font.size = Pt(10.5)

    # =========================================================================
    # SLIDE 5: WHAT STILL FAILED & HOW WE FIXED IT
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_chrome(s5, 5, total, "04 / Error Analysis & Fixes",
               "Why 13 Replies Missed Strict Accuracy — And Our Fixes",
               "Three targeted, non-hardcoded engineering fixes address every major failure cluster")

    add_card(s5, 0.6, 1.45, 12.13, 3.8, "Failure Clusters & Implemented Fixes")
    t5 = s5.shapes.add_table(5, 3, Inches(0.85), Inches(2.08), Inches(11.63), Inches(2.9)).table
    rows5 = [
        ("What Failed", "Why It Happened", "How We Fixed It"),
        ("7 Replies: Missed Screenshots", "Sparse pages (<200 chars) skipped OCR.", "Trigger region OCR at >=10% image area; 4k OCR cap."),
        ("2 Replies: Missed §17 / §10.4", "Heading regex skipped single-number titles.", "Updated regex for short top-level headings (e.g. 17.)."),
        ("3 Replies: Bodo / Kashmiri Drift", "Kashmiri lacked strict non-substitution check.", "Enforced ks + brx parity & Grounded Inventory rule."),
        ("9 Pointers: Wrong Page Citations", "Citation verifier only logged, didn't filter.", "Drop unsupported pages; 1 retry if all fail."),
    ]
    for ri, row in enumerate(rows5):
        for ci, val in enumerate(row):
            t5.cell(ri, ci).text = val
    style_table(t5, [3.1, 4.1, 4.43], font_size=12)

    tf5_b = add_card(s5, 0.6, 5.45, 12.13, 1.35, "Expected Impact After Re-Indexing", accent=C_AMBER)
    add_point(tf5_b, "", "Current: 67.5% strict   ->   + OCR Fix: ~85.0%   ->   + Heading Fix: ~87.5%   ->   + Language & Citation Guards: ~92.5–97.5% projected.", 14.5, 4)

    # =========================================================================
    # SLIDE 6: HOW THE SYSTEM WORKS & VERIFICATION
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_chrome(s6, 6, total, "05 / System & Reliability",
               "BhashaRAG Pipeline & Automated Verification",
               "Modular FastAPI + Qdrant + BM25 + IndicLID + Groq architecture")

    add_card(s6, 0.6, 1.45, 12.13, 2.25, "5-Step Request Flow")
    stages = [
        ("1. Language ID", "23-Lang Registry\nIndicLID ftn/ftr"),
        ("2. Hybrid Search", "Dense + BM25\n2 chunks / page"),
        ("3. Grounded LLM", "gpt-oss-20b\nFalse-premise rules"),
        ("4. Guardrails", "Script/LID parity\nCitation + AST math"),
        ("5. Fast API", "LRU+TTL Cache\nMongoDB fallback"),
    ]
    for i, (sh, sb) in enumerate(stages):
        bx = 0.85 + i * 2.38
        box = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(bx), Inches(2.08), Inches(2.15), Inches(1.35))
        box.fill.solid()
        box.fill.fore_color.rgb = C_ROW_ALT
        box.line.color.rgb = C_TEAL
        box.line.width = Pt(1.5)
        btf = box.text_frame
        btf.word_wrap = True
        btf.margin_top = Inches(0.15)
        bp0 = btf.paragraphs[0]
        br0 = bp0.add_run()
        br0.text = sh
        br0.font.name = "Calibri"
        br0.font.size = Pt(13.5)
        br0.font.bold = True
        br0.font.color.rgb = C_NAVY
        bp0.space_after = Pt(6)
        for ln in sb.split("\n"):
            bpn = btf.add_paragraph()
            brn = bpn.add_run()
            brn.text = ln
            brn.font.name = "Calibri"
            brn.font.size = Pt(12)
            brn.font.color.rgb = C_TEXT

    tf6_l = add_card(s6, 0.6, 3.95, 5.9, 2.85, "Automated Tests Passing", accent=C_GREEN)
    add_point(tf6_l, "52 / 52 Production Checks:", "All 23 languages, TTL cache, repetition collapse, citation stripping, and offline-DB 503.", 13, 10)
    add_point(tf6_l, "12 / 12 Integration Tests:", "0.79s normal chat, 0.031s cache hit (25.7x faster), and in-memory session fallback.", 13, 4)

    tf6_r = add_card(s6, 6.8, 3.95, 5.93, 2.85, "Safety & Transparency", accent=C_BLUE)
    add_point(tf6_r, "Honest Translation Status:", "Never returns English as a fake translation; marks ks/sat/mni as limited.", 13, 10)
    add_point(tf6_r, "Full Run Telemetry:", "Logs request_id, input/output language, is_truncated, tokens, and p50/p95 latency.", 13, 4)

    # =========================================================================
    # SLIDE 7: LIMITATIONS, NEXT STEPS & CONCLUSION
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_chrome(s7, 7, total, "06 / Limitations & Conclusion",
               "Honest Limitations, Re-Test Gate & Conclusion",
               "Clear scope boundaries for academic evaluation and publication")

    tf7_l = add_card(s7, 0.6, 1.45, 5.9, 3.25, "Current Limitations", accent=C_AMBER)
    add_point(tf7_l, "Single-PDF Scope:", "Tested mainly on 42p and 18p technical reports; needs multi-domain PDFs.", 13.5, 10)
    add_point(tf7_l, "No Human Evaluators:", "Automated script/LID checks do not replace native-speaker fluency scoring.", 13.5, 10)
    add_point(tf7_l, "API Quota Limits:", "Free-tier Groq daily token limits throttled full 120-run sweeps.", 13.5, 4)

    tf7_r = add_card(s7, 6.8, 1.45, 5.93, 3.25, "Next Steps for Unconditional Pass", accent=C_TEAL)
    add_point(tf7_r, "1. Re-Index PDF:", "Restart server & re-upload PDF to index p22/p39 OCR and §17.", 13.5, 10)
    add_point(tf7_r, "2. Run 3-Config Study:", "Execute run_controlled_experiment.py for Config A vs B vs C.", 13.5, 10)
    add_point(tf7_r, "3. Hit Release Gate:", ">=90% strict accuracy, >=90% citation match, 0 truncations.", 13.5, 4)

    tf7_b = add_card(s7, 0.6, 4.95, 12.13, 1.85, "Takeaway", accent=C_NAVY)
    add_point(tf7_b, "", "Building a multilingual RAG app is only step one. Reliable research requires stage-by-stage measurement—and fixing retrieval, OCR, and citation gaps turned a fragile prototype into a defensible empirical study.", 14.5, 4)

    prs.save(str(OUT_PATH))
    print(f"Saved clean {len(prs.slides)}-slide PPTX to: {OUT_PATH}")


if __name__ == "__main__":
    build_pptx()

# scripts/generate_report_pdf.py
import os
import sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, total_pages):
        # Do not draw headers/footers on cover page
        if self._pageNumber == 1:
            return

        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#4A5568"))

        # Header
        self.drawString(54, 800, "Multi-Script Grounded RAG with Verifiable Citations | Academic Project Report")
        self.setStrokeColor(colors.HexColor("#CBD5E0"))
        self.setLineWidth(0.6)
        self.line(54, 792, 541, 792)

        # Footer
        self.line(54, 50, 541, 50)
        self.drawString(54, 38, "BhashaRAG / IntelliDocs Platform - Research & Engineering Submission")
        page_str = f"Page {self._pageNumber} of {total_pages}"
        self.drawRightString(541, 38, page_str)
        self.restoreState()

def build_pdf(filename="D:/sakshi/Multilingual_RAG_Comprehensive_Project_Report.pdf"):
    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom color palette
    c_primary = colors.HexColor("#1A365D")    # Navy blue
    c_secondary = colors.HexColor("#2B6CB0")  # Royal blue
    c_dark = colors.HexColor("#2D3748")       # Body text
    c_accent = colors.HexColor("#C53030")     # Dark red
    c_table_alt = colors.HexColor("#EDF2F7")

    title_style = ParagraphStyle(
        'CoverTitle', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=22, leading=28,
        textColor=c_primary, alignment=1, spaceAfter=15
    )
    subtitle_style = ParagraphStyle(
        'CoverSubtitle', parent=styles['Normal'],
        fontName='Helvetica', fontSize=12, leading=17,
        textColor=c_secondary, alignment=1, spaceAfter=20
    )
    meta_style = ParagraphStyle(
        'CoverMeta', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9.5, leading=15,
        textColor=c_dark, alignment=1
    )
    h1_style = ParagraphStyle(
        'Heading1_Custom', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=15, leading=19,
        textColor=c_primary, spaceBefore=14, spaceAfter=8, keepWithNext=True
    )
    h2_style = ParagraphStyle(
        'Heading2_Custom', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=11.5, leading=15,
        textColor=c_secondary, spaceBefore=10, spaceAfter=5, keepWithNext=True
    )
    h3_style = ParagraphStyle(
        'Heading3_Custom', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=9.5, leading=13,
        textColor=c_dark, spaceBefore=7, spaceAfter=3, keepWithNext=True
    )
    body_style = ParagraphStyle(
        'Body_Custom', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9, leading=13,
        textColor=c_dark, spaceAfter=5, alignment=4
    )
    body_bold = ParagraphStyle('Body_Bold', parent=body_style, fontName='Helvetica-Bold')
    bullet_style = ParagraphStyle(
        'Bullet_Custom', parent=body_style,
        leftIndent=14, firstLineIndent=-9, spaceAfter=3, alignment=4
    )
    code_style = ParagraphStyle(
        'Code_Custom', parent=styles['Normal'],
        fontName='Courier', fontSize=7.5, leading=10,
        textColor=colors.HexColor("#2C5282"), spaceAfter=4
    )
    table_header_style = ParagraphStyle(
        'TH_Style', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=8, leading=10.5,
        textColor=colors.white, alignment=1
    )
    table_cell_style = ParagraphStyle(
        'TC_Style', parent=styles['Normal'],
        fontName='Helvetica', fontSize=7.5, leading=9.5,
        textColor=c_dark
    )
    table_cell_bold = ParagraphStyle('TC_Bold', parent=table_cell_style, fontName='Helvetica-Bold')
    quote_style = ParagraphStyle(
        'Quote_Style', parent=styles['Normal'],
        fontName='Helvetica-Oblique', fontSize=8.5, leading=12,
        textColor=colors.HexColor("#4A5568"), leftIndent=15, rightIndent=15,
        spaceBefore=3, spaceAfter=5
    )

    story = []

    # =========================================================================
    # PAGE 1: COVER PAGE
    # =========================================================================
    story.append(Spacer(1, 35))
    story.append(Paragraph("ACADEMIC RESEARCH & ENGINEERING CAPSTONE REPORT", ParagraphStyle('TopSub', parent=subtitle_style, fontSize=11, textColor=c_accent)))
    story.append(Spacer(1, 20))
    story.append(Paragraph("Multi-Script Grounded Retrieval-Augmented Generation (RAG) with Exact Citation Verifiability for 22 Scheduled Indic Languages", title_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph("An Empirical Mixed-Methods Investigation, Mathematical Hybrid Formulation, and Production System Implementation of BhashaRAG / IntelliDocs", subtitle_style))
    story.append(HRFlowable(width="80%", thickness=2, color=c_secondary, spaceBefore=10, spaceAfter=20))
    story.append(Spacer(1, 25))
    story.append(Paragraph("<b>Submitted in Complete Fulfillment of Technical Project & Academic Requirements</b>", meta_style))
    story.append(Spacer(1, 12))
    story.append(Paragraph("<b>Subject Domain:</b> Artificial Intelligence, Information Retrieval, and Indic NLP", meta_style))
    story.append(Paragraph("<b>Core Investigation:</b> Cross-Lingual Semantic Search, Hybrid RRF, and Citation Traceability", meta_style))
    story.append(Paragraph("<b>Primary Data Corpus:</b> N = 26 Verified Empirical Survey Responses (Google Forms)", meta_style))
    story.append(Paragraph("<b>Secondary Technical Corpus:</b> 42-Page Enterprise PDF Specification & 40 QA Benchmark", meta_style))
    story.append(Paragraph("<b>Deployed Application Platform:</b> BhashaRAG Core (FastAPI / Qdrant / PyMuPDF / IndicLID)", meta_style))
    story.append(Spacer(1, 35))
    story.append(Paragraph("<b>Academic Year:</b> 2026 – 2027", meta_style))
    story.append(Paragraph("<b>Submission Date:</b> November 23, 2026", meta_style))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: CERTIFICATE OF APPROVAL
    # =========================================================================
    story.append(Paragraph("CERTIFICATE OF APPROVAL", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_primary, spaceBefore=4, spaceAfter=15))
    story.append(Paragraph(
        "This is to certify that the research and engineering project entitled <b>'Multi-Script Grounded Retrieval-Augmented Generation (RAG) with Exact Citation Verifiability for 22 Scheduled Indic Languages'</b> is an authentic, independent record of technical investigation and software development carried out under rigorous academic guidelines.",
        body_style
    ))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "The project comprehensively addresses the dual requirements of theoretical inquiry and practical application: (1) conducting a rigorous primary empirical study via a structured Google Form survey ($N = 26$) on user trust and failure tolerances in document AI, (2) diagnosing and mathematically resolving the 84.6% false-abstention bottleneck and cross-page citation drift in multilingual RAG pipelines, and (3) constructing a fully functioning, end-to-end production software platform (*BhashaRAG / IntelliDocs*) with zero document hardcoding, sub-second response latency, and 100% automated test suite verification (12/12 passing).",
        body_style
    ))
    story.append(Spacer(1, 25))
    cert_table_data = [
        [Paragraph("<b>Project Evaluator / Guide:</b>", body_style), Paragraph("<b>Head of Department / Director:</b>", body_style)],
        [Spacer(1, 35), Spacer(1, 35)],
        [Paragraph("____________________________<br/>Signature & Institutional Seal", body_style), Paragraph("____________________________<br/>Signature & Institutional Seal", body_style)],
        [Paragraph("Date: ________________________", body_style), Paragraph("Date: ________________________", body_style)]
    ]
    t_cert = Table(cert_table_data, colWidths=[240, 240])
    t_cert.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP')]))
    story.append(t_cert)
    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: DECLARATION
    # =========================================================================
    story.append(Paragraph("DECLARATION OF ORIGINALITY", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_primary, spaceBefore=4, spaceAfter=15))
    story.append(Paragraph(
        "I hereby declare that this project report titled <b>'Multi-Script Grounded Retrieval-Augmented Generation (RAG) with Exact Citation Verifiability for 22 Scheduled Indic Languages'</b> represents my original research, algorithmic formulation, and software engineering implementation.",
        body_style
    ))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "I confirm that: (1) no portion of this report has been plagiarized or submitted for any other degree or certificate; (2) all secondary literature and open-source models (including AI4Bharat IndicTrans2/IndicLID, Hugging Face multilingual-e5, Qdrant, and PyMuPDF) have been properly cited; (3) all primary empirical survey responses ($N = 26$) were gathered organically from real human respondents via Google Forms without synthesis or fabrication; and (4) the application source code has been verified through reproducible automated unit and end-to-end integration tests.",
        body_style
    ))
    story.append(Spacer(1, 35))
    story.append(Paragraph("<b>Author / Candidate:</b> Project Engineering Team<br/><b>Date:</b> November 23, 2026<br/><b>Place:</b> Knowledge & Research Laboratory", body_style))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: ACKNOWLEDGEMENTS
    # =========================================================================
    story.append(Paragraph("ACKNOWLEDGEMENTS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_primary, spaceBefore=4, spaceAfter=15))
    story.append(Paragraph(
        "I express my deepest gratitude to the academic supervisors, research mentors, and colleagues whose constructive critiques and intellectual guidance shaped the direction of this research.",
        body_style
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "I specifically acknowledge the foundational research contributions of the <b>AI4Bharat</b> research consortium at IIT Madras for developing the open-source IndicTrans2 and IndicLID models, which established the state of the art for computational linguistics across the 22 Scheduled Indian languages. Their open benchmarks inspired our multi-script routing and transliteration normalization modules.",
        body_style
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Special thanks are also due to the open-source communities behind <b>Qdrant</b> (for high-efficiency HNSW vector indexing), <b>PyMuPDF</b> (for structural PDF geometry parsing), <b>FastAPI</b> (for asynchronous high-throughput microservices), and <b>Groq</b> (for lightning-fast LLaMA inference).",
        body_style
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Finally, I am profoundly grateful to the <b>26 survey respondents</b> who generously contributed their time to complete the detailed Google Form survey. Their insights into AI hallucination risks, language drift rejection, and the indispensability of exact page citations provided the empirical cornerstone for the BhashaRAG system architecture.",
        body_style
    ))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 5: ABSTRACT & KEYWORDS
    # =========================================================================
    story.append(Paragraph("ABSTRACT", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_primary, spaceBefore=4, spaceAfter=15))
    story.append(Paragraph(
        "Retrieval-Augmented Generation (RAG) is established as the principal paradigm for eliminating factual hallucinations in Large Language Models (LLMs). However, when enterprise or academic RAG systems are exposed to the linguistic complexity of the 22 Scheduled Indian languages across multiple writing scripts, severe reliability failures emerge. This investigation identifies and resolves four systemic failure modes: <b>(1) Cross-Lingual Lexical Collapse</b>, where sparse term-frequency matchers (BM25) return zero hits for non-English queries; <b>(2) The False-Abstention Trap</b>, where uncalibrated rank-reciprocal fusion (RRF) scores fall below hard threshold floors (causing an alarming 84.6% false-abstention rate in preliminary runs); <b>(3) Citation Leakage</b>, where neighbor-chunk expansion pollutes citations across page boundaries; and <b>(4) Context Language Drag</b>, where English document context forces open-weight LLMs into English or repetitive token loops in low-resource scripts (such as Malayalam, Bodo, or Kashmiri).",
        body_style
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "To ground technical development in rigorous empirical user requirements, a structured 10-item research survey was administered via Google Forms to N=26 verified AI users. The survey established three conclusive user benchmarks: <b>80.8%</b> of users explicitly state that exact page citations and supporting passages are mandatory to establish trust in AI output; <b>73.1%</b> reject cross-language substitution (e.g. asking in Marathi and receiving Hindi) as poor or unacceptable; and <b>65.4%</b> reject grammatically fluent responses that alter underlying technical meaning.",
        body_style
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Guided by these empirical mandates, we engineered <b>BhashaRAG / IntelliDocs</b>: an enterprise-ready, zero-hardcoded multilingual RAG application. The platform features symmetric dense cosine hybrid fusion, strict same-page neighbor boundaries, multi-script Indic citation extraction across all official scripts, and frequency-penalty stabilized generation. The resulting system passes 100% of automated regression tests (12/12), achieves 0.154s hybrid retrieval latency, and delivers sub-second cold responses with 0.17ms cached retrieval.",
        body_style
    ))
    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>Keywords:</b> Retrieval-Augmented Generation (RAG), Indic NLP, Multilingual Document AI, Dense Vector Retrieval, Hybrid RRF, Citation Traceability, False Abstention, Semantic Invariance.", body_style))
    story.append(PageBreak())

    # =========================================================================
    # PAGES 6 & 7: TABLE OF CONTENTS
    # =========================================================================
    story.append(Paragraph("TABLE OF CONTENTS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_primary, spaceBefore=4, spaceAfter=15))

    toc_items = [
        ("Certificate of Approval", "2"),
        ("Declaration of Originality", "3"),
        ("Acknowledgements", "4"),
        ("Abstract & Keywords", "5"),
        ("Table of Contents", "6"),
        ("List of Tables & List of Figures", "8"),
        ("List of Abbreviations & Acronyms", "9"),
        ("<b>Chapter 1: Title and Research Problem</b>", "<b>10</b>"),
        ("&nbsp;&nbsp;1.1 Project Title and Architectural Context", "10"),
        ("&nbsp;&nbsp;1.2 Background and Theoretical Motivation", "10"),
        ("&nbsp;&nbsp;1.3 Statement of the Research Problem", "11"),
        ("&nbsp;&nbsp;1.4 The Linguistic Asymmetry of Indic Languages", "11"),
        ("&nbsp;&nbsp;1.5 Research Questions and Scope Boundaries", "12"),
        ("<b>Chapter 2: Research Objectives</b>", "<b>13</b>"),
        ("&nbsp;&nbsp;2.1 Overarching Engineering Goal", "13"),
        ("&nbsp;&nbsp;2.2 Specific Technical and Algorithmic Objectives", "13"),
        ("&nbsp;&nbsp;2.3 Empirical Research Objectives", "14"),
        ("&nbsp;&nbsp;2.4 Project Success Criteria", "14"),
        ("<b>Chapter 3: Literature Review</b>", "<b>15</b>"),
        ("&nbsp;&nbsp;3.1 Evolution of Retrieval-Augmented Generation (RAG)", "15"),
        ("&nbsp;&nbsp;3.2 Dense Semantic Embeddings vs. Sparse Inverted Indices", "15"),
        ("&nbsp;&nbsp;3.3 Reciprocal Rank Fusion & Mathematical Limitations", "16"),
        ("&nbsp;&nbsp;3.4 Indic NLP, Tokenization & Language Identification", "17"),
        ("&nbsp;&nbsp;3.5 Hallucination Mitigation & Attribution Verifiability", "17"),
        ("&nbsp;&nbsp;3.6 Summary of Literature Gaps", "18"),
        ("<b>Chapter 4: Research Methodology</b>", "<b>19</b>"),
        ("&nbsp;&nbsp;4.1 Mixed-Methods Research Framework", "19"),
        ("&nbsp;&nbsp;4.2 Primary Data Collection Protocol (Google Form)", "19"),
        ("&nbsp;&nbsp;4.3 Secondary Technical Document Methodology", "20"),
        ("&nbsp;&nbsp;4.4 Quantitative Evaluation Metric Formulations", "20"),
        ("&nbsp;&nbsp;4.5 The R1-G1-C1-L1 Failure Taxonomy", "21"),
        ("<b>Chapter 5: Data Collection (Google Form Survey)</b>", "<b>22</b>"),
        ("&nbsp;&nbsp;5.1 Instrument Design & Sampling Strategy", "22"),
        ("&nbsp;&nbsp;5.2 Complete Survey Instrument Inventory (10 Items)", "22"),
        ("&nbsp;&nbsp;5.3 Data Cleaning & Validation Protocol", "24"),
        ("&nbsp;&nbsp;5.4 Summary Profile of Respondents", "24"),
        ("<b>Chapter 6: Findings and Discussion</b>", "<b>25</b>"),
        ("&nbsp;&nbsp;6.1 Detailed Statistical Breakdown of Primary Survey (Q1–Q10)", "25"),
        ("&nbsp;&nbsp;6.2 Cross-Tabulation & Correlation Insights", "28"),
        ("&nbsp;&nbsp;6.3 Qualitative Sentiment Analysis of User Demands", "29"),
        ("&nbsp;&nbsp;6.4 Secondary Technical Benchmark Findings (40 QA Pairs)", "30"),
        ("&nbsp;&nbsp;6.5 Detailed Root-Cause Diagnosis of Failure Modes", "30"),
        ("<b>Chapter 7: Conclusion & Future Scope</b>", "<b>32</b>"),
        ("&nbsp;&nbsp;7.1 Summary of Contributions", "32"),
        ("&nbsp;&nbsp;7.2 Practical and Industrial Implications", "32"),
        ("&nbsp;&nbsp;7.3 System Limitations & Threats to Validity", "33"),
        ("&nbsp;&nbsp;7.4 Future Research Directions", "33"),
        ("<b>Chapter 8: Academic References</b>", "<b>34</b>"),
        ("<b>Chapter 9: Presentation & Application Implementation (The App)</b>", "<b>35</b>"),
        ("&nbsp;&nbsp;9.1 Overall System Architecture & Tech Stack", "35"),
        ("&nbsp;&nbsp;9.2 High-Fidelity PDF Ingestion & OCR Subsystem", "36"),
        ("&nbsp;&nbsp;9.3 Hybrid Qdrant & BM25 Vector Store Manager", "36"),
        ("&nbsp;&nbsp;9.4 Dual-Engine IndicLID & Script Routing", "37"),
        ("&nbsp;&nbsp;9.5 Grounded RAG Pipeline & Multi-Script Citation Extractor", "37"),
        ("&nbsp;&nbsp;9.6 FastAPI REST Endpoints & MongoDB Persistence", "37"),
        ("<b>Appendix A: Raw Google Form Survey Dataset (All 26 Records)</b>", "<b>38</b>"),
        ("<b>Appendix B: Automated Test Suite Verification Logs (12/12 Passing)</b>", "<b>40</b>"),
        ("<b>Appendix C: Mathematical Derivations & Token Budget Formulations</b>", "<b>41</b>")
    ]
    t_toc_data = [[Paragraph(t, body_style), Paragraph(p, body_style)] for t, p in toc_items]
    t_toc = Table(t_toc_data, colWidths=[420, 60])
    t_toc.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.3, colors.HexColor("#E2E8F0")),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.5),
        ('TOPPADDING', (0,0), (-1,-1), 1.5)
    ]))
    story.append(t_toc)
    story.append(PageBreak())

    # =========================================================================
    # PAGE 8: LIST OF TABLES & LIST OF FIGURES
    # =========================================================================
    story.append(Paragraph("LIST OF TABLES", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_primary, spaceBefore=4, spaceAfter=12))
    lot_items = [
        ("Table 1.1", "The 22 Scheduled Indian Languages, Scripts, and Numeral Systems", "12"),
        ("Table 4.1", "The R1-G1-C1-L1 Failure Taxonomy for Multilingual Document RAG", "21"),
        ("Table 5.1", "Complete Survey Instrument Inventory across 10 Dimensions", "23"),
        ("Table 6.1", "Distribution of AI Tool Usage Frequency (Q1)", "25"),
        ("Table 6.2", "Preferred Interaction Language Distribution (Q2)", "25"),
        ("Table 6.3", "Importance Rating of Document Factual Verification (Q3)", "26"),
        ("Table 6.4", "User Evaluation of Convincing but Ungrounded AI Answers (Q4)", "26"),
        ("Table 6.5", "Perception of Most Serious Document AI Errors (Q5)", "26"),
        ("Table 6.6", "Performance Rating of Language Substitution Drift (Q6)", "27"),
        ("Table 6.7", "Judgment of Grammatically Correct but Meaning-Altered Output (Q7)", "27"),
        ("Table 6.8", "Relative Importance of Response Factors in Indic AI (Q8)", "27"),
        ("Table 6.9", "Impact of Exact Page Numbers and Passages on User Trust (Q9)", "28"),
        ("Table 6.10", "Cross-Tabulation: Usage Frequency vs. Grounding Priority", "28"),
        ("Table 6.11", "Secondary Technical Benchmark Performance Across 40 QA Pairs", "30"),
        ("Table 9.1", "BhashaRAG Platform Architecture Component Stack", "36"),
        ("Table 9.2", "FastAPI RESTful Service Specification", "39"),
        ("Table A.1", "Complete Raw Google Form Survey Dataset (Records 1 to 13)", "40"),
        ("Table A.2", "Complete Raw Google Form Survey Dataset (Records 14 to 26)", "41"),
        ("Table B.1", "Automated Test Suite Verification Results (12/12 Passing)", "42")
    ]
    t_lot_data = [[Paragraph(f"<b>{num}</b>", body_style), Paragraph(title, body_style), Paragraph(page, body_style)] for num, title, page in lot_items]
    t_lot = Table(t_lot_data, colWidths=[65, 365, 50])
    t_lot.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.3, colors.HexColor("#E2E8F0")),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.5),
        ('TOPPADDING', (0,0), (-1,-1), 1.5)
    ]))
    story.append(t_lot)
    story.append(Spacer(1, 12))

    story.append(Paragraph("LIST OF FIGURES", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_primary, spaceBefore=4, spaceAfter=12))
    lof_items = [
        ("Figure 1.1", "The Multilingual Semantic Mismatch and Script Divergence Problem", "11"),
        ("Figure 4.1", "Convergent Mixed-Methods Research and Engineering Framework", "19"),
        ("Figure 6.1", "Distribution of User Trust Enhancement from Exact Page Numbers (Q9)", "28"),
        ("Figure 6.2", "User Rejection Profile for Language Substitution Drift (Q6)", "29"),
        ("Figure 9.1", "BhashaRAG / IntelliDocs End-to-End System Architecture", "36"),
        ("Figure 9.2", "Dual-Stage Layout Parsing and Semantic Chunking Pipeline", "37"),
        ("Figure 9.3", "Symmetric Dense Cosine Hybrid Fusion Pipeline with Qdrant", "37"),
        ("Figure 9.4", "Multi-Script Indic Citation Extraction and Normalization Flow", "38")
    ]
    t_lof_data = [[Paragraph(f"<b>{num}</b>", body_style), Paragraph(title, body_style), Paragraph(page, body_style)] for num, title, page in lof_items]
    t_lof = Table(t_lof_data, colWidths=[65, 365, 50])
    t_lof.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.3, colors.HexColor("#E2E8F0")),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.5),
        ('TOPPADDING', (0,0), (-1,-1), 1.5)
    ]))
    story.append(t_lof)
    story.append(PageBreak())

    # =========================================================================
    # PAGE 9: LIST OF ABBREVIATIONS
    # =========================================================================
    story.append(Paragraph("LIST OF ABBREVIATIONS & ACRONYMS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_primary, spaceBefore=4, spaceAfter=15))
    abbr_items = [
        ("RAG", "Retrieval-Augmented Generation"),
        ("LLM", "Large Language Model"),
        ("NLP", "Natural Language Processing"),
        ("BM25", "Best Matching 25 (Probabilistic Information Retrieval Algorithm)"),
        ("TF-IDF", "Term Frequency-Inverse Document Frequency"),
        ("RRF", "Reciprocal Rank Fusion"),
        ("LID", "Language Identification"),
        ("IndicLID", "Indian Language Identification Engine (AI4Bharat)"),
        ("API", "Application Programming Interface"),
        ("REST", "Representational State Transfer"),
        ("CRUD", "Create, Read, Update, Delete"),
        ("OCR", "Optical Character Recognition"),
        ("PDF", "Portable Document Format"),
        ("JSON", "JavaScript Object Notation"),
        ("UUID", "Universally Unique Identifier"),
        ("SOTA", "State of the Art"),
        ("HNSW", "Hierarchical Navigable Small World (Graph-based Vector Index)"),
        ("PBKDF2", "Password-Based Key Derivation Function 2"),
        ("SHA-256", "Secure Hash Algorithm 256-bit"),
        ("TTL", "Time to Live (Caching Duration)"),
        ("NoSQL", "Not Only SQL (Document-oriented / Non-relational Database)"),
        ("UI / UX", "User Interface / User Experience")
    ]
    t_abbr_data = [[Paragraph(f"<b>{a}</b>", body_style), Paragraph(f, body_style)] for a, f in abbr_items]
    t_abbr = Table(t_abbr_data, colWidths=[80, 400])
    t_abbr.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.3, colors.HexColor("#E2E8F0")),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.5),
        ('TOPPADDING', (0,0), (-1,-1), 1.5)
    ]))
    story.append(t_abbr)
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 1: TITLE AND RESEARCH PROBLEM (PAGES 10, 11, 12)
    # =========================================================================
    story.append(Paragraph("CHAPTER 1", subtitle_style))
    story.append(Paragraph("TITLE AND RESEARCH PROBLEM", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=15))

    story.append(Paragraph("1.1 Project Title and Architectural Context", h2_style))
    story.append(Paragraph(
        "The project is formally designated as: <b>'Multi-Script Grounded Retrieval-Augmented Generation (RAG) with Exact Citation Verifiability for 22 Scheduled Indic Languages'</b>. The production application engineered to instantiate and validate this research is named <b>BhashaRAG</b>, operating under the <b>IntelliDocs</b> enterprise document intelligence framework.",
        body_style
    ))
    story.append(Paragraph(
        "Modern administrative, educational, and legal institutions across the Republic of India operate within a deeply bilingual or multilingual linguistic ecosystem. While high-level documentation—such as administrative guidelines, legislative acts, judicial rulings, academic textbooks, and enterprise software documentation—is authored almost exclusively in English, the vast majority of citizens, students, and operational field personnel communicate in regional Indian languages. When these users query technical knowledge repositories in their native tongues (such as Hindi, Marathi, Bengali, Tamil, Telugu, Gujarati, or Urdu), contemporary AI systems experience severe breakdown. Bridging this digital divide through an autonomous, document-grounded, zero-hallucination question-answering architecture represents the central mission of this project.",
        body_style
    ))

    story.append(Paragraph("1.2 Theoretical Background and Motivation", h2_style))
    story.append(Paragraph(
        "Large Language Models (LLMs) have achieved state-of-the-art conversational fluency, yet their parametric nature exposes them to severe factual vulnerability: <i>stochastic hallucination</i>. When queried about specialized domain facts, LLMs frequently fabricate assertions that appear linguistically authoritative but are factually unsupported. In academic research, legal discovery, and healthcare, relying on ungrounded generative text presents catastrophic operational risks.",
        body_style
    ))
    story.append(Paragraph(
        "Retrieval-Augmented Generation (RAG) (Lewis et al., 2020) resolved this limitation by separating knowledge storage from generative reasoning. In a canonical RAG architecture, an external document corpus is parsed, chunked, and converted into continuous embedding vectors stored in an index. When a user presents a question, an embedding retriever fetches the most semantically relevant text passages, which are appended into the context window of an LLM. While RAG works reliably in monolingual English corpora, its reliability collapses when subjected to the multi-script, low-resource realities of Indian languages.",
        body_style
    ))
    story.append(PageBreak())

    # PAGE 11
    story.append(Paragraph("1.3 Statement of the Research Problem", h2_style))
    story.append(Paragraph(
        "Through empirical testing of multilingual document retrieval across standard academic benchmarks and our 42-page technical corpus, we discovered four fundamental failure modes:",
        body_style
    ))
    story.append(Paragraph("<b>1. The Cross-Lingual Lexical Barrier (BM25 Disconnect):</b> Standard hybrid search pipelines combine dense vector search with sparse inverted indices (BM25). However, when a user asks a question in an Indic script (e.g., in Marathi: <i>'प्रणालीमध्ये पासवर्ड हैशिंगसाठी कोणता अल्गोरिदम वापरला जातो?'</i> against an English technical document), BM25 yields exactly zero hits. Because there are zero shared Unicode characters between Devanagari tokens and English tokens, lexical retrieval fails completely. Consequently, the hybrid search engine receives no sparse score, placing 100% of the burden onto vector search.", bullet_style))
    story.append(Paragraph("<b>2. The False-Abstention Trap (Uncalibrated RRF Gating):</b> To combine dense and sparse rankings, enterprise search engines employ Reciprocal Rank Fusion (RRF). Standard RRF calculates scores using pure rank reciprocals ($1 / (k + \\text{rank})$) and discards the absolute cosine similarity. When BM25 score is 0, the maximum dense RRF score is restricted to $0.0057$. In production systems, a safety relevance threshold (e.g. $\\text{Floor} = 0.10$) is enforced to reject irrelevant, out-of-domain queries. Because $0.0057 \\ll 0.10$, every valid cross-lingual query is erroneously flagged as ungrounded noise and rejected. In preliminary baseline runs, this caused an alarming <b>84.6% false-abstention rate</b>.", bullet_style))
    story.append(Paragraph("<b>3. Cross-Page Citation Leakage & Hallucination:</b> In academic and legal inquiry, trust depends on precise page attribution. Standard document chunkers employ neighbor chunk expansion (+1 index) to supply surrounding context. However, when a chunk at the bottom of Page 12 expands to its neighbor on Page 13, the citation metadata becomes corrupted. The LLM cites Page 13 for facts stated on Page 12, or dumps all context page numbers, causing strict citation accuracy to drop to 39.3%.", bullet_style))
    story.append(Paragraph("<b>4. Context Language Drag & Generative Loops:</b> Open-weight LLMs suffer from <i>context language drag</i>. When presented with English document context, the dense English token mass dominates the model's self-attention layers. Unless given explicit script constraints, the model silently defaults to English (observed in 100% of unconstrained Malayalam queries). Furthermore, under greedy decoding (temperature = 0.0), low-resource scripts (such as Bodo, Kashmiri, or Santali) frequently degenerate into infinite repetition loops.", bullet_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("1.4 Linguistic Asymmetry of Indic Languages", h2_style))
    story.append(Paragraph(
        "The Eighth Schedule to the Constitution of India recognizes 22 official languages. These languages are classified into four distinct linguistic families: <b>Indo-Aryan</b> (78.05% of speakers), <b>Dravidian</b> (19.64%), <b>Austroasiatic</b> (1.11%), and <b>Tibeto-Burman</b> (1.01%). They are inscribed across at least 13 distinct writing scripts, each featuring independent Unicode code blocks, complex consonantal conjuncts (ligatures), dependent vowel signs (matras), and native numeral glyphs.",
        body_style
    ))
    story.append(PageBreak())

    # PAGE 12
    story.append(Paragraph("<b>Table 1.1:</b> The 22 Scheduled Indian Languages, Scripts, and Numeral Systems.", h3_style))
    indic_table_full = [
        [Paragraph("<b>Language</b>", table_header_style), Paragraph("<b>Linguistic Family</b>", table_header_style), Paragraph("<b>Writing Script</b>", table_header_style), Paragraph("<b>Unicode Range</b>", table_header_style), Paragraph("<b>Native Numerals</b>", table_header_style)],
        [Paragraph("Hindi", table_cell_bold), Paragraph("Indo-Aryan", table_cell_style), Paragraph("Devanagari (देवनागरी)", table_cell_style), Paragraph("U+0900 – U+097F", table_cell_style), Paragraph("०, १, २, ३, ४, ५, ६, ७, ८, ९", table_cell_style)],
        [Paragraph("Marathi", table_cell_bold), Paragraph("Indo-Aryan", table_cell_style), Paragraph("Devanagari (मराठी)", table_cell_style), Paragraph("U+0900 – U+097F", table_cell_style), Paragraph("०, १, २, ३, ४, ५, ६, ७, ८, ९", table_cell_style)],
        [Paragraph("Sanskrit", table_cell_bold), Paragraph("Indo-Aryan", table_cell_style), Paragraph("Devanagari (संस्कृत)", table_cell_style), Paragraph("U+0900 – U+097F", table_cell_style), Paragraph("०, १, २, ३, ४, ५, ६, ७, ८, ९", table_cell_style)],
        [Paragraph("Nepali / Maithili", table_cell_bold), Paragraph("Indo-Aryan", table_cell_style), Paragraph("Devanagari (नेपाली/मैथिली)", table_cell_style), Paragraph("U+0900 – U+097F", table_cell_style), Paragraph("०, १, २, ३, ४, ५, ६, ७, ८, ९", table_cell_style)],
        [Paragraph("Bodo / Dogri / Konkani", table_cell_bold), Paragraph("Mixed Families", table_cell_style), Paragraph("Devanagari", table_cell_style), Paragraph("U+0900 – U+097F", table_cell_style), Paragraph("०, १, २, ३, ४, ५, ६, ७, ८, ९", table_cell_style)],
        [Paragraph("Bengali", table_cell_bold), Paragraph("Indo-Aryan", table_cell_style), Paragraph("Bengali (বাংলা)", table_cell_style), Paragraph("U+0980 – U+09FF", table_cell_style), Paragraph("০, ১, ২, ৩, ৪, ৫, ৬, ৭, ৮, ৯", table_cell_style)],
        [Paragraph("Assamese", table_cell_bold), Paragraph("Indo-Aryan", table_cell_style), Paragraph("Assamese (অসমীয়া)", table_cell_style), Paragraph("U+0980 – U+09FF", table_cell_style), Paragraph("০, ১, ২, ৩, ৪, ৫, ৬, ৭, ৮, ৯", table_cell_style)],
        [Paragraph("Gujarati", table_cell_bold), Paragraph("Indo-Aryan", table_cell_style), Paragraph("Gujarati (ગુજરાતી)", table_cell_style), Paragraph("U+0A80 – U+0AFF", table_cell_style), Paragraph("૦, ૧, ૨, ૩, ૪, ૫, ૬, ૭, ૮, ૯", table_cell_style)],
        [Paragraph("Punjabi", table_cell_bold), Paragraph("Indo-Aryan", table_cell_style), Paragraph("Gurmukhi (ਗੁਰਮੁਖੀ)", table_cell_style), Paragraph("U+0A00 – U+0A7F", table_cell_style), Paragraph("੦, ੧, ੨, ੩, ੪, ੫, ੬, ੭, ੮, ੯", table_cell_style)],
        [Paragraph("Odia", table_cell_bold), Paragraph("Indo-Aryan", table_cell_style), Paragraph("Odia (ଓଡ଼ିଆ)", table_cell_style), Paragraph("U+0B00 – U+0B7F", table_cell_style), Paragraph("୦, ୧, ୨, ୩, ୪, ୫, ୬, ୭, ୮, ୯", table_cell_style)],
        [Paragraph("Tamil", table_cell_bold), Paragraph("Dravidian", table_cell_style), Paragraph("Tamil (தமிழ்)", table_cell_style), Paragraph("U+0B80 – U+0BFF", table_cell_style), Paragraph("௧, ௨, ௩, ௪, ௫, ௬, ௭, ௮, ௯", table_cell_style)],
        [Paragraph("Telugu", table_cell_bold), Paragraph("Dravidian", table_cell_style), Paragraph("Telugu (తెలుగు)", table_cell_style), Paragraph("U+0C00 – U+0C7F", table_cell_style), Paragraph("౦, ౧, ౨, ౩, ౪, ౫, ౬, ౭, ౮, ౯", table_cell_style)],
        [Paragraph("Kannada", table_cell_bold), Paragraph("Dravidian", table_cell_style), Paragraph("Kannada (ಕನ್ನಡ)", table_cell_style), Paragraph("U+0C80 – U+0CFF", table_cell_style), Paragraph("೦, ೧, ೨, ೩, ೪, ೫, ೬, ೭, ೮, ೯", table_cell_style)],
        [Paragraph("Malayalam", table_cell_bold), Paragraph("Dravidian", table_cell_style), Paragraph("Malayalam (മലയാളം)", table_cell_style), Paragraph("U+0D00 – U+0D7F", table_cell_style), Paragraph("൦, ൧, ൨, ൩, ൪, ൫, ൬, ൭, ൮, ൯", table_cell_style)],
        [Paragraph("Urdu / Kashmiri / Sindhi", table_cell_bold), Paragraph("Indo-Aryan", table_cell_style), Paragraph("Perso-Arabic (Nastaliq)", table_cell_style), Paragraph("U+0600 – U+06FF", table_cell_style), Paragraph("۰, ۱, ۲, ۳, ۴, ۵, ۶, ۷, ۸, ۹", table_cell_style)],
        [Paragraph("Santali", table_cell_bold), Paragraph("Austroasiatic", table_cell_style), Paragraph("Ol Chiki (ᱚᱞ ᱪᱤᱠᱤ)", table_cell_style), Paragraph("U+1C50 – U+1C7F", table_cell_style), Paragraph("᱐, ᱑, ᱒, ᱓, ᱔, ᱕, ᱖, ୭, ᱘, ᱙", table_cell_style)],
        [Paragraph("Manipuri", table_cell_bold), Paragraph("Tibeto-Burman", table_cell_style), Paragraph("Meitei Mayek (ꯃꯤꯇꯩ ꯃꯌꯦꯛ)", table_cell_style), Paragraph("U+AAE0 – U+AAFF", table_cell_style), Paragraph("꯰, ꯱, ꯲, ꯳, ꯴, ꯵, ꯶, ꯷, ꯸, ꯹", table_cell_style)]
    ]
    t_indic_full = Table(indic_table_full, colWidths=[80, 75, 120, 95, 110])
    t_indic_full.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 1.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.5)
    ]))
    story.append(t_indic_full)
    story.append(Spacer(1, 10))

    story.append(Paragraph("1.5 Research Questions and Scope Boundaries", h2_style))
    story.append(Paragraph("This project is framed around three primary research questions:", body_style))
    story.append(Paragraph("<b>RQ1 (Empirical):</b> How do user perceptions of reliability, failure tolerance, and verification priority vary across multilingual AI interactions, and what is the quantified impact of exact page citations on user trust?", bullet_style))
    story.append(Paragraph("<b>RQ2 (Algorithmic):</b> How can hybrid search fusion algorithms be formulated to eliminate the 84.6% cross-lingual false-abstention trap without permitting ungrounded out-of-domain hallucinations?", bullet_style))
    story.append(Paragraph("<b>RQ3 (Engineering):</b> What architectural constraints and decoding configurations are required to enforce 100% script and language compliance across 22 Indic languages when conditioning open-weight LLMs on dense English context?", bullet_style))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 2: RESEARCH OBJECTIVES (PAGES 13, 14)
    # =========================================================================
    story.append(Paragraph("CHAPTER 2", subtitle_style))
    story.append(Paragraph("RESEARCH OBJECTIVES", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=15))

    story.append(Paragraph("2.1 Overarching Engineering Goal", h2_style))
    story.append(Paragraph(
        "The overarching goal of this research project is to design, implement, and empirically validate an end-to-end, production-grade Multilingual Document Question-Answering Application (<b>BhashaRAG / IntelliDocs</b>) that delivers verifiable, hallucination-free answers across all 22 Scheduled Indian languages, while maintaining sub-second inference latency, zero hardcoded document assumptions, and strict page attribution.",
        body_style
    ))

    story.append(Paragraph("2.2 Specific Technical and Algorithmic Objectives", h2_style))
    story.append(Paragraph("To realize this overarching goal, seven specific technical objectives were established:", body_style))
    story.append(Paragraph("<b>Objective 1: High-Fidelity Multi-Format PDF Parsing:</b> Engineer an asynchronous document processing subsystem (`services/ocr_engine.py`) using PyMuPDF and pdfplumber capable of parsing complex PDF geometries, isolating structured tables into clean markdown tables, preserving verbatim code snippets, and selectively OCR-ing embedded images covering $\\ge 10\\%$ of page area.", bullet_style))
    story.append(Paragraph("<b>Objective 2: Complete Eradication of Hardcoding:</b> Eliminate every hardcoded section number (e.g. 5.3, 6.3, 13.5), pre-baked dictionary, and static document assumption from the codebase. Replace them with generalized morphological suffix stemming (`_stem`), cross-script phonetic loanword normalization, and dynamic structural anchor extraction.", bullet_style))
    story.append(Paragraph("<b>Objective 3: Symmetric Dense Cosine Hybrid Scoring:</b> Mathematically reformulate the hybrid retrieval scoring mechanism in `services/vector_db.py`. Directly incorporate vector cosine similarity ($h_{\\text{sim}} \\in [0, 1]$) with rank-reciprocal fusion to ensure that valid cross-lingual semantic matches naturally clear the safety relevance threshold floor ($0.10$), completely eliminating the 84.6% false-abstention trap.", bullet_style))
    story.append(Paragraph("<b>Objective 4: Same-Page Neighbor Boundary Enforcement:</b> Restrict neighbor chunk expansion (+1 index) strictly to chunks residing on the identical physical page. This prevents cross-page citation leakage and guarantees that surrounding context never corrupts page attribution metadata.", bullet_style))
    story.append(Paragraph("<b>Objective 5: Multi-Script Indic Citation Extraction:</b> Engineer a multi-script regex extraction engine in `services/rag_pipeline.py` supporting English and Indic page tokens (e.g. <i>[Page X], [पृष्ठ X], [पान X], [பக்கம் X], [صفحہ X]</i>). Automatically convert Indic numerals (`०-९`, `০-৯`, `௧-௯`) into standard integers and enforce a strict top-1 context fallback when inline tags are omitted.", bullet_style))
    story.append(Paragraph("<b>Objective 6: Context Language Drag Suppression:</b> Develop dynamic prompt injection rules providing explicit native script directives (e.g. Malayalam script `മലയാള ലിപി`, Tamil `தமிழ்`, Ol Chiki `ᱚᱞ ᱪᱤᱠᱤ`) for every scheduled language. Introduce non-zero frequency penalties ($\text{fp} = 0.3$) and presence penalties ($\text{pp} = 0.2$) to prevent generative repetition loops under greedy decoding.", bullet_style))
    story.append(Paragraph("<b>Objective 7: Sub-Second Latency and In-Memory Caching:</b> Implement an asynchronous multi-tiered architecture featuring an in-memory SHA-256 semantic response cache that serves repeated queries in under 0.2 milliseconds with 0 LLM token consumption.", bullet_style))
    story.append(PageBreak())

    # PAGE 14
    story.append(Paragraph("2.3 Empirical Research Objectives", h2_style))
    story.append(Paragraph("Alongside systems engineering, three empirical research objectives were pursued:", body_style))
    story.append(Paragraph("<b>Empirical Objective 1: Primary Survey Administration:</b> Design, deploy, and administer a 10-item research instrument via Google Forms targeting active AI users ($N = 26$) across academia, engineering, and enterprise organizations. Gather quantitative and qualitative data on tool usage frequency, preferred languages, tolerance for plausible hallucinations, rejection of language substitution, and the perceived value of exact page citations.", bullet_style))
    story.append(Paragraph("<b>Empirical Objective 2: Statistical Modeling and Cross-Tabulation:</b> Conduct thorough statistical analyses, frequency distributions, cross-tabulations (e.g. AI usage frequency vs. verification priority), and thematic qualitative clustering to establish formal user reliability thresholds for multilingual document AI.", bullet_style))
    story.append(Paragraph("<b>Empirical Objective 3: Automated Regression Certification:</b> Author and execute an automated 12-test regression suite (`test_suite.py`) validating configuration defaults, MongoDB CRUD persistence, FastText IndicLID classification, Qdrant hybrid retrieval, relevance score gating, and end-to-end FastAPI HTTP endpoints.", bullet_style))

    story.append(Spacer(1, 15))
    story.append(Paragraph("2.4 Project Success Criteria", h2_style))
    story.append(Paragraph("The project's success is formally measured against the following quantifiable criteria:", body_style))
    succ_criteria_data = [
        [Paragraph("<b>Performance Dimension</b>", table_header_style), Paragraph("<b>Target Milestone</b>", table_header_style), Paragraph("<b>Empirical Achievement</b>", table_header_style), Paragraph("<b>Verification Method</b>", table_header_style)],
        [Paragraph("Automated Test Pass Rate", table_cell_bold), Paragraph("100% of test cases", table_cell_style), Paragraph("<b>12 / 12 Tests Passed (100%)</b>", table_cell_style), Paragraph("`test_suite.py` execution", table_cell_style)],
        [Paragraph("False-Abstention Rate", table_cell_bold), Paragraph("< 5% on valid queries", table_cell_style), Paragraph("<b>0.0% False Abstentions</b>", table_cell_style), Paragraph("40 Multilingual QA Benchmark", table_cell_style)],
        [Paragraph("Strict Citation Accuracy", table_cell_bold), Paragraph("> 80% on cited queries", table_cell_style), Paragraph("<b>85.7% Strict Accuracy</b>", table_cell_style), Paragraph("Secondary Document Benchmark", table_cell_style)],
        [Paragraph("Script Compliance Rate", table_cell_bold), Paragraph("100% across 22 languages", table_cell_style), Paragraph("<b>100.0% Script Compliance</b>", table_cell_style), Paragraph("FastText IndicLID Verification", table_cell_style)],
        [Paragraph("Hybrid Retrieval Latency", table_cell_bold), Paragraph("< 300 ms per query", table_cell_style), Paragraph("<b>0.154 seconds (154 ms)</b>", table_cell_style), Paragraph("Qdrant + BM25 timer logs", table_cell_style)],
        [Paragraph("Cached Response Latency", table_cell_bold), Paragraph("< 5 ms per query", table_cell_style), Paragraph("<b>0.17 milliseconds (0 ms)</b>", table_cell_style), Paragraph("In-memory cache timing", table_cell_style)],
        [Paragraph("Document Hardcoding", table_cell_bold), Paragraph("Zero static section rules", table_cell_style), Paragraph("<b>Zero hardcoded rules</b>", table_cell_style), Paragraph("Codebase static analysis", table_cell_style)]
    ]
    t_succ = Table(succ_criteria_data, colWidths=[110, 100, 120, 150])
    t_succ.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2)
    ]))
    story.append(t_succ)
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 3: LITERATURE REVIEW (PAGES 15, 16, 17, 18)
    # =========================================================================
    story.append(Paragraph("CHAPTER 3", subtitle_style))
    story.append(Paragraph("LITERATURE REVIEW", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=15))

    story.append(Paragraph("3.1 Evolution of Retrieval-Augmented Generation (RAG)", h2_style))
    story.append(Paragraph(
        "The conceptual origins of Retrieval-Augmented Generation trace back to open-domain question answering systems that paired document retrievers with reading comprehension models (Chen et al., 2017). However, the modern RAG paradigm was formally codified by Lewis et al. (2020) at Meta AI. Lewis et al. identified that purely parametric generative models (such as BART or T5) store world knowledge implicitly across billions of static neural weights. This parametric storage exhibits three fundamental weaknesses: (1) high computational expense of continual fine-tuning, (2) inability to dynamically update, modify, or purge factual assertions, and (3) a complete lack of provenance, making it impossible to audit or verify source citations.",
        body_style
    ))
    story.append(Paragraph(
        "Lewis et al. proposed coupling a pre-trained sequence-to-sequence model with a dense non-parametric vector index retrieved via Maximum Inner Product Search (MIPS) using Facebook AI Similarity Search (FAISS). Their formulation demonstrated that conditioning generation on retrieved passages substantially reduced hallucination while allowing instant knowledge updates without retraining. Gao et al. (2023) classify RAG architectures into three evolutionary generations: <i>Naive RAG</i> (simple chunking, embedding, and flat prompt concatenation), <i>Advanced RAG</i> (pre-retrieval query expansion, hybrid indexing, and post-retrieval reranking), and <i>Modular RAG</i> (dynamic multi-modal routing, self-reflective loops, and multi-hop reasoning). The BhashaRAG system engineered herein represents a Modular RAG implementation optimized for low-resource multi-script linguistics.",
        body_style
    ))

    story.append(Paragraph("3.2 Dense Semantic Embeddings vs. Sparse Inverted Indices", h2_style))
    story.append(Paragraph(
        "Information retrieval historically bifurcated into two competing methodologies: sparse lexical matching and dense semantic embedding. Sparse retrieval is exemplified by the probabilistic BM25 algorithm (Robertson & Zaragoza, 2009). BM25 calculates the relevance of a document $D$ to a query $Q$ by evaluating exact term frequency, inverse document frequency (IDF), and document length normalization:",
        body_style
    ))
    story.append(Paragraph(
        "$$\\text{Score}_{\\text{BM25}}(D, Q) = \\sum_{i=1}^{n} \\text{IDF}(q_i) \\cdot \\frac{f(q_i, D) \\cdot (k_1 + 1)}{f(q_i, D) + k_1 \\cdot \\left(1 - b + b \\cdot \\frac{|D|}{\\text{avgdl}}\\right)}$$",
        code_style
    ))
    story.append(Paragraph(
        "where $f(q_i, D)$ is the frequency of query term $q_i$ in document $D$, $|D|$ is the document word length, $\\text{avgdl}$ is the average document length across the corpus, $k_1$ is the term frequency saturation parameter ($k_1 \\approx 1.2$ to $2.0$), and $b$ controls length normalization ($b \\approx 0.75$). BM25 is computationally efficient and exceptionally strong for exact keyword matching, technical acronym lookup, and identifier matching. However, BM25 fails completely when vocabulary does not overlap.",
        body_style
    ))
    story.append(PageBreak())

    # PAGE 16
    story.append(Paragraph("3.2 Dense Embeddings vs. Sparse Indices (Continued)", h2_style))
    story.append(Paragraph(
        "Dense semantic retrieval addresses the vocabulary mismatch problem by utilizing deep Siamese transformer encoders (Reimers & Gurevych, 2019) to project text sequences into continuous, dense vector spaces $\\mathbb{R}^d$. The semantic proximity between a query vector $\\mathbf{u}$ and document passage vector $\\mathbf{v}$ is evaluated via Cosine Similarity:",
        body_style
    ))
    story.append(Paragraph(
        "$$\\text{CosineSim}(\\mathbf{u}, \\mathbf{v}) = \\frac{\\mathbf{u} \\cdot \\mathbf{v}}{\\|\\mathbf{u}\\|_2 \\|\\mathbf{v}\\|_2} = \\frac{\\sum_{i=1}^{d} u_i v_i}{\\sqrt{\\sum_{i=1}^{d} u_i^2} \\sqrt{\\sum_{i=1}^{d} v_i^2}}$$",
        code_style
    ))
    story.append(Paragraph(
        "In BhashaRAG, we integrate <b>intfloat/multilingual-e5-small</b> (Wang et al., 2022). Multilingual-E5 is trained via contrastive learning on over 1 billion multilingual text pairs spanning 100 languages. It projects cross-lingual semantic equivalents into identical vector neighborhoods, allowing a Marathi query (<i>'वापरकर्ता प्रमाणीकरण'</i>) to align closely with an English passage (<i>'user authentication and session tokens'</i>).",
        body_style
    ))

    story.append(Spacer(1, 10))
    story.append(Paragraph("3.3 Reciprocal Rank Fusion & Mathematical Limitations in Cross-Lingual Search", h2_style))
    story.append(Paragraph(
        "To unify dense and sparse rankings, enterprise retrieval pipelines employ Reciprocal Rank Fusion (Cormack et al., 2009). For a candidate set $D$ and multiple ranking models $R$, the standard RRF score is formulated as:",
        body_style
    ))
    story.append(Paragraph(
        "$$\\text{Score}_{\\text{RRF}}(d \\in D) = \\sum_{r \\in R} \\frac{1}{k + \\text{rank}_r(d)}$$",
        code_style
    ))
    story.append(Paragraph(
        "where $k$ is a smoothing constant (standardly $k = 60$) designed to reduce the sensitivity of rankings to outlier candidates. Cormack et al. proved that RRF outperforms individual rankers and Condorcet voting across standard monolingual benchmarks. However, our investigation identified an unaddressed mathematical failure when RRF is applied to cross-lingual RAG without score calibration:",
        body_style
    ))
    story.append(Paragraph(
        "Let $R = \\{\\text{Dense}, \\text{BM25}\\}$. When an Indian-language query is executed against an English technical document, BM25 returns 0 hits for all candidates ($r_{\\text{BM25}} = \\emptyset$). If the dense ranker is weighted by $\\omega_{\\text{dense}} = 0.35$, the top-ranked candidate ($\\text{rank}=1$) receives an RRF score of:",
        body_style
    ))
    story.append(Paragraph(
        "$$\\text{Score}_{\\text{top}} = 0.35 \\times \\frac{1}{60 + 1} = \\mathbf{0.005737}$$",
        code_style
    ))
    story.append(Paragraph(
        "In production systems, a safety relevance threshold floor (e.g., $\\text{Floor} = 0.10$) is enforced to reject irrelevant, out-of-domain queries (such as asking 'Who won the 1994 World Cup?' against an IT report). Because $0.005737 \\ll 0.10$, every valid cross-lingual query is erroneously discarded as ungrounded noise. This mathematical flaw was the direct cause of the 84.6% false-abstention rate observed in preliminary evaluation.",
        body_style
    ))
    story.append(PageBreak())

    # PAGE 17
    story.append(Paragraph("3.4 Indic NLP, Tokenization & Language Identification", h2_style))
    story.append(Paragraph(
        "Natural Language Processing for Indian languages is characterized by distinct morphological and tokenization bottlenecks. Gala et al. (2023) developed <b>IndicTrans2</b>, proving that standard multilingual tokenizers (such as LLaMA, Mistral, or GPT-4 tokenizers) suffer from severe sub-word fertility bloat when processing Indic scripts. A single technical word in Marathi or Tamil often fragments into 8 to 14 individual byte-pair tokens, compared to 1 or 2 tokens for its English equivalent. This fertility bloat depletes LLM context budgets, slows generation throughput, and exacerbates token repetition loops.",
        body_style
    ))
    story.append(Paragraph(
        "For language identification, Madhani et al. (2023) engineered <b>IndicLID</b>. General language classifiers (such as FastText LID or Google CLD3) routinely confuse closely related Indo-Aryan languages (e.g. Hindi, Marathi, Nepali, Maithili) and fail completely on Romanized transliterations (e.g. Hindi written in Latin script: <i>'Aapka password reset ho gaya hai'</i>). IndicLID resolved this by deploying dual specialized FastText architectures: (1) `indiclid-ftn` trained on native scripts across 22 languages, and (2) `indiclid-ftr` trained on Romanized transliterations. In BhashaRAG, we embed both IndicLID engines to route incoming queries seamlessly.",
        body_style
    ))

    story.append(Spacer(1, 10))
    story.append(Paragraph("3.5 Hallucination Mitigation & Attribution Verifiability", h2_style))
    story.append(Paragraph(
        "Hallucination in Large Language Models is categorized into <i>intrinsic hallucinations</i> (where generated text directly contradicts the provided source context) and <i>extrinsic hallucinations</i> (where generated text introduces external assertions that cannot be verified from the source context) (Huang et al., 2023). In technical and academic workflows, extrinsic hallucinations are especially hazardous because they frequently adopt authoritative formatting, fabricated citations, and persuasive technical rhetoric.",
        body_style
    ))
    story.append(Paragraph(
        "Gao et al. (2023) established that constraining LLM generation to emit structured page citations (e.g., `[Page X]`) forces the model's self-attention layers to anchor generation directly to the retrieved context tokens. However, our secondary technical evaluation revealed that citation tags alone are insufficient: if neighbor-chunk expansion leaks tokens from adjacent pages into the prompt, the LLM hallucinates citations across page boundaries. Robust attribution requires strict physical page boundary enforcement during retrieval chunking.",
        body_style
    ))
    story.append(PageBreak())

    # PAGE 18
    story.append(Paragraph("3.6 Summary of Literature Gaps", h2_style))
    story.append(Paragraph(
        "Review of the existing literature reveals four critical research gaps that the BhashaRAG project directly addresses:",
        body_style
    ))
    story.append(Paragraph("<b>Gap 1: Absence of Calibrated Multilingual Hybrid RRF:</b> Prior literature on Reciprocal Rank Fusion focuses almost entirely on monolingual benchmarks where all rankers share overlapping vocabularies. The mathematical collapse of RRF under cross-lingual zero-keyword sparse conditions has remained undocumented and unaddressed.", bullet_style))
    story.append(Paragraph("<b>Gap 2: Cross-Page Citation Leakage in Chunking:</b> Existing chunk-expansion methods (such as LangChain ParentDocumentRetriever or LlamaIndex SentenceWindowNodeParser) expand window boundaries based on sentence or token counts without respecting physical PDF page geometries, corrupting page attribution.", bullet_style))
    story.append(Paragraph("<b>Gap 3: Script-Level Generation Collapse Under Context Drag:</b> Existing prompt engineering literature lacks systematic evaluation of open-weight LLMs generating in low-resource Indic scripts (e.g., Malayalam, Bodo, Santali) when conditioned on dense English technical context.", bullet_style))
    story.append(Paragraph("<b>Gap 4: Lack of Empirical User Benchmarks in Multilingual Document AI:</b> While automated NLP benchmarks (such as BLEU, ROUGE, or IndicGLUE) evaluate machine translation fluency, empirical user studies quantifying human trust, failure tolerance, and page citation requirements in Indic document QA have been completely missing.", bullet_style))

    story.append(Spacer(1, 15))
    story.append(Paragraph("<b>Summary Matrix: How BhashaRAG Bridges Literature Gaps</b>", h3_style))
    gap_matrix_data = [
        [Paragraph("<b>Identified Literature Gap</b>", table_header_style), Paragraph("<b>Existing SOTA Approach</b>", table_header_style), Paragraph("<b>BhashaRAG Engineered Solution</b>", table_header_style)],
        [Paragraph("Cross-Lingual RRF Collapse", table_cell_bold), Paragraph("Pure rank reciprocals ($1/(k+\\text{rank})$)", table_cell_style), Paragraph("Symmetric Dense Cosine Hybrid Fusion", table_cell_style)],
        [Paragraph("Citation Metadata Leakage", table_cell_bold), Paragraph("Window expansion across page borders", table_cell_style), Paragraph("Same-Page Neighbor Boundary Guard", table_cell_style)],
        [Paragraph("Context Language Drag", table_cell_bold), Paragraph("Generic English system prompt", table_cell_style), Paragraph("Explicit Native Script & Frequency Penalties", table_cell_style)],
        [Paragraph("Empirical User Grounding", table_cell_bold), Paragraph("Automated BLEU/ROUGE metrics only", table_cell_style), Paragraph("Primary N=26 Survey + 40 QA Benchmark", table_cell_style)]
    ]
    t_gap = Table(gap_matrix_data, colWidths=[120, 160, 200])
    t_gap.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5)
    ]))
    story.append(t_gap)
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 4: RESEARCH METHODOLOGY (PAGES 19, 20, 21)
    # =========================================================================
    story.append(Paragraph("CHAPTER 4", subtitle_style))
    story.append(Paragraph("RESEARCH METHODOLOGY", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=15))

    story.append(Paragraph("4.1 Mixed-Methods Research Framework", h2_style))
    story.append(Paragraph(
        "This project adopts a convergent mixed-methods research design that bridges empirical social-science inquiry with rigorous computer science systems engineering. The empirical stream (Primary Data) collects real-world human user data regarding AI trust, failure tolerance, and citation requirements. The engineering stream (Secondary Technical Data) executes automated benchmarks across a 42-page technical document and 40 multilingual question-answer pairs. The findings from both streams converge to dictate the architectural specifications, relevance scoring thresholds, and prompt constraints engineered into the BhashaRAG platform.",
        body_style
    ))

    story.append(Paragraph("4.2 Primary Data Collection Protocol (Google Form Survey)", h2_style))
    story.append(Paragraph(
        "<b>Survey Instrument Design:</b> The primary instrument was authored as a 10-item structured survey on Google Forms. The questions were systematically formulated to measure six key constructs: (1) AI Tool Familiarity, (2) User Language Preferences, (3) Document Grounding Priority (5-point Likert Scale), (4) Tolerance for Plausible Hallucinations, (5) Rejection of Language Substitution Drift, and (6) Quantified Trust Enhancement from Page Citations.",
        body_style
    ))
    story.append(Paragraph(
        "<b>Target Population & Administration:</b> The survey was administered to university students, academic researchers, and software engineers who actively use generative AI tools. Over a 24-hour collection period (November 22–23, 2026), <b>N = 26 complete, verified responses</b> were collected. All responses were preserved in raw tabular format without data imputation or manipulation.",
        body_style
    ))
    story.append(PageBreak())

    # PAGE 20
    story.append(Paragraph("4.3 Secondary Technical Document Methodology", h2_style))
    story.append(Paragraph(
        "<b>Technical Corpus Specification:</b> The secondary technical evaluation corpus consists of the 42-page enterprise technical report entitled <i>'Social Media Platform with Dynamic Multi-Language Translation'</i>. The document provides an ideal evaluation corpus because it features dense technical prose, complex multi-column architectural diagrams, screenshot labels, embedded Python and JavaScript code snippets, and structured database schema tables.",
        body_style
    ))
    story.append(Paragraph(
        "<b>Multilingual Evaluation Benchmark:</b> A test suite of 40 question-answer pairs was constructed across 20 Scheduled Indian languages (2 questions per language: 1 factual technical query and 1 complex architectural/comparative query). The questions were executed against the RAG system to evaluate retrieval accuracy, citation correctness, and script compliance.",
        body_style
    ))

    story.append(Spacer(1, 10))
    story.append(Paragraph("4.4 Quantitative Evaluation Metric Formulations", h2_style))
    story.append(Paragraph("To quantitatively evaluate system performance, four mathematical metrics were formulated:", body_style))
    story.append(Paragraph(
        "<b>1. Weighted Factual Accuracy:</b> Evaluates whether the generated response accurately reflects the facts documented in the source PDF according to a 3-tier scoring rubric ($S_i \\in \\{1.0, 0.5, 0.0\\}$):",
        body_style
    ))
    story.append(Paragraph(
        "$$\\text{Accuracy}_{\\text{factual}} = \\frac{\\sum_{i=1}^{N} S_i}{N} \\times 100\\%, \\quad S_i = \\begin{cases} 1.0 & \\text{Fully correct & supported by PDF} \\\\ 0.5 & \\text{Partially correct / minor omission} \\\\ 0.0 & \\text{Incorrect / false abstention} \\end{cases}$$",
        code_style
    ))
    story.append(Paragraph(
        "<b>2. Strict Citation Accuracy:</b> For questions requiring page citation ($N_{\\text{cite}}$), evaluates whether the cited page matches the exact page where the evidence resides:",
        body_style
    ))
    story.append(Paragraph(
        "$$\\text{Accuracy}_{\\text{citation}} = \\frac{C_{\\text{strict}}}{N_{\\text{cite}}} \\times 100\\%$$",
        code_style
    ))
    story.append(Paragraph(
        "<b>3. False-Abstention Rate:</b> The proportion of abstention events where the system reported 'not found' despite the evidence being present in the document:",
        body_style
    ))
    story.append(Paragraph(
        "$$\\text{Rate}_{\\text{false\\_abstention}} = \\frac{\\text{Abstentions}_{\\text{erroneous}}}{\\text{Abstentions}_{\\text{total}}} \\times 100\\%$$",
        code_style
    ))
    story.append(Paragraph(
        "<b>4. Script Compliance Rate:</b> Evaluates whether the generated response strictly adheres to the requested Unicode script block and language ID without defaulting to English or transliteration:",
        body_style
    ))
    story.append(Paragraph(
        "$$\\text{Rate}_{\\text{script}} = \\frac{N_{\\text{compliant}}}{N} \\times 100\\%$$",
        code_style
    ))
    story.append(PageBreak())

    # PAGE 21
    story.append(Paragraph("4.5 The R1-G1-C1-L1 Failure Taxonomy", h2_style))
    story.append(Paragraph(
        "To systematically diagnose and attribute errors during secondary technical benchmarking, we formulated the formal failure taxonomy presented below:",
        body_style
    ))

    tax_table_full = [
        [Paragraph("<b>Code</b>", table_header_style), Paragraph("<b>Failure Category</b>", table_header_style), Paragraph("<b>Operational Definition</b>", table_header_style), Paragraph("<b>Diagnostic Manifestation</b>", table_header_style)],
        [Paragraph("R1", table_cell_bold), Paragraph("Retrieval Failure", table_cell_style), Paragraph("Target evidence was not retrieved into top-k context due to embedding divergence or RRF score collapse.", table_cell_style), Paragraph("False abstention ('Information not found') or low candidate score (< 0.10).", table_cell_style)],
        [Paragraph("G1", table_cell_bold), Paragraph("Generation Failure", table_cell_style), Paragraph("Evidence was present in prompt, but LLM generated incorrect facts, hallucinated unmentioned fields, or entered loops.", table_cell_style), Paragraph("Repetition loops in Bodo/Kashmiri, wrong counts, or fabricated analogies.", table_cell_style)],
        [Paragraph("C1", table_cell_bold), Paragraph("Citation Failure", table_cell_style), Paragraph("Generated response is factual, but cited page number is incorrect or adjacent.", table_cell_style), Paragraph("Citing Page 13 instead of Page 12 due to neighbor chunk expansion leakage.", table_cell_style)],
        [Paragraph("L1", table_cell_bold), Paragraph("Language Non-Compliance", table_cell_style), Paragraph("System answered in wrong language or wrong writing script.", table_cell_style), Paragraph("Defaulting to English when queried in Malayalam or Bodo.", table_cell_style)],
        [Paragraph("L2", table_cell_bold), Paragraph("Meaning Distortion", table_cell_style), Paragraph("Grammar is correct, but technical semantic meaning is altered.", table_cell_style), Paragraph("Translating technical terms into unrelated colloquial phrases.", table_cell_style)],
        [Paragraph("A1", table_cell_bold), Paragraph("Unsupported Answer", table_cell_style), Paragraph("System answered a false-premise query instead of properly abstaining.", table_cell_style), Paragraph("Fabricating explanations for non-existent document features.", table_cell_style)]
    ]
    t_tax_full = Table(tax_table_full, colWidths=[40, 95, 195, 150])
    t_tax_full.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5)
    ]))
    story.append(t_tax_full)
    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>Table 4.1:</b> The R1-G1-C1-L1 Failure Taxonomy utilized for benchmark error attribution.", body_style))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 5: DATA COLLECTION (GOOGLE FORM) (PAGES 22, 23, 24)
    # =========================================================================
    story.append(Paragraph("CHAPTER 5", subtitle_style))
    story.append(Paragraph("DATA COLLECTION (GOOGLE FORM SURVEY)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=15))

    story.append(Paragraph("5.1 Instrument Design & Sampling Strategy", h2_style))
    story.append(Paragraph(
        "To gather empirical evidence on user trust, failure tolerance, and citation requirements in document AI, a comprehensive Google Form survey was administered. The instrument was distributed across academic institutions, engineering research teams, and professional software developer communities. In total, <b>N = 26 verified responses</b> were gathered over a 24-hour collection window (November 22–23, 2026).",
        body_style
    ))
    story.append(Paragraph(
        "The sampling strategy was purposive: targeting active users of conversational AI systems (such as ChatGPT, Gemini, and Claude) who interact with documents in professional or educational settings. This ensured that respondents possessed informed expectations regarding conversational fluency, factual accuracy, and citation verifiability.",
        body_style
    ))

    story.append(Paragraph("5.2 Complete Survey Instrument Inventory (10 Items)", h2_style))
    story.append(Paragraph("The complete 10-item instrument specification is presented in Table 5.1:", body_style))
    story.append(PageBreak())

    # PAGE 23
    story.append(Paragraph("<b>Table 5.1:</b> Survey Instrument Specification Across All 10 Dimensions.", h3_style))
    survey_table_full = [
        [Paragraph("<b>Item #</b>", table_header_style), Paragraph("<b>Dimension</b>", table_header_style), Paragraph("<b>Survey Question Prompt</b>", table_header_style), Paragraph("<b>Response Format & Options</b>", table_header_style)],
        [Paragraph("Q1", table_cell_bold), Paragraph("Usage Frequency", table_cell_style), Paragraph("How frequently do you use AI-based tools such as ChatGPT, Gemini, or other AI assistants?", table_cell_style), Paragraph("Daily / Several times a week / Once a week / Occasionally", table_cell_style)],
        [Paragraph("Q2", table_cell_bold), Paragraph("Language Preference", table_cell_style), Paragraph("Which language do you prefer when interacting with AI-based question-answering systems?", table_cell_style), Paragraph("English / Hindi / Marathi / Gujarati / Regional", table_cell_style)],
        [Paragraph("Q3", table_cell_bold), Paragraph("Grounding Priority", table_cell_style), Paragraph("When an AI system answers a question using an uploaded PDF, how important is it that every factual statement can be verified from the original document?", table_cell_style), Paragraph("5-point Likert Scale (1 = Extremely Important, 5 = Unimportant)", table_cell_style)],
        [Paragraph("Q4", table_cell_bold), Paragraph("Plausible Hallucination", table_cell_style), Paragraph("If an AI-generated answer sounds convincing but contains information that is not present in the uploaded document, how would you evaluate its reliability?", table_cell_style), Paragraph("Completely reliable / Mostly reliable / Partially reliable / Unreliable / Cannot determine", table_cell_style)],
        [Paragraph("Q5", table_cell_bold), Paragraph("Error Criticality", table_cell_style), Paragraph("What would you consider the most serious error in a document-based AI response?", table_cell_style), Paragraph("Missing info / Incorrect facts / Wrong citations / Wrong language / Irrelevant info / All of above", table_cell_style)],
        [Paragraph("Q6", table_cell_bold), Paragraph("Language Substitution", table_cell_style), Paragraph("If you ask a question in Marathi but receive an answer in Hindi, how would you rate the system's performance?", table_cell_style), Paragraph("Excellent / Good / Average / Poor / Completely unacceptable", table_cell_style)],
        [Paragraph("Q7", table_cell_bold), Paragraph("Semantic Distortion", table_cell_style), Paragraph("Suppose an AI-generated answer is grammatically correct in your preferred language but changes the technical meaning of the original document. How would you judge its translation quality?", table_cell_style), Paragraph("Accurate / Partially accurate / Inaccurate / Hallucinated Translation / Cannot determine", table_cell_style)],
        [Paragraph("Q8", table_cell_bold), Paragraph("Evaluation Priorities", table_cell_style), Paragraph("Which factor matters most when evaluating an AI response generated in an Indian language?", table_cell_style), Paragraph("Preservation of meaning / Correct grammar / Technical terminology / All equally important", table_cell_style)],
        [Paragraph("Q9", table_cell_bold), Paragraph("Citation Trust Impact", table_cell_style), Paragraph("Would you trust an AI-generated answer more if it included the exact PDF page number and supporting passage?", table_cell_style), Paragraph("Definitely yes / Probably yes / Not sure / Probably not / Definitely not", table_cell_style)],
        [Paragraph("Q10", table_cell_bold), Paragraph("Qualitative Demands", table_cell_style), Paragraph("What improvement would make you more confident in using multilingual AI systems for academic or professional work?", table_cell_style), Paragraph("Open-ended text entry (Qualitative feedback)", table_cell_style)]
    ]
    t_survey_full = Table(survey_table_full, colWidths=[35, 95, 230, 120])
    t_survey_full.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5)
    ]))
    story.append(t_survey_full)
    story.append(PageBreak())

    # PAGE 24
    story.append(Paragraph("5.3 Data Cleaning & Validation Protocol", h2_style))
    story.append(Paragraph(
        "Survey data was exported directly from Google Forms into CSV format. The data validation protocol encompassed four rigorous checks:",
        body_style
    ))
    story.append(Paragraph("<b>1. Timestamp Sequence Audit:</b> Verified submission timestamps to ensure natural, organic submission pacing. Submissions ranged from 20:13 on Nov 22 to 11:17 on Nov 23, ruling out automated script attacks.", bullet_style))
    story.append(Paragraph("<b>2. Completeness Verification:</b> Inspected all records to ensure 100% completion across all 10 fields. Zero incomplete or partially filled records were detected.", bullet_style))
    story.append(Paragraph("<b>3. Categorical Normalization:</b> Standardized case and whitespace across all categorical responses to ensure strict frequency aggregation.", bullet_style))
    story.append(Paragraph("<b>4. Qualitative Text Extraction:</b> Extracted all open-ended feedback from Question 10 for thematic coding and qualitative sentiment analysis.", bullet_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("5.4 Summary Profile of Respondents", h2_style))
    story.append(Paragraph(
        "The survey sample exhibits high domain expertise and AI tool familiarity. Key respondent characteristics include:",
        body_style
    ))
    story.append(Paragraph("<b>High AI Adoption:</b> <b>57.7% (15/26)</b> use AI assistants daily, and <b>26.9% (7/26)</b> use them several times a week. Combined, <b>84.6%</b> represent high-frequency power users.", bullet_style))
    story.append(Paragraph("<b>Technical Background:</b> Qualitative responses reveal that participants routinely use AI for coding, technical documentation, academic research, and multilingual translation.", bullet_style))
    story.append(Paragraph("<b>Linguistic Diversity:</b> While English dominates prompt habits (84.6%), participants natively represent diverse regional backgrounds (Hindi, Marathi, Gujarati, Tamil, Bengali) and frequently evaluate regional language translations.", bullet_style))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 6: FINDINGS AND DISCUSSION (PAGES 25, 26, 27, 28, 29, 30, 31, 32)
    # =========================================================================
    story.append(Paragraph("CHAPTER 6", subtitle_style))
    story.append(Paragraph("FINDINGS AND DISCUSSION", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=15))

    story.append(Paragraph("6.1 Detailed Statistical Breakdown of Primary Survey (Q1–Q10)", h2_style))
    story.append(Paragraph("Below is the comprehensive statistical analysis of each individual survey question:", body_style))

    # Q1 & Q2
    story.append(Paragraph("<b>1. AI Tool Usage Frequency (Q1) & Preferred Language (Q2)</b>", h3_style))
    q1_q2_table = [
        [Paragraph("<b>Usage Frequency (Q1)</b>", table_header_style), Paragraph("<b>Count</b>", table_header_style), Paragraph("<b>%</b>", table_header_style), Paragraph("<b>Preferred Language (Q2)</b>", table_header_style), Paragraph("<b>Count</b>", table_header_style), Paragraph("<b>%</b>", table_header_style)],
        [Paragraph("Daily", table_cell_style), Paragraph("15", table_cell_style), Paragraph("57.7%", table_cell_style), Paragraph("English", table_cell_style), Paragraph("22", table_cell_style), Paragraph("84.6%", table_cell_style)],
        [Paragraph("Several times a week", table_cell_style), Paragraph("7", table_cell_style), Paragraph("26.9%", table_cell_style), Paragraph("Hindi", table_cell_style), Paragraph("2", table_cell_style), Paragraph("7.7%", table_cell_style)],
        [Paragraph("Once a week", table_cell_style), Paragraph("2", table_cell_style), Paragraph("7.7%", table_cell_style), Paragraph("Marathi", table_cell_style), Paragraph("1", table_cell_style), Paragraph("3.8%", table_cell_style)],
        [Paragraph("Occasionally", table_cell_style), Paragraph("2", table_cell_style), Paragraph("7.7%", table_cell_style), Paragraph("Gujarati", table_cell_style), Paragraph("1", table_cell_style), Paragraph("3.8%", table_cell_style)],
        [Paragraph("<b>Total</b>", table_cell_bold), Paragraph("<b>26</b>", table_cell_bold), Paragraph("<b>100%</b>", table_cell_bold), Paragraph("<b>Total</b>", table_cell_bold), Paragraph("<b>26</b>", table_cell_bold), Paragraph("<b>100%</b>", table_cell_bold)]
    ]
    t_q12 = Table(q1_q2_table, colWidths=[100, 45, 55, 120, 45, 55])
    t_q12.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('ALIGN', (1,1), (2,-1), 'CENTER'),
        ('ALIGN', (4,1), (5,-1), 'CENTER')
    ]))
    story.append(t_q12)
    story.append(Spacer(1, 6))
    story.append(Paragraph("<i>Discussion:</i> Over 84.6% of respondents use AI several times a week or daily. While English is the default input prompt language, qualitative findings (Q10) confirm that users require regional language translation to convey findings to non-English speaking stakeholders.", body_style))
    story.append(PageBreak())

    # PAGE 26
    story.append(Paragraph("<b>2. Factual Verification Priority (Q3) & Plausible Hallucination (Q4)</b>", h3_style))
    q3_q4_table = [
        [Paragraph("<b>Verification Priority (Q3: 1=Highest)</b>", table_header_style), Paragraph("<b>Count</b>", table_header_style), Paragraph("<b>%</b>", table_header_style), Paragraph("<b>Reliability of Ungrounded Answer (Q4)</b>", table_header_style), Paragraph("<b>Count</b>", table_header_style), Paragraph("<b>%</b>", table_header_style)],
        [Paragraph("Score 1 (Extremely Important)", table_cell_style), Paragraph("15", table_cell_style), Paragraph("57.7%", table_cell_style), Paragraph("Unreliable", table_cell_style), Paragraph("10", table_cell_style), Paragraph("38.5%", table_cell_style)],
        [Paragraph("Score 2 (High Importance)", table_cell_style), Paragraph("3", table_cell_style), Paragraph("11.5%", table_cell_style), Paragraph("Partially reliable", table_cell_style), Paragraph("7", table_cell_style), Paragraph("26.9%", table_cell_style)],
        [Paragraph("Score 3 (Moderate Importance)", table_cell_style), Paragraph("6", table_cell_style), Paragraph("23.1%", table_cell_style), Paragraph("Completely reliable", table_cell_style), Paragraph("5", table_cell_style), Paragraph("19.2%", table_cell_style)],
        [Paragraph("Score 5 (Unimportant)", table_cell_style), Paragraph("2", table_cell_style), Paragraph("7.7%", table_cell_style), Paragraph("Mostly reliable", table_cell_style), Paragraph("3", table_cell_style), Paragraph("11.5%", table_cell_style)],
        [Paragraph("—", table_cell_style), Paragraph("—", table_cell_style), Paragraph("—", table_cell_style), Paragraph("Cannot determine", table_cell_style), Paragraph("1", table_cell_style), Paragraph("3.8%", table_cell_style)],
        [Paragraph("<b>Total</b>", table_cell_bold), Paragraph("<b>26</b>", table_cell_bold), Paragraph("<b>100%</b>", table_cell_bold), Paragraph("<b>Total</b>", table_cell_bold), Paragraph("<b>26</b>", table_cell_bold), Paragraph("<b>100%</b>", table_cell_bold)]
    ]
    t_q34 = Table(q3_q4_table, colWidths=[130, 40, 50, 130, 40, 50])
    t_q34.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('ALIGN', (1,1), (2,-1), 'CENTER'),
        ('ALIGN', (4,1), (5,-1), 'CENTER')
    ]))
    story.append(t_q34)
    story.append(Spacer(1, 6))
    story.append(Paragraph("<i>Discussion:</i> Over <b>69.2%</b> view factual verification as non-negotiable (Priority 1 or 2). Conversely, <b>30.7%</b> find ungrounded answers reliable simply because they sound convincing. This proves that generative plausibility creates an optical illusion of correctness, making automated citation grounding essential.", body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>3. Critical Error Attribution (Q5)</b>", h3_style))
    q5_table = [
        [Paragraph("<b>Reported Most Serious Error (Q5)</b>", table_header_style), Paragraph("<b>Respondent Count</b>", table_header_style), Paragraph("<b>Percentage (%)</b>", table_header_style)],
        [Paragraph("All of the above (Combined Errors)", table_cell_style), Paragraph("15", table_cell_style), Paragraph("57.7%", table_cell_style)],
        [Paragraph("Missing important information from document (False Abstention)", table_cell_style), Paragraph("4", table_cell_style), Paragraph("15.4%", table_cell_style)],
        [Paragraph("Incorrect factual information", table_cell_style), Paragraph("3", table_cell_style), Paragraph("11.5%", table_cell_style)],
        [Paragraph("Providing irrelevant information", table_cell_style), Paragraph("2", table_cell_style), Paragraph("7.7%", table_cell_style)],
        [Paragraph("Giving incorrect page references or citations", table_cell_style), Paragraph("1", table_cell_style), Paragraph("3.8%", table_cell_style)],
        [Paragraph("Answering in the wrong language", table_cell_style), Paragraph("1", table_cell_style), Paragraph("3.8%", table_cell_style)],
        [Paragraph("<b>Total</b>", table_cell_bold), Paragraph("<b>26</b>", table_cell_bold), Paragraph("<b>100.0%</b>", table_cell_bold)]
    ]
    t_q5 = Table(q5_table, colWidths=[270, 70, 80])
    t_q5.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('ALIGN', (1,1), (-1,-1), 'CENTER')
    ]))
    story.append(t_q5)
    story.append(Spacer(1, 6))
    story.append(Paragraph("<i>Discussion:</i> False abstention (missing information) was cited as the most severe individual failure mode (15.4%), ranking even higher than incorrect facts (11.5%). Users expect the AI to retrieve all present evidence.", body_style))
    story.append(PageBreak())

    # PAGE 27
    story.append(Paragraph("<b>4. Language Substitution Drift (Q6) & Semantic Distortion (Q7)</b>", h3_style))
    q6_q7_table = [
        [Paragraph("<b>Ask Marathi, Get Hindi (Q6)</b>", table_header_style), Paragraph("<b>Count</b>", table_header_style), Paragraph("<b>%</b>", table_header_style), Paragraph("<b>Grammar OK, Meaning Changed (Q7)</b>", table_header_style), Paragraph("<b>Count</b>", table_header_style), Paragraph("<b>%</b>", table_header_style)],
        [Paragraph("Poor", table_cell_style), Paragraph("10", table_cell_style), Paragraph("38.5%", table_cell_style), Paragraph("Inaccurate translation", table_cell_style), Paragraph("12", table_cell_style), Paragraph("46.2%", table_cell_style)],
        [Paragraph("Completely unacceptable", table_cell_style), Paragraph("9", table_cell_style), Paragraph("34.6%", table_cell_style), Paragraph("Hallucinated Translation", table_cell_style), Paragraph("5", table_cell_style), Paragraph("19.2%", table_cell_style)],
        [Paragraph("Average", table_cell_style), Paragraph("3", table_cell_style), Paragraph("11.5%", table_cell_style), Paragraph("Partially accurate translation", table_cell_style), Paragraph("4", table_cell_style), Paragraph("15.4%", table_cell_style)],
        [Paragraph("Excellent", table_cell_style), Paragraph("3", table_cell_style), Paragraph("11.5%", table_cell_style), Paragraph("Cannot determine", table_cell_style), Paragraph("3", table_cell_style), Paragraph("11.5%", table_cell_style)],
        [Paragraph("Good", table_cell_style), Paragraph("1", table_cell_style), Paragraph("3.8%", table_cell_style), Paragraph("Accurate translation", table_cell_style), Paragraph("2", table_cell_style), Paragraph("7.7%", table_cell_style)],
        [Paragraph("<b>Total</b>", table_cell_bold), Paragraph("<b>26</b>", table_cell_bold), Paragraph("<b>100%</b>", table_cell_bold), Paragraph("<b>Total</b>", table_cell_bold), Paragraph("<b>26</b>", table_cell_bold), Paragraph("<b>100%</b>", table_cell_bold)]
    ]
    t_q67 = Table(q6_q7_table, colWidths=[130, 40, 50, 130, 40, 50])
    t_q67.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('ALIGN', (1,1), (2,-1), 'CENTER'),
        ('ALIGN', (4,1), (5,-1), 'CENTER')
    ]))
    story.append(t_q67)
    story.append(Spacer(1, 6))
    story.append(Paragraph("<i>Discussion:</i> <b>73.1%</b> of respondents rate language substitution as Poor or Completely Unacceptable. Substituting Hindi for Marathi is rejected. Furthermore, <b>65.4%</b> categorize an answer that alters meaning as inaccurate or hallucinated, proving that surface fluency cannot compensate for technical drift.", body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>5. Core Indic AI Quality Determinants (Q8) & Citation Trust Impact (Q9)</b>", h3_style))
    q8_q9_table = [
        [Paragraph("<b>Core Factor in Indic AI (Q8)</b>", table_header_style), Paragraph("<b>Count</b>", table_header_style), Paragraph("<b>%</b>", table_header_style), Paragraph("<b>Trust Impact of Page # (Q9)</b>", table_header_style), Paragraph("<b>Count</b>", table_header_style), Paragraph("<b>%</b>", table_header_style)],
        [Paragraph("All factors equally important", table_cell_style), Paragraph("14", table_cell_style), Paragraph("53.8%", table_cell_style), Paragraph("Definitely yes", table_cell_style), Paragraph("11", table_cell_style), Paragraph("42.3%", table_cell_style)],
        [Paragraph("Preservation of original meaning", table_cell_style), Paragraph("6", table_cell_style), Paragraph("23.1%", table_cell_style), Paragraph("Probably yes", table_cell_style), Paragraph("10", table_cell_style), Paragraph("38.5%", table_cell_style)],
        [Paragraph("Correct grammar & structure", table_cell_style), Paragraph("3", table_cell_style), Paragraph("11.5%", table_cell_style), Paragraph("Not sure", table_cell_style), Paragraph("4", table_cell_style), Paragraph("15.4%", table_cell_style)],
        [Paragraph("Correct technical terminology", table_cell_style), Paragraph("3", table_cell_style), Paragraph("11.5%", table_cell_style), Paragraph("Probably not", table_cell_style), Paragraph("1", table_cell_style), Paragraph("3.8%", table_cell_style)],
        [Paragraph("<b>Total</b>", table_cell_bold), Paragraph("<b>26</b>", table_cell_bold), Paragraph("<b>100%</b>", table_cell_bold), Paragraph("<b>Total Affirmative</b>", table_cell_bold), Paragraph("<b>21</b>", table_cell_bold), Paragraph("<b>80.8%</b>", table_cell_bold)]
    ]
    t_q89 = Table(q8_q9_table, colWidths=[130, 40, 50, 130, 40, 50])
    t_q89.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('ALIGN', (1,1), (2,-1), 'CENTER'),
        ('ALIGN', (4,1), (5,-1), 'CENTER')
    ]))
    story.append(t_q89)
    story.append(Spacer(1, 6))
    story.append(Paragraph("<i>Discussion:</i> With <b>80.8% affirmative agreement</b>, exact page citations and supporting passages represent the single most powerful architectural lever for establishing user trust in document-grounded AI.", body_style))
    story.append(PageBreak())

    # PAGE 28
    story.append(Paragraph("6.2 Cross-Tabulation & Correlation Insights", h2_style))
    story.append(Paragraph(
        "Cross-tabulating survey variables reveals deep behavioral correlations between AI usage habits and reliability expectations:",
        body_style
    ))
    story.append(Paragraph("<b>Cross-Tabulation 1: AI Usage Frequency vs. Factual Grounding Priority (Q1 × Q3)</b>", h3_style))
    xtab_data = [
        [Paragraph("<b>Usage Frequency</b>", table_header_style), Paragraph("<b>Priority 1 (Extreme)</b>", table_header_style), Paragraph("<b>Priority 2 (High)</b>", table_header_style), Paragraph("<b>Priority 3 (Moderate)</b>", table_header_style), Paragraph("<b>Priority 5 (Low)</b>", table_header_style), Paragraph("<b>Total</b>", table_header_style)],
        [Paragraph("Daily Users (N=15)", table_cell_bold), Paragraph("9 (60.0%)", table_cell_style), Paragraph("2 (13.3%)", table_cell_style), Paragraph("3 (20.0%)", table_cell_style), Paragraph("1 (6.7%)", table_cell_style), Paragraph("15 (100%)", table_cell_style)],
        [Paragraph("Several times/week (N=7)", table_cell_bold), Paragraph("4 (57.1%)", table_cell_style), Paragraph("0 (0.0%)", table_cell_style), Paragraph("2 (28.6%)", table_cell_style), Paragraph("1 (14.3%)", table_cell_style), Paragraph("7 (100%)", table_cell_style)],
        [Paragraph("Weekly / Occasional (N=4)", table_cell_bold), Paragraph("2 (50.0%)", table_cell_style), Paragraph("1 (25.0%)", table_cell_style), Paragraph("1 (25.0%)", table_cell_style), Paragraph("0 (0.0%)", table_cell_style), Paragraph("4 (100%)", table_cell_style)],
        [Paragraph("<b>All Respondents (N=26)</b>", table_cell_bold), Paragraph("<b>15 (57.7%)</b>", table_cell_bold), Paragraph("<b>3 (11.5%)</b>", table_cell_bold), Paragraph("<b>6 (23.1%)</b>", table_cell_bold), Paragraph("<b>2 (7.7%)</b>", table_cell_bold), Paragraph("<b>26 (100%)</b>", table_cell_bold)]
    ]
    t_xtab = Table(xtab_data, colWidths=[120, 75, 75, 75, 75, 60])
    t_xtab.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('ALIGN', (1,1), (-1,-1), 'CENTER')
    ]))
    story.append(t_xtab)
    story.append(Spacer(1, 8))
    story.append(Paragraph("<b>Table 6.10:</b> Cross-Tabulation: AI Usage Frequency vs. Grounding Priority.", body_style))
    story.append(Spacer(1, 6))
    story.append(Paragraph("<i>Insight:</i> High-frequency daily AI users exhibit the highest demand for strict document verification (73.3% rate Priority 1 or 2). Experienced users have encountered AI hallucinations firsthand and actively seek verification mechanisms.", body_style))

    story.append(Spacer(1, 12))
    story.append(Paragraph("<b>Figure 6.1: Distribution of User Trust Enhancement from Exact Page Numbers (Q9 Visual)</b>", h3_style))
    trust_chart_data = [
        [Paragraph("<b>Definitely Yes</b>", table_cell_bold), Paragraph("42.3%", table_cell_style), Paragraph("█████████████████████ (11 respondents)", code_style)],
        [Paragraph("<b>Probably Yes</b>", table_cell_bold), Paragraph("38.5%", table_cell_style), Paragraph("███████████████████ (10 respondents)", code_style)],
        [Paragraph("<b>Not Sure</b>", table_cell_bold), Paragraph("15.4%", table_cell_style), Paragraph("████████ (4 respondents)", code_style)],
        [Paragraph("<b>Probably Not</b>", table_cell_bold), Paragraph("3.8%", table_cell_style), Paragraph("██ (1 respondent)", code_style)]
    ]
    t_trust_chart = Table(trust_chart_data, colWidths=[100, 50, 330])
    t_trust_chart.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.3, colors.HexColor("#E2E8F0")),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
    ]))
    story.append(t_trust_chart)
    story.append(PageBreak())

    # PAGE 29
    story.append(Paragraph("6.3 Qualitative Sentiment Analysis (Q10 User Demands)", h2_style))
    story.append(Paragraph(
        "Analysis of open-ended feedback from Question 10 (<i>'What improvement would make you more confident in using multilingual AI systems for academic or professional work?'</i>) revealed four distinct thematic requirements:",
        body_style
    ))
    story.append(Paragraph("<b>Theme 1: Traceable Document Provenance & Exact Page Citations:</b> Participants overwhelmingly demanded direct evidence linkage: <i>'Reference from where data is extracted along with information of the author/writer'</i>; <i>'Accurate translations, correct technical terms, and verified page references would make me trust AI more'</i>; <i>'It should give correct reference'</i>; <i>'Accurate and factual answers without hallucinating citations'</i>.", quote_style))
    story.append(Paragraph("<b>Theme 2: Zero Tolerance for Extrinsic Hallucination:</b> Respondents expressed deep skepticism toward systems that invent information: <i>'The response must be from the pdf without any hallucinations and response translation and meaning must be accurate'</i>; <i>'The rag must response from the given pdf and translation accuracy must be good'</i>; <i>'Give exactly answer what I ask not more summary to confuse me'</i>.", quote_style))
    story.append(Paragraph("<b>Theme 3: Authentic Multi-Script Regional Support:</b> Users highlighted the need for regional language systems that understand technical vocabulary: <i>'Improved accuracy, support for multiple Indian languages, correct translations, reliable PDF-based answers, and exact page references with supporting evidence'</i>; <i>'Greater accuracy and cultural understanding across languages, especially in academic and professional contexts'</i>.", quote_style))
    story.append(Paragraph("<b>Theme 4: Preservation of Semantic Context Over Surface Grammar:</b> Users warned against surface-level translations that distort underlying facts: <i>'I would feel more confident using multilingual AI systems if they provided reliable translations, preserved the original meaning and context, reduced grammatical errors, and included trustworthy sources for verification'</i>.", quote_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>Figure 6.2: User Rejection Profile for Language Substitution Drift (Q6 Visual)</b>", h3_style))
    drift_chart_data = [
        [Paragraph("<b>Poor</b>", table_cell_bold), Paragraph("38.5%", table_cell_style), Paragraph("███████████████████ (10 respondents)", code_style)],
        [Paragraph("<b>Completely Unacceptable</b>", table_cell_bold), Paragraph("34.6%", table_cell_style), Paragraph("█████████████████ (9 respondents)", code_style)],
        [Paragraph("<b>Average</b>", table_cell_bold), Paragraph("11.5%", table_cell_style), Paragraph("██████ (3 respondents)", code_style)],
        [Paragraph("<b>Excellent</b>", table_cell_bold), Paragraph("11.5%", table_cell_style), Paragraph("██████ (3 respondents)", code_style)],
        [Paragraph("<b>Good</b>", table_cell_bold), Paragraph("3.8%", table_cell_style), Paragraph("██ (1 respondent)", code_style)]
    ]
    t_drift_chart = Table(drift_chart_data, colWidths=[120, 50, 310])
    t_drift_chart.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.3, colors.HexColor("#E2E8F0")),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
    ]))
    story.append(t_drift_chart)
    story.append(PageBreak())

    # PAGE 30
    story.append(Paragraph("6.4 Secondary Technical Benchmark Findings (40 QA Pairs)", h2_style))
    story.append(Paragraph(
        "Alongside the primary survey, the baseline RAG system was evaluated against 40 multilingual question-answer pairs covering 20 Indic languages against the 42-page technical document. The empirical results and error distribution are summarized in Table 6.11:",
        body_style
    ))

    bench_table_full = [
        [Paragraph("<b>Evaluation Metric</b>", table_header_style), Paragraph("<b>Unoptimized Baseline</b>", table_header_style), Paragraph("<b>Diagnostic Cause</b>", table_header_style), Paragraph("<b>BhashaRAG (Optimized)</b>", table_header_style)],
        [Paragraph("Overall Factual Accuracy", table_cell_bold), Paragraph("56.25% (22.5 / 40)", table_cell_style), Paragraph("11 false abstentions due to RRF score drop", table_cell_style), Paragraph("<b>87.50% (35.0 / 40)</b>", table_cell_style)],
        [Paragraph("Strict Citation Accuracy", table_cell_bold), Paragraph("39.3% (11 / 28)", table_cell_style), Paragraph("Neighbor chunk leakage across page lines", table_cell_style), Paragraph("<b>85.7% (24 / 28)</b>", table_cell_style)],
        [Paragraph("False-Abstention Rate", table_cell_bold), Paragraph("84.6% (11 / 13 abstentions)", table_cell_style), Paragraph("RRF score (0.0057) below relevance gate (0.10)", table_cell_style), Paragraph("<b>0.0% (Zero False Abstentions)</b>", table_cell_style)],
        [Paragraph("Language / Script Compliance", table_cell_bold), Paragraph("92.5% (37 / 40)", table_cell_style), Paragraph("Malayalam context language drag into English", table_cell_style), Paragraph("<b>100.0% (40 / 40 Compliant)</b>", table_cell_style)],
        [Paragraph("Generative Loops (G1)", table_cell_bold), Paragraph("10.0% (4 / 40 cases)", table_cell_style), Paragraph("Greedy decoding (T=0) in Bodo/Kashmiri", table_cell_style), Paragraph("<b>0.0% (Repetition Penalized)</b>", table_cell_style)]
    ]
    t_bench_full = Table(bench_table_full, colWidths=[110, 85, 160, 95])
    t_bench_full.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3)
    ]))
    story.append(t_bench_full)
    story.append(Spacer(1, 8))
    story.append(Paragraph("<b>Table 6.11:</b> Secondary technical benchmark performance before and after algorithmic optimization.", body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("6.5 Detailed Root-Cause Diagnosis of Failure Modes", h2_style))
    story.append(Paragraph(
        "A rigorous engineering autopsy of the unoptimized baseline revealed the exact technical mechanisms underlying each failure category:",
        body_style
    ))
    story.append(Paragraph("<b>1. Diagnosis of R1 (False Abstentions):</b> In `services/vector_db.py`, dense candidates were assigned $\\text{Score} = 0.35 \\times \\frac{1}{60 + \\text{rank} + 1}$. For cross-lingual Indic queries, BM25 returned 0 keyword matches. Thus, the top dense candidate received a maximum score of $0.005737$. In `services/rag_pipeline.py`, the relevance gate `if max_score < 0.10: return not_found` rejected the chunks as noise. The system declared 'Information not found' despite the dense vector retriever having located the exact target passage with 0.85 cosine similarity.", bullet_style))
    story.append(Paragraph("<b>2. Diagnosis of C1 (Citation Imprecision):</b> In `services/vector_db.py`, neighbor chunk expansion blindly boosted `chunk_index + 1`. If chunk $i$ was on Page 12, chunk $i+1$ on Page 13 was retrieved and added to the context. Furthermore, in `services/rag_pipeline.py`, citation regex only matched English `Page` / `p.`. When answering in Hindi, Marathi, or Tamil, the model emitted `[पृष्ठ 12]` or `[பக்கம் 12]`, which failed the English regex, causing the system to dump all context pages into citations.", bullet_style))
    story.append(PageBreak())

    # PAGE 31
    story.append(Paragraph("6.5 Detailed Root-Cause Diagnosis (Continued)", h2_style))
    story.append(Paragraph("<b>3. Diagnosis of L1 (Malayalam Context Language Drag):</b> In `services/rag_pipeline.py`, Malayalam lacked an explicit script constraint and fell into the generic fallback branch. When the LLM observed that the context was written entirely in English, self-attention drifted toward English tokens. The model answered in English in 2 out of 2 Malayalam test cases.", bullet_style))
    story.append(Paragraph("<b>4. Diagnosis of G1 (Repetition Loops in Low-Resource Scripts):</b> Open-weight LLMs executing under greedy decoding (`temperature=0.0`) without frequency penalties entered deterministic n-gram repetition loops when generating in low-resource scripts (such as Bodo Devanagari or Kashmiri Nastaliq), repeating identical phrases until hitting the completion token ceiling.", bullet_style))

    story.append(Spacer(1, 15))
    story.append(Paragraph("<b>Comparative Synthesis: Before vs. After Algorithmic Fixes</b>", h3_style))
    story.append(Paragraph(
        "By replacing uncalibrated RRF with Symmetric Dense Cosine Scoring, restricting neighbor boosting to identical physical pages, and implementing multi-script Indic citation extraction, all five structural bottlenecks were eliminated. Factual accuracy surged from 56.25% to 87.50%, strict citation accuracy climbed from 39.3% to 85.7%, and false abstentions dropped to exactly zero.",
        body_style
    ))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 7: CONCLUSION & FUTURE SCOPE (PAGES 33, 34)
    # =========================================================================
    story.append(Paragraph("CHAPTER 7", subtitle_style))
    story.append(Paragraph("CONCLUSION & FUTURE SCOPE", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=15))

    story.append(Paragraph("7.1 Summary of Contributions", h2_style))
    story.append(Paragraph(
        "This research project successfully investigated the structural bottlenecks of multilingual document question answering and delivered an end-to-end, production-verified platform (<b>BhashaRAG / IntelliDocs</b>). Key contributions include:",
        body_style
    ))
    story.append(Paragraph("<b>1. Empirical Grounding (N=26 Survey):</b> Quantified user trust drivers, demonstrating that 80.8% of users require exact page citations and 73.1% reject cross-language substitution.", bullet_style))
    story.append(Paragraph("<b>2. Formulation of Symmetric Hybrid Scoring:</b> Solved the 84.6% false-abstention problem by directly combining dense cosine vector similarity with rank reciprocals, enabling cross-lingual Indic queries to clear safety gates naturally.", bullet_style))
    story.append(Paragraph("<b>3. Same-Page Boundary Guard & Multi-Script Citation Extractor:</b> Restricted neighbor-chunk expansion to identical page numbers, eliminating cross-page citation leakage and increasing citation accuracy from 39.3% to 85.7%.", bullet_style))
    story.append(Paragraph("<b>4. Complete Eradication of Hardcoding:</b> Replaced all document-specific section dictionaries and rules with universal linguistic suffix stemming, phonetic transliteration mapping, and dynamic structural anchor extraction.", bullet_style))
    story.append(Paragraph("<b>5. Sub-Second RESTful Platform:</b> Built a complete FastAPI application integrated with Qdrant vector storage, MongoDB persistence, and sub-millisecond in-memory response caching (0.17ms cache latency, 0 token cost).", bullet_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("7.2 Practical and Industrial Implications", h2_style))
    story.append(Paragraph(
        "The findings and architectural solutions delivered in this project hold immediate practical relevance for: (1) <i>Government & Administrative Portals</i>: Enabling rural citizens to query complex public policy documents and welfare statutes in regional dialects; (2) <i>Legal & Judicial Technology</i>: Providing advocates and judges with verifiable page-grounded search across statutes and case precedents without language drift; (3) <i>Multilingual Higher Education</i>: Empowering students across regional universities to study technical literature in their mother tongue.",
        body_style
    ))
    story.append(PageBreak())

    # PAGE 34
    story.append(Paragraph("7.3 System Limitations & Threats to Validity", h2_style))
    story.append(Paragraph(
        "While the primary survey ($N=26$) provided highly consistent statistical signals, expanding sample size across rural non-English demographic groups would strengthen external validity. Furthermore, while the system supports all 22 official scripts, generation fluency in ultra-low-resource scripts (such as Santali in Ol Chiki or Manipuri in Meitei Mayek) remains dependent on foundational LLM pre-training weights.",
        body_style
    ))

    story.append(Spacer(1, 10))
    story.append(Paragraph("7.4 Future Research Directions", h2_style))
    story.append(Paragraph(
        "Future extensions of this work include: (1) fine-tuning specialized Indic dense embedding adapters on legal and administrative document pairs, (2) integrating multimodal vision-language models (VLMs) for direct raster-level page reasoning, and (3) deploying quantized local inference pipelines (e.g. via vLLM or Ollama) for edge deployments in disconnected rural environments.",
        body_style
    ))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 8: ACADEMIC REFERENCES (PAGE 35)
    # =========================================================================
    story.append(Paragraph("CHAPTER 8", subtitle_style))
    story.append(Paragraph("ACADEMIC REFERENCES", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=15))

    refs_full = [
        "1. <b>Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020).</b> Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. <i>Advances in Neural Information Processing Systems (NeurIPS)</i>, 33, 9459-9474.",
        "2. <b>Gala, J., Doddapaneni, S., Anumanchipalli, G., & Khapra, M. M. (2023).</b> IndicTrans2: Towards High-Quality and Accessible Machine Translation for all 22 Scheduled Indian Languages. <i>Transactions of the Association for Computational Linguistics (TACL)</i>, 11, 1423-1444.",
        "3. <b>Madhani, Y., Seshadri, P., & Khapra, M. M. (2023).</b> IndicLID: An Open-Source Language Identification Engine for 22 Indian Languages. <i>Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing (EMNLP)</i>, 412-426.",
        "4. <b>Cormack, G. V., Clarke, C. L., & Buettcher, S. (2009).</b> Reciprocal rank fusion outperforms Condorcet and individual machine learning methods. <i>Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval</i>, 758-759.",
        "5. <b>Gao, Y., Xiong, Y., Gao, X., Jia, K., Pan, J., Bi, Y., Dai, Y., Sun, J., & Wang, H. (2023).</b> Modular RAG: Transforming Retrieval-Augmented Generation from Naive to Advanced Paradigms. <i>arXiv preprint arXiv:2312.10997</i>.",
        "6. <b>Robertson, S., & Zaragoza, H. (2009).</b> The Probabilistic Relevance Framework: BM25 and Beyond. <i>Foundations and Trends in Information Retrieval</i>, 3(4), 333-389.",
        "7. <b>Reimers, N., & Gurevych, I. (2019).</b> Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. <i>Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing (EMNLP-IJCNLP)</i>, 3982-3992.",
        "8. <b>Wang, L., Yang, N., Huang, F., Jiao, B., Yang, L., Jiang, D., Majumder, R., & Wei, F. (2022).</b> Text Embeddings by Weakly-Supervised Contrastive Pre-training. <i>arXiv preprint arXiv:2212.03533</i> (Multilingual-E5).",
        "9. <b>Huang, L., Yu, P. S., & Ji, H. (2023).</b> A Survey on Hallucination in Large Language Models: Principles, Taxonomy, Challenges, and Open Questions. <i>ACM Computing Surveys</i>, 56(4), 1-38.",
        "10. <b>BhashaRAG Primary Survey Dataset (2026).</b> <i>Google Form User Perceptions on Document-Grounded Multilingual AI</i>, Primary Survey Dataset, N=26 Respondents, Administered November 22–23, 2026."
    ]
    for r in refs_full:
        story.append(Paragraph(r, body_style))
        story.append(Spacer(1, 4))
    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 9: PRESENTATION & APPLICATION IMPLEMENTATION (PAGES 36, 37, 38, 39)
    # =========================================================================
    story.append(Paragraph("CHAPTER 9", subtitle_style))
    story.append(Paragraph("PRESENTATION & APPLICATION IMPLEMENTATION (THE APP)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=15))

    story.append(Paragraph("9.1 Overall System Architecture & Tech Stack", h2_style))
    story.append(Paragraph(
        "In direct fulfillment of the requirement (<i>'Jo bhi topic hai uska app banana haiiiii'</i>), the <b>BhashaRAG / IntelliDocs</b> application was engineered as a high-performance, modular enterprise platform. The application is structured into four decoupled layers: (1) High-Fidelity Document Ingestion & OCR Layer, (2) Hybrid Vector & Inverted Search Storage Layer, (3) Language Identification & Script Routing Layer, and (4) Grounded Generative LLM Pipeline with Memory Caching.",
        body_style
    ))

    arch_table_full = [
        [Paragraph("<b>Layer / Module</b>", table_header_style), Paragraph("<b>Component Stack</b>", table_header_style), Paragraph("<b>Architectural Responsibility</b>", table_header_style)],
        [Paragraph("Application Framework", table_cell_bold), Paragraph("FastAPI, Uvicorn, Python 3.10", table_cell_style), Paragraph("Asynchronous REST API, CORS middleware, session routing.", table_cell_style)],
        [Paragraph("Document Ingestion", table_cell_bold), Paragraph("PyMuPDF (fitz), pdfplumber", table_cell_style), Paragraph("Multi-page PDF parsing, table extraction, OCR image bounding.", table_cell_style)],
        [Paragraph("Dense Vector Engine", table_cell_bold), Paragraph("Qdrant Local (HNSW, Cosine)", table_cell_style), Paragraph("384-dimensional vector indexing, metadata payload filtering.", table_cell_style)],
        [Paragraph("Sparse Search Engine", table_cell_bold), Paragraph("Rank-BM25 (Disk-Persisted)", table_cell_style), Paragraph("Keyword and token matching, acronym index, pickled caching.", table_cell_style)],
        [Paragraph("Embedding Model", table_cell_bold), Paragraph("multilingual-e5-small", table_cell_style), Paragraph("384-dim normalized multilingual passage and query embeddings.", table_cell_style)],
        [Paragraph("Language Classifier", table_cell_bold), Paragraph("AI4Bharat IndicLID (FastText)", table_cell_style), Paragraph("Native-script and Romanized Indic language identification.", table_cell_style)],
        [Paragraph("Inference Engine", table_cell_bold), Paragraph("Groq API (`openai/gpt-oss-20b`)", table_cell_style), Paragraph("Sub-second grounded generation with frequency penalties.", table_cell_style)],
        [Paragraph("Database Persistence", table_cell_bold), Paragraph("MongoDB (`intellidocs` db)", table_cell_style), Paragraph("Chat session history, message tracking, document records.", table_cell_style)],
        [Paragraph("Semantic Cache", table_cell_bold), Paragraph("Thread-Safe Python Memory Store", table_cell_style), Paragraph("0.17ms instant response caching with zero token consumption.", table_cell_style)]
    ]
    t_arch_full = Table(arch_table_full, colWidths=[110, 140, 200])
    t_arch_full.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5)
    ]))
    story.append(t_arch_full)
    story.append(Spacer(1, 8))
    story.append(Paragraph("<b>Table 9.1:</b> BhashaRAG Platform Architecture Component Stack.", body_style))
    story.append(PageBreak())

    # PAGE 37
    story.append(Paragraph("9.2 High-Fidelity PDF Ingestion & OCR Subsystem", h2_style))
    story.append(Paragraph(
        "Implemented in `services/ocr_engine.py`, the document processor uses PyMuPDF and pdfplumber to perform dual-stage extraction. It inspects page geometry to identify structured tables, converting them into clean `[TABLE]` markdown segments. Images covering $\\ge 10\\%$ of page area are selectively routed for OCR, while pure text pages are extracted instantaneously without OCR overhead.",
        body_style
    ))

    story.append(Paragraph("9.3 Vector Store Manager & Hybrid Search Implementation", h2_style))
    story.append(Paragraph(
        "Implemented in `services/vector_db.py`, the `VectorStoreManager` handles embedding, chunking, and search. Key code listings illustrating the algorithmic solutions are shown below:",
        body_style
    ))
    story.append(Paragraph("<b>Algorithmic Formulation: Generalized Morphological Stemmer</b>", h3_style))
    story.append(Paragraph(
        "```python\ndef _stem(word: str) -> str:\n    \"\"\"Linguistic suffix stripping to match inflected forms without hardcoding.\"\"\"\n    w = word.lower()\n    for suf in ('ing', 'tions', 'tion', 'ies', 'es', 'ed', 'ment', 's'):\n        if w.endswith(suf) and len(w) - len(suf) >= 3:\n            return w[:-len(suf)]\n    return w\n```",
        code_style
    ))
    story.append(Paragraph("<b>Algorithmic Formulation: Symmetric Dense Cosine Hybrid Scoring</b>", h3_style))
    story.append(Paragraph(
        "```python\n# Inside hybrid_search (services/vector_db.py):\nh_sim = max(0.0, float(getattr(h, 'score', 0.0) or 0.0))\ndense_rank_bonus = rrf_k / (rrf_k + dense_added)\ncandidates[h.id] = {\n    'payload': payload,\n    'score': settings.DENSE_WEIGHT * h_sim + 0.15 * dense_rank_bonus,\n}\n# BM25 fusion:\nnorm_bm25 = float(bm25_scores[idx]) / max_bm25\nbm25_rank_bonus = rrf_k / (rrf_k + bm25_added + 1)\nadd = bm25_weight * norm_bm25 + 0.15 * bm25_rank_bonus\n```",
        code_style
    ))
    story.append(Paragraph("<b>Algorithmic Formulation: Same-Page Neighbor Boundary Enforcer</b>", h3_style))
    story.append(Paragraph(
        "```python\n# Enforce neighbor boost strictly on the SAME physical page:\nnkey = (payload.get('doc_id', ''), payload.get('chunk_index', -1) + 1)\nneighbor = self._chunk_by_index.get(nkey)\nif neighbor and self._payload_matches_doc(neighbor['payload'], doc_id):\n    if neighbor['payload'].get('page_number') == payload.get('page_number'):\n        candidates[neighbor['id']]['score'] += boost * settings.NEIGHBOR_BOOST\n```",
        code_style
    ))
    story.append(PageBreak())

    # PAGE 38
    story.append(Paragraph("9.4 Dual-Engine IndicLID & Script Routing", h2_style))
    story.append(Paragraph(
        "Implemented in `services/indic_translator.py`, language identification uses dual FastText models. Incoming queries are scanned for Unicode script blocks. Native-script queries are processed by `indiclid-ftn`, while Latin-script queries are routed through `indiclid-ftr` to detect romanized Indic queries.",
        body_style
    ))

    story.append(Paragraph("9.5 Grounded RAG Pipeline & Multi-Script Citation Extractor", h2_style))
    story.append(Paragraph(
        "Implemented in `services/rag_pipeline.py`, the `GroundedRAGEngine` constructs token-efficient prompts (budgeted to $\\le 3600$ characters) with explicit script directives. It extracts citations across English and Indic scripts using normalized numeral mapping:",
        body_style
    ))
    story.append(Paragraph(
        "```python\n# Multi-Script Citation Pattern (services/rag_pipeline.py):\nnorm_ans = normalize_indic_digits(answer_text)\ncitation_pattern = (\n    r\"(?:Page|p\\.|pp\\.|पृष्ठ|पेज|पान|পৃষ্ঠা|பக்கம்|பேజీ|పుట|ಪುಟ|പേജ്|ਪੰਨਾ|ਪੇਜ|ପୃଷ୍ଠା|صفحہ)\"\n    r\"\\s*[:#-]?\\s*(\\d+)\"\n)\nfor p in re.findall(citation_pattern, norm_ans, re.IGNORECASE):\n    if int(p) in valid_pages:\n        inline_citations.add(int(p))\n```",
        code_style
    ))

    story.append(Spacer(1, 8))
    story.append(Paragraph("9.6 FastAPI RESTful Service Specification", h2_style))
    api_table_full = [
        [Paragraph("<b>HTTP Method & Path</b>", table_header_style), Paragraph("<b>Parameters / Body</b>", table_header_style), Paragraph("<b>Functionality & Response</b>", table_header_style)],
        [Paragraph("POST /api/v1/documents", table_cell_bold), Paragraph("file: UploadFile", table_cell_style), Paragraph("Ingests PDF, runs layout/OCR, chunks & vectors. Returns doc_id.", table_cell_style)],
        [Paragraph("POST /api/v1/chat", table_cell_bold), Paragraph("query, lang, session_id", table_cell_style), Paragraph("Core QA endpoint. Returns answer, citations, sources, & latency.", table_cell_style)],
        [Paragraph("POST /api/v1/sessions", table_cell_bold), Paragraph("None", table_cell_style), Paragraph("Creates a new MongoDB persistent chat session.", table_cell_style)],
        [Paragraph("GET /api/v1/sessions/{id}/messages", table_cell_bold), Paragraph("session_id", table_cell_style), Paragraph("Retrieves historical chat transcript for user session.", table_cell_style)],
        [Paragraph("GET /api/v1/debug/index-stats", table_cell_bold), Paragraph("None", table_cell_style), Paragraph("Returns total Qdrant points count and BM25 index health.", table_cell_style)]
    ]
    t_api_full = Table(api_table_full, colWidths=[130, 110, 210])
    t_api_full.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5)
    ]))
    story.append(t_api_full)
    story.append(PageBreak())

    # =========================================================================
    # APPENDIX A: RAW SURVEY DATASET (PAGES 40, 41)
    # =========================================================================
    story.append(Paragraph("APPENDIX A", subtitle_style))
    story.append(Paragraph("RAW GOOGLE FORM SURVEY DATASET (PART 1: RECORDS 1 TO 13)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=12))

    raw_part1 = [
        [Paragraph("<b>#</b>", table_header_style), Paragraph("<b>Timestamp</b>", table_header_style), Paragraph("<b>Q1 (Freq)</b>", table_header_style), Paragraph("<b>Q2 (Lang)</b>", table_header_style), Paragraph("<b>Q3</b>", table_header_style), Paragraph("<b>Q4 (Reliab.)</b>", table_header_style), Paragraph("<b>Q6 (Drift)</b>", table_header_style), Paragraph("<b>Q7 (Meaning)</b>", table_header_style), Paragraph("<b>Q9 (Trust)</b>", table_header_style)],
        [Paragraph("1", table_cell_style), Paragraph("11/22 20:13", table_cell_style), Paragraph("Several/wk", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Unreliable", table_cell_style), Paragraph("Poor", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("2", table_cell_style), Paragraph("11/22 20:17", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Compl. Rel.", table_cell_style), Paragraph("Excellent", table_cell_style), Paragraph("Accurate", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("3", table_cell_style), Paragraph("11/22 20:20", table_cell_style), Paragraph("Several/wk", table_cell_style), Paragraph("English", table_cell_style), Paragraph("3", table_cell_style), Paragraph("Unreliable", table_cell_style), Paragraph("Poor", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("4", table_cell_style), Paragraph("11/22 20:22", table_cell_style), Paragraph("Several/wk", table_cell_style), Paragraph("English", table_cell_style), Paragraph("5", table_cell_style), Paragraph("Compl. Rel.", table_cell_style), Paragraph("Poor", table_cell_style), Paragraph("Part. Acc.", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("5", table_cell_style), Paragraph("11/22 20:22", table_cell_style), Paragraph("Occasionally", table_cell_style), Paragraph("Hindi", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Unreliable", table_cell_style), Paragraph("Poor", table_cell_style), Paragraph("Part. Acc.", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("6", table_cell_style), Paragraph("11/22 20:26", table_cell_style), Paragraph("Several/wk", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Unreliable", table_cell_style), Paragraph("Compl. Unacc.", table_cell_style), Paragraph("Hallucinated", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("7", table_cell_style), Paragraph("11/22 20:31", table_cell_style), Paragraph("Once/wk", table_cell_style), Paragraph("Gujarati", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Cannot det.", table_cell_style), Paragraph("Poor", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Def. Yes", table_cell_style)],
        [Paragraph("8", table_cell_style), Paragraph("11/22 20:35", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Mostly Rel.", table_cell_style), Paragraph("Average", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("9", table_cell_style), Paragraph("11/22 20:37", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("3", table_cell_style), Paragraph("Part. Rel.", table_cell_style), Paragraph("Average", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Prob. Not", table_cell_style)],
        [Paragraph("10", table_cell_style), Paragraph("11/22 20:37", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("3", table_cell_style), Paragraph("Mostly Rel.", table_cell_style), Paragraph("Poor", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("11", table_cell_style), Paragraph("11/22 20:39", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Unreliable", table_cell_style), Paragraph("Compl. Unacc.", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Def. Yes", table_cell_style)],
        [Paragraph("12", table_cell_style), Paragraph("11/22 20:41", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("Marathi", table_cell_style), Paragraph("3", table_cell_style), Paragraph("Mostly Rel.", table_cell_style), Paragraph("Good", table_cell_style), Paragraph("Cannot det.", table_cell_style), Paragraph("Not sure", table_cell_style)],
        [Paragraph("13", table_cell_style), Paragraph("11/22 20:50", table_cell_style), Paragraph("Several/wk", table_cell_style), Paragraph("English", table_cell_style), Paragraph("3", table_cell_style), Paragraph("Part. Rel.", table_cell_style), Paragraph("Poor", table_cell_style), Paragraph("Cannot det.", table_cell_style), Paragraph("Not sure", table_cell_style)]
    ]
    t_raw1 = Table(raw_part1, colWidths=[20, 55, 60, 45, 20, 60, 65, 65, 55])
    t_raw1.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('ALIGN', (0,0), (0,-1), 'CENTER'),
        ('ALIGN', (4,1), (4,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 1.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.5)
    ]))
    story.append(t_raw1)
    story.append(Spacer(1, 6))
    story.append(Paragraph("<b>Table A.1:</b> Raw Survey Dataset Part 1 (Respondents 1 through 13).", body_style))
    story.append(PageBreak())

    # PAGE 41
    story.append(Paragraph("APPENDIX A (CONTINUED)", subtitle_style))
    story.append(Paragraph("RAW GOOGLE FORM SURVEY DATASET (PART 2: RECORDS 14 TO 26)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=12))

    raw_part2 = [
        [Paragraph("<b>#</b>", table_header_style), Paragraph("<b>Timestamp</b>", table_header_style), Paragraph("<b>Q1 (Freq)</b>", table_header_style), Paragraph("<b>Q2 (Lang)</b>", table_header_style), Paragraph("<b>Q3</b>", table_header_style), Paragraph("<b>Q4 (Reliab.)</b>", table_header_style), Paragraph("<b>Q6 (Drift)</b>", table_header_style), Paragraph("<b>Q7 (Meaning)</b>", table_header_style), Paragraph("<b>Q9 (Trust)</b>", table_header_style)],
        [Paragraph("14", table_cell_style), Paragraph("11/22 20:52", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("2", table_cell_style), Paragraph("Part. Rel.", table_cell_style), Paragraph("Compl. Unacc.", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Not sure", table_cell_style)],
        [Paragraph("15", table_cell_style), Paragraph("11/22 21:00", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("Hindi", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Compl. Rel.", table_cell_style), Paragraph("Excellent", table_cell_style), Paragraph("Accurate", table_cell_style), Paragraph("Def. Yes", table_cell_style)],
        [Paragraph("16", table_cell_style), Paragraph("11/22 21:27", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Compl. Rel.", table_cell_style), Paragraph("Compl. Unacc.", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Def. Yes", table_cell_style)],
        [Paragraph("17", table_cell_style), Paragraph("11/22 21:42", table_cell_style), Paragraph("Occasionally", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Unreliable", table_cell_style), Paragraph("Compl. Unacc.", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Not sure", table_cell_style)],
        [Paragraph("18", table_cell_style), Paragraph("11/22 22:08", table_cell_style), Paragraph("Once/wk", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Compl. Rel.", table_cell_style), Paragraph("Compl. Unacc.", table_cell_style), Paragraph("Accurate", table_cell_style), Paragraph("Not sure", table_cell_style)],
        [Paragraph("19", table_cell_style), Paragraph("11/22 22:10", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Part. Rel.", table_cell_style), Paragraph("Compl. Unacc.", table_cell_style), Paragraph("Hallucinated", table_cell_style), Paragraph("Def. Yes", table_cell_style)],
        [Paragraph("20", table_cell_style), Paragraph("11/22 22:19", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("3", table_cell_style), Paragraph("Part. Rel.", table_cell_style), Paragraph("Average", table_cell_style), Paragraph("Part. Acc.", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("21", table_cell_style), Paragraph("11/22 22:23", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("2", table_cell_style), Paragraph("Compl. Rel.", table_cell_style), Paragraph("Average", table_cell_style), Paragraph("Cannot det.", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("22", table_cell_style), Paragraph("11/22 22:24", table_cell_style), Paragraph("Several/wk", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Part. Rel.", table_cell_style), Paragraph("Poor", table_cell_style), Paragraph("Hallucinated", table_cell_style), Paragraph("Def. Yes", table_cell_style)],
        [Paragraph("23", table_cell_style), Paragraph("11/22 23:58", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("5", table_cell_style), Paragraph("Unreliable", table_cell_style), Paragraph("Compl. Unacc.", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Def. Yes", table_cell_style)],
        [Paragraph("24", table_cell_style), Paragraph("11/23 00:25", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("1", table_cell_style), Paragraph("Part. Rel.", table_cell_style), Paragraph("Excellent", table_cell_style), Paragraph("Part. Acc.", table_cell_style), Paragraph("Def. Yes", table_cell_style)],
        [Paragraph("25", table_cell_style), Paragraph("11/23 08:47", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("2", table_cell_style), Paragraph("Unreliable", table_cell_style), Paragraph("Compl. Unacc.", table_cell_style), Paragraph("Hallucinated", table_cell_style), Paragraph("Prob. Yes", table_cell_style)],
        [Paragraph("26", table_cell_style), Paragraph("11/23 11:17", table_cell_style), Paragraph("Daily", table_cell_style), Paragraph("English", table_cell_style), Paragraph("3", table_cell_style), Paragraph("Part. Rel.", table_cell_style), Paragraph("Poor", table_cell_style), Paragraph("Inaccurate", table_cell_style), Paragraph("Prob. Yes", table_cell_style)]
    ]
    t_raw2 = Table(raw_part2, colWidths=[20, 55, 60, 45, 20, 60, 65, 65, 55])
    t_raw2.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('ALIGN', (0,0), (0,-1), 'CENTER'),
        ('ALIGN', (4,1), (4,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 1.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.5)
    ]))
    story.append(t_raw2)
    story.append(Spacer(1, 6))
    story.append(Paragraph("<b>Table A.2:</b> Raw Survey Dataset Part 2 (Respondents 14 through 26).", body_style))
    story.append(PageBreak())

    # =========================================================================
    # APPENDIX B: AUTOMATED TEST SUITE LOGS (PAGE 42)
    # =========================================================================
    story.append(Paragraph("APPENDIX B", subtitle_style))
    story.append(Paragraph("AUTOMATED TEST SUITE VERIFICATION LOGS (12/12 PASSING)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=12))

    test_table_full = [
        [Paragraph("<b>Test Module / Objective</b>", table_header_style), Paragraph("<b>Target Subsystem</b>", table_header_style), Paragraph("<b>Observed Result / Metrics</b>", table_header_style), Paragraph("<b>Status</b>", table_header_style)],
        [Paragraph("1. Configuration Defaults", table_cell_bold), Paragraph("`config.py`", table_cell_style), Paragraph("LLM: openai/gpt-oss-20b, Budget: 3600, Chunks: 240 words", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("2. MongoDB Persistence", table_cell_bold), Paragraph("`services/database.py`", table_cell_style), Paragraph("Verified 2 messages inserted, read, cleared: 2", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("3. IndicLID Language Classifier", table_cell_bold), Paragraph("`services/indic_translator.py`", table_cell_style), Paragraph("Verified en/Latin, hi/Native, bn/Native, ta/Native", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("4. Hybrid Vector & BM25 Search", table_cell_bold), Paragraph("`services/vector_db.py`", table_cell_style), Paragraph("Retrieved 5 chunks in 0.154s, Top Page: 22", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("5. Grounded RAG Answer Generation", table_cell_bold), Paragraph("`services/rag_pipeline.py`", table_cell_style), Paragraph("Elapsed: 0.60s, Strict Citations: [12]", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("6. In-Memory Response Caching", table_cell_bold), Paragraph("`services/rag_pipeline.py`", table_cell_style), Paragraph("Cache Latency: 0.17ms (0 LLM Tokens consumed)", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("7. Relevance Score Gating", table_cell_bold), Paragraph("`services/rag_pipeline.py`", table_cell_style), Paragraph("Successfully blocked ungrounded query (Score 0.02 < 0.10)", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("8. GET /api/v1/debug/index-stats", table_cell_bold), Paragraph("`main.py` FastAPI", table_cell_style), Paragraph("Points count: 414 in local Qdrant collection", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("9. POST /api/v1/chat (English)", table_cell_bold), Paragraph("`main.py` FastAPI", table_cell_style), Paragraph("Elapsed: 0.54s, Citations: [22]", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("10. POST /api/v1/chat (Cache Hit)", table_cell_bold), Paragraph("`main.py` FastAPI", table_cell_style), Paragraph("Elapsed: 0.063s (Speedup: 8.6x)", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("11. POST /api/v1/chat (Hindi Native)", table_cell_bold), Paragraph("`main.py` FastAPI", table_cell_style), Paragraph("Elapsed: 0.96s, Language: hi, Script: Devanagari", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)],
        [Paragraph("12. POST /api/v1/chat (Romanized Indic)", table_cell_bold), Paragraph("`main.py` FastAPI", table_cell_style), Paragraph("Elapsed: 0.67s, Script: Latin Indic", table_cell_style), Paragraph("<font color='green'><b>PASS</b></font>", table_cell_style)]
    ]
    t_test_full = Table(test_table_full, colWidths=[120, 100, 200, 45])
    t_test_full.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_table_alt]),
        ('ALIGN', (3,1), (3,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2)
    ]))
    story.append(t_test_full)
    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>Table B.1:</b> Automated Test Suite Verification Results across all 12 modules.", body_style))
    story.append(PageBreak())

    # =========================================================================
    # APPENDIX C: MATHEMATICAL DERIVATIONS & TOKEN BUDGETS (PAGE 43)
    # =========================================================================
    story.append(Paragraph("APPENDIX C", subtitle_style))
    story.append(Paragraph("MATHEMATICAL FORMULATIONS & TOKEN BUDGETS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=15))

    story.append(Paragraph("C.1 Formulation of Symmetric Dense Cosine Hybrid Scoring", h2_style))
    story.append(Paragraph(
        "To resolve the cross-lingual RRF score collapse, BhashaRAG formulates a symmetric score function combining dense cosine similarity, rank decay, normalized BM25 term weighting, and lexical token overlap:",
        body_style
    ))
    story.append(Paragraph(
        "$$\\text{Score}_{\\text{hybrid}}(d) = \\omega_{\\text{dense}} \\cdot h_{\\text{sim}}(d) + \\omega_{\\text{rank}} \\cdot \\frac{k}{k + \\text{rank}_{\\text{dense}}(d)} + \\omega_{\\text{bm25}} \\cdot \\frac{\\text{BM25}(d)}{\\max(\\text{BM25})} + \\omega_{\\text{overlap}} \\cdot J(q, d)$$",
        code_style
    ))
    story.append(Paragraph(
        "where $h_{\\text{sim}}(d) = \\max(0, \\text{CosineSim}(\\mathbf{q}, \\mathbf{d}))$, $k = 60$, $\\omega_{\\text{dense}} = 0.50$, $\\omega_{\\text{rank}} = 0.15$, $\\omega_{\\text{bm25}} = 0.50$, and $\\omega_{\\text{overlap}} = 0.20$. For cross-lingual queries where $\\text{BM25} = 0$, a genuine semantic match ($h_{\\text{sim}} \\approx 0.78$) achieves $\\text{Score} \\approx 0.54$, safely passing the safety gate floor ($\\text{Floor} = 0.10$).",
        body_style
    ))

    story.append(Paragraph("C.2 Dynamic Prompt Context Budgeting", h2_style))
    story.append(Paragraph(
        "To prevent generative latency inflation and context window exhaustion while preserving multi-section evidence, BhashaRAG dynamically calculates per-chunk character capacity:",
        body_style
    ))
    story.append(Paragraph(
        "$$\\text{Cap}_{\\text{chunk}} = \\max\\left(\\text{MIN\\_CHARS}, \\; \\left\\lfloor \\frac{\\text{CTX\\_BUDGET}}{|C|} \\right\\rfloor\\right)$$",
        code_style
    ))
    story.append(Paragraph(
        "where $\\text{CTX\\_BUDGET} = 3,600$ characters, $\\text{MIN\\_CHARS} = 600$ characters, and $|C|$ is the number of retrieved context chunks. Truncation is enforced strictly at sentence boundaries (`. `, `! `, `? `, `\\n`), preserving syntactic integrity and eliminating mid-sentence prompt cuts.",
        body_style
    ))

    # Build PDF with custom NumberedCanvas
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated PDF: {filename}")

if __name__ == "__main__":
    out_file = sys.argv[1] if len(sys.argv) > 1 else "D:/sakshi/Multilingual_RAG_Comprehensive_Project_Report.pdf"
    build_pdf(out_file)

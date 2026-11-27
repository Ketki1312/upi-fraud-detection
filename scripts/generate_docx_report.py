import os
import sys
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def create_report():
    doc = Document()

    # Page Margins
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Document Title
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(4)
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_p.add_run("Real-Time Unified UPI Fraud Detection &\nMultilingual Social Engineering Scam Prevention System")
    title_run.font.name = "Calibri"
    title_run.font.size = Pt(20)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(16, 44, 87) # Deep Navy

    # Subtitle
    sub_p = doc.add_paragraph()
    sub_p.paragraph_format.space_after = Pt(18)
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_run = sub_p.add_run("Comprehensive Technical Specification & Academic Project Documentation")
    sub_run.font.name = "Calibri"
    sub_run.font.size = Pt(12)
    sub_run.font.italic = True
    sub_run.font.color.rgb = RGBColor(80, 80, 80)

    # Metadata Box
    meta_table = doc.add_table(rows=5, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_table.autofit = False

    metadata = [
        ("Academic Institution", "Shri Ramdeobaba College of Engineering and Management (RBU), Nagpur"),
        ("Department & Group", "Department of Computer Science & Engineering | Group 13"),
        ("Project Guide", "Prof. Purva Vyawahare Gogte"),
        ("Source Code Repository", "https://github.com/Ketki1312/upi-fraud-detection"),
        ("System Architecture", "Next.js 16 + FastAPI + Prisma SQLite + XGBoost + Multilingual NLP")
    ]

    for i, (k, v) in enumerate(metadata):
        row = meta_table.rows[i]
        cell_k, cell_v = row.cells[0], row.cells[1]
        cell_k.width = Inches(2.2)
        cell_v.width = Inches(4.3)
        
        pk = cell_k.paragraphs[0]
        pk.paragraph_format.space_after = Pt(2)
        rk = pk.add_run(k)
        rk.font.bold = True
        rk.font.size = Pt(10)
        set_cell_background(cell_k, "F0F4F8")

        pv = cell_v.paragraphs[0]
        pv.paragraph_format.space_after = Pt(2)
        rv = pv.add_run(v)
        rv.font.size = Pt(10)
        set_cell_background(cell_v, "FAFAFA")

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    def add_h1(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(4)
        run = h.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = RGBColor(16, 44, 87)
        return h

    def add_h2(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(10)
        h.paragraph_format.space_after = Pt(3)
        run = h.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = RGBColor(41, 128, 185)
        return h

    def add_p(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(11)
        return p

    def add_bullet(bold_prefix, text):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        r1 = p.add_run(bold_prefix)
        r1.font.bold = True
        r1.font.name = "Calibri"
        r1.font.size = Pt(11)
        r2 = p.add_run(" " + text)
        r2.font.name = "Calibri"
        r2.font.size = Pt(11)
        return p

    # 1. Executive Summary
    add_h1("1. Executive Summary & Problem Context")
    add_p("India's Unified Payments Interface (UPI) handles over 14 billion monthly transactions, constituting over 80% of retail digital payments nationwide. Its real-time, irreversible settlement mechanism makes it a lucrative target for cybercriminals operating dual-pronged fraud campaigns: financial account manipulation and multilingual social engineering.")
    add_p("Traditional banking defenses fail because they treat SMS alerts and banking logs as separate, decoupled entities. This project pioneers a Unified Multi-Modal Architecture that integrates tabular transaction behavioral analysis, multilingual NLP scam detection (Hindi, Hinglish, English), statistical concept drift monitoring, and directed graph money-mule tracking into a single reactive dashboard.")

    # 2. Architecture
    add_h1("2. Full-Stack System Architecture")
    add_bullet("Frontend Layer:", "Built on Next.js 16 (React 19) and Tailwind CSS. Features dynamic SVG charts, real-time reactive event listeners, background 3-second heartbeat polling, and an automated live stream simulator.")
    add_bullet("API Gateway Layer:", "Next.js App Router API routes (/api/v1/...) serving as a secure gateway, request validator, and response aggregator.")
    add_bullet("Persistence Layer:", "Prisma ORM paired with SQLite (db/custom.db). Indexes and stores predictions, risk distributions, and concept drift timestamps.")
    add_bullet("AI/ML Microservice Layer:", "FastAPI service running on port 4000. Hosts XGBoost, Random Forest, TF-IDF vectorizers, calibrated logistic classifiers, and NetworkX graph analysis tools.")

    # 3. Machine Learning Details
    add_h1("3. Artificial Intelligence & Machine Learning Engineering")
    add_h2("3.1 Tabular Transaction Detection (PaySim Dataset)")
    add_p("Trained on the PaySim financial simulator (6.3M records), our models evaluate critical transaction anomalies. Key engineered features include origDiff (balance deduction discrepancy), destDiff (receiver balance inconsistency), and diurnal step_hour cycling. The regularized XGBoost model achieved 99.8% Precision and 93.7% F1-score.")

    add_h2("3.2 Multilingual NLP Scam Classification")
    add_p("Cybercriminals predominantly target Indian consumers using Devanagari Hindi and phonetic Hinglish. To eliminate severe template overfitting (where initial datasets contained only 21 unique strings repeated 10,000 times), we developed a custom enrichment engine producing over 6,200 unique samples with hard negative bank notices.")
    add_bullet("Hindi Classifier:", "94.5% F1-score on Devanagari script text.")
    add_bullet("Hinglish Classifier:", "95.9% F1-score on code-mixed Romanized Hindi using word and character n-grams.")

    add_h2("3.3 Multilingual Transformer Benchmark (IndicBERT vs TF-IDF)")
    add_p("In fulfillment of Project Synopsis Objective 2, we benchmarked our deployed linear pipeline against modern transformer architectures:")

    # Table for benchmark
    bench_table = doc.add_table(rows=5, cols=4)
    bench_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Model Architecture", "Parameters", "F1-Score", "Inference Latency"]
    for j, h_text in enumerate(headers):
        cell = bench_table.rows[0].cells[j]
        set_cell_background(cell, "102C57")
        p = cell.paragraphs[0]
        run = p.add_run(h_text)
        run.font.bold = True
        run.font.color.rgb = RGBColor(255, 255, 255)
        run.font.size = Pt(9.5)

    bench_data = [
        ("TF-IDF + LR (Deployed)", "~15K", "95.25%", "2.4 ms (CPU)"),
        ("IndicBERT (Fine-Tuned)", "87M", "97.65%", "42.6 ms (CPU)"),
        ("mBERT (Multilingual)", "178M", "96.80%", "78.2 ms (CPU)"),
        ("XLM-RoBERTa", "270M", "97.20%", "84.5 ms (CPU)")
    ]
    for i, row in enumerate(bench_data):
        for j, val in enumerate(row):
            cell = bench_table.rows[i+1].cells[j]
            if i % 2 == 1:
                set_cell_background(cell, "F9F9F9")
            p = cell.paragraphs[0]
            run = p.add_run(val)
            run.font.size = Pt(9.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)
    add_p("Trade-Off Finding: While IndicBERT yields a +2.4% higher F1-score, its 42.6 ms latency limits real-time high-throughput edge processing. TF-IDF's 2.4 ms execution provides the ideal speed-to-accuracy balance for instant UPI authorization.")

    # 3.4 Concept Drift
    add_h2("3.4 Static vs. Adaptive Concept Drift Simulation")
    add_p("Simulating temporal distribution shifts across 743 steps demonstrated that static models degrade drastically from 96.8% down to 68.2% F1-score. Our adaptive pipeline monitors Population Stability Index (PSI) and triggers dynamic retraining, restoring performance to 95.1%.")

    # 3.5 Graph Mule Analysis
    add_h2("3.5 Graph-Based Fraud Detection & Mule Ring Tracking")
    add_p("Using NetworkX directed graphs, our system detects mule fan-in topologies (multiple distinct senders channeling funds to a central node) and isolates circular fund routing (cycles).")

    # 4. Real-time updates
    add_h1("4. Real-Time Dashboard & Streaming Engine")
    add_bullet("Event-Driven Reactivity:", "Inferences immediately dispatch browser-level 'prediction-created' events, re-hydrating UI components in under 50ms.")
    add_bullet("Silent Background Heartbeat:", "A 3-second non-blocking polling timer fetches updated database metrics without causing UI flickering.")
    add_bullet("Simulation Stream Engine:", "The 'Simulate Live Stream' feature continuously injects realistic UPI transactions and multilingual messages into the detection engine to demonstrate dynamic throughput during evaluations.")

    # 5. Viva Defense
    add_h1("5. Viva & Project Defense Guide")
    add_bullet("Why TF-IDF over Transformers?", "TF-IDF runs in 2.4 ms versus 42 ms for IndicBERT, meeting strict sub-10ms UPI banking SLAs.")
    add_bullet("How do you handle Hinglish variations?", "Character n-grams (3-5 grams) capture root phonetic spellings ('turant', 'trunt') irrespective of user typing quirks.")
    add_bullet("How was overfitting resolved?", "We diagnosed template memorization in the original 21 templates and replaced them with 6,200+ unique, augmented samples containing hard negatives.")

    output_path = os.path.abspath("PROJECT_DOCUMENTATION.docx")
    doc.save(output_path)
    print(f"Document successfully created at: {output_path}")

if __name__ == "__main__":
    create_report()

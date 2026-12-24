"""
Generates the 9-slide presentation deck for CS-251 Group 04 — Topic T6
(Weeks 16-17, 4-5 minute presentation + viva) using python-pptx.
"""

from __future__ import annotations

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

NAVY = RGBColor(0x16, 0x3A, 0x5F)
DARK = RGBColor(0x1C, 0x24, 0x2B)
MUTED = RGBColor(0x47, 0x55, 0x69)
ACCENT = RGBColor(0x2B, 0x7B, 0xBA)
GREEN = RGBColor(0x1E, 0x7E, 0x34)
LIGHT_BG = RGBColor(0xF1, 0xF5, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def add_header(slide, title: str, subtitle: str = "", page_num: int = 0) -> None:
    # Top navy bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.95))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.12), Inches(11.5), Inches(0.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = WHITE

    if subtitle:
        sb = slide.shapes.add_textbox(Inches(0.5), Inches(0.58), Inches(11.5), Inches(0.32))
        stf = sb.text_frame
        sp = stf.paragraphs[0]
        sp.text = subtitle
        sp.font.size = Pt(12)
        sp.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    if page_num > 0:
        ft = slide.shapes.add_textbox(Inches(0.5), Inches(7.1), Inches(12.33), Inches(0.3))
        ftf = ft.text_frame
        fp = ftf.paragraphs[0]
        fp.text = f"NUST–SEECS | CS-251 Fall 2026 | Group 04 — Topic T6: String Matching   •   Slide {page_num}"
        fp.font.size = Pt(10)
        fp.font.color.rgb = MUTED
        fp.alignment = PP_ALIGN.RIGHT


def add_bullets(slide, left, top, width, height, items, font_size=14):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        if isinstance(item, tuple):
            lead, rest = item
            r1 = p.add_run()
            r1.text = f"• {lead}: "
            r1.font.bold = True
            r1.font.size = Pt(font_size)
            r1.font.color.rgb = NAVY
            r2 = p.add_run()
            r2.text = rest
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = DARK
        else:
            p.text = f"• {item}"
            p.font.size = Pt(font_size)
            p.font.color.rgb = DARK


def build_presentation() -> None:
    root = Path(__file__).resolve().parent.parent
    res_dir = root / "results"
    pres_dir = root / "presentation"
    pres_dir.mkdir(parents=True, exist_ok=True)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ------------------------------------------------------------------
    # Slide 1: Title Slide
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()

    accent_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.4), Inches(0.12), Inches(4.5))
    accent_bar.fill.solid()
    accent_bar.fill.fore_color.rgb = RGBColor(0x38, 0xBD, 0xF8)
    accent_bar.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(1.2), Inches(1.4), Inches(11.2), Inches(4.8))
    tf = tb.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "NUST–SEECS  |  CS-251 Design and Analysis of Algorithms  |  BSCS-13A (Fall 2026)"
    p.font.size = Pt(14)
    p.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)

    p2 = tf.add_paragraph()
    p2.text = "Comparative Design and Experimental Analysis of Exact String Matching Algorithms"
    p2.font.size = Pt(34)
    p2.font.bold = True
    p2.font.color.rgb = WHITE
    p2.space_before = Pt(14)

    p3 = tf.add_paragraph()
    p3.text = "Topic T6: Naïve, Rabin–Karp, and Knuth–Morris–Pratt (KMP)"
    p3.font.size = Pt(20)
    p3.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
    p3.space_before = Pt(10)

    p4 = tf.add_paragraph()
    p4.text = (
        "Group 04:\n"
        "  • Syed Danish Abbas (463657) — Coordinator, Naïve Algorithm, CLI & Test Suite\n"
        "  • Muhammad Waleed Younas (461215) — Rabin–Karp, Hash Collisions & Server-Log Case Study\n"
        "  • Muhammad Ahmad (479599) — KMP Algorithm, Timing/Memory Harness & Figures\n\n"
        "Instructor: Dr. Adnan Rashid"
    )
    p4.font.size = Pt(15)
    p4.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
    p4.space_before = Pt(24)

    # ------------------------------------------------------------------
    # Slide 2: Problem Model & Central Question
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "1. Problem Formulation & Central Question", "Presenter: Syed Danish Abbas (463657)", 2)

    qbox = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(1.25), Inches(12.1), Inches(0.95))
    qbox.fill.solid()
    qbox.fill.fore_color.rgb = LIGHT_BG
    qbox.line.color.rgb = ACCENT
    qtf = qbox.text_frame
    qtf.word_wrap = True
    qp = qtf.paragraphs[0]
    qp.text = "Central Question: Which exact string-matching algorithm (Naïve, Rabin–Karp, or KMP) is most suitable under which input conditions, and why?"
    qp.font.size = Pt(16)
    qp.font.bold = True
    qp.font.color.rgb = NAVY

    add_bullets(
        s2, 0.6, 2.45, 12.0, 4.4,
        [
            ("Input", "Text T[0..n−1] of length n and pattern P[0..m−1] of length m (1 ≤ m ≤ n) over an ASCII/byte alphabet Σ (|Σ| ≤ 256)."),
            ("Output", "All 0-based starting indices s where T[s..s+m−1] = P, including overlapping occurrences (e.g., 'aa' in 'aaaa' → [0, 1, 2]), plus total count."),
            ("Scope & Fairness", "Exact, case-sensitive single-pattern matching implemented strictly with Python 3 standard library using explicit character-level loops."),
            ("Why It Matters", "Core primitive in log forensics, intrusion detection, bioinformatics, and text indexing — where constant factors, memory, and adversarial worst cases diverge sharply."),
        ],
        font_size=16,
    )

    # ------------------------------------------------------------------
    # Slide 3: Algorithms & Implementation-Linked Complexity
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "2. Prescribed Algorithms & Complexity Summary", "All Members (Naïve • Rabin–Karp • KMP)", 3)

    rows, cols = 4, 5
    tbl_shape = s3.shapes.add_table(rows, cols, Inches(0.5), Inches(1.3), Inches(12.33), Inches(4.2))
    tbl = tbl_shape.table
    headers = ["Algorithm & Owner", "Preproc.", "Expected / Best Time", "Worst-Case Time", "Aux. Space & Mechanism"]
    data = [
        ["Naïve\n(Danish, 463657)", "O(1)", "Ω(n) / O(n) on large |Σ|", "O((n−m+1)m)\n= O(nm)", "O(1) — Nested shift & char-comparison loops; zero auxiliary arrays."],
        ["Rabin–Karp\n(Waleed, 461215)", "Θ(m)", "O(n + km)\n(large prime q=10⁹+7)", "O((n−m+1)m)\n= O(nm)", "O(1) — Rolling polynomial hash mod q + explicit char verification on hash hit."],
        ["KMP\n(Ahmad, 479599)", "Θ(m)", "Θ(n + m)", "Θ(n + m)\n(≤ 2n scan cmps)", "Θ(m) — Prefix-function array π[0..m−1]; zero backtracking on T."],
    ]
    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.bold = True
        p.font.size = Pt(13)
        p.font.color.rgb = WHITE

    for r, row_vals in enumerate(data, start=1):
        for c, val in enumerate(row_vals):
            cell = tbl.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = LIGHT_BG if r % 2 == 0 else WHITE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(12.5)
            p.font.color.rgb = DARK
            if c == 0:
                p.font.bold = True
                p.font.color.rgb = NAVY

    add_bullets(
        s3, 0.5, 5.75, 12.3, 1.2,
        [
            ("Correctness Basis", "Naïve: shift/match loop invariants; Rabin–Karp: rolling-hash induction + exact verification (0 false positives/negatives); KMP: prefix-border invariant + potential Φ = q."),
        ],
        font_size=13.5,
    )

    # ------------------------------------------------------------------
    # Slide 4: Validation & Experimental Setup
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "3. Correctness Validation & Experimental Controls", "Presenter: Muhammad Ahmad (479599)", 4)

    add_bullets(
        s4, 0.5, 1.3, 5.9, 5.5,
        [
            ("66/66 Pytest Checks Passing", "Hand-checkable edge cases ('aa' in 'aaaa', start/end, no match, m=1, m=n, m>n, case sensitivity, bytes)."),
            ("Forced Collision Safety", "Rabin–Karp tested with tiny moduli q ∈ {2, 3, 7, 13, 101} — spurious hits occur, yet 0 false positives survive verification."),
            ("Universal Cross-Check", "Every benchmark run asserts Naïve == Rabin–Karp == KMP == Python str.find."),
            ("Fair Timing Protocol", "time.perf_counter_ns(), median of 7 runs, seed 251, 60 s cap; I/O, generation, instrumentation & tracemalloc strictly excluded."),
        ],
        font_size=14,
    )

    add_bullets(
        s4, 6.7, 1.3, 6.1, 5.5,
        [
            ("Machine & Environment", "Intel Core i5-1335U (12 logical cores), 15.47 GB RAM, Linux WSL2, conda env cs251_t6 (Python 3.11.18, matplotlib 3.11.2)."),
            ("Six Controlled Families", "Natural English (Moby-Dick, Gutenberg #2701), Random |Σ| ∈ {2, 4, 26}, Adverse Unary (aⁿ with aᵐ⁻¹b & aᵐ), Repeated-Prefix ((aaab)*)."),
            ("Scale Grid", "n ∈ {10⁴, 31.6k, 10⁵, 316k, 10⁶} and m ∈ {5, 20, 100, 500}, both successful & unsuccessful searches."),
            ("Four Metrics", "Median runtime (ms), exact character comparisons, RK spurious hits, and peak auxiliary memory (tracemalloc)."),
        ],
        font_size=14,
    )

    # ------------------------------------------------------------------
    # Slide 5: Natural English & Alphabet-Size Results
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "4. Natural English & Alphabet-Size Scaling", "Presenter: Syed Danish Abbas (463657)", 5)
    s5.shapes.add_picture(str(res_dir / "fig1_natural_english_runtime.png"), Inches(0.45), Inches(1.15), width=Inches(6.2))
    s5.shapes.add_picture(str(res_dir / "fig2_alphabet_size_runtime.png"), Inches(6.75), Inches(1.15), width=Inches(6.2))
    add_bullets(
        s5, 0.5, 4.75, 12.3, 2.2,
        [
            ("Natural English (n = 10⁶, m = 20)", "Naïve (81.8 ms hit / 74.9 ms miss) rivals KMP (105.2 / 59.2 ms) and beats Rabin–Karp (334.5 / 162.3 ms) by 2–4×."),
            ("Why?", "Large alphabets trigger immediate mismatches: Naïve averages 1.0007 cmp/char on English and 1.0397 on |Σ|=26 (theory 1/(1−1/26) = 1.0400)."),
            ("Small Alphabets", "On binary |Σ|=2, Naïve climbs to 1.9970 cmp/char (theory 2.0000), closing the gap with KMP (1.4727 cmp/char)."),
        ],
        font_size=13.5,
    )

    # ------------------------------------------------------------------
    # Slide 6: Adverse Inputs & Pattern-Length Scaling
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "5. Adverse & Repeated-Prefix Inputs: Linear vs Quadratic", "Presenter: Muhammad Ahmad (479599)", 6)
    s6.shapes.add_picture(str(res_dir / "fig3_adverse_inputs_runtime.png"), Inches(0.45), Inches(1.15), width=Inches(6.3))
    s6.shapes.add_picture(str(res_dir / "fig4_pattern_length_scaling.png"), Inches(6.85), Inches(1.15), width=Inches(6.1))
    add_bullets(
        s6, 0.5, 4.65, 12.3, 2.3,
        [
            ("Adverse Miss (aⁿ, P = a⁴⁹⁹b, n = 10⁵, m = 500)", "Naïve explodes to 2,582.6 ms — 143× slower than KMP (18.0 ms) and 133× slower than Rabin–Karp (19.4 ms)."),
            ("Adverse All-Match (aⁿ, P = a⁵⁰⁰, n = 10⁵, m = 500)", "BOTH Naïve (2,738.5 ms) and Rabin–Karp (3,523.7 ms) explode — KMP (21.9 ms) is 125×–161× faster!"),
            ("Repeated-Prefix ((aaab)*, n = 10⁶, m = 20)", "KMP (91.9–95.0 ms) is 3.7×–3.9× faster than Naïve (354.9–359.7 ms) thanks to prefix-table jumps."),
        ],
        font_size=13.5,
    )

    # ------------------------------------------------------------------
    # Slide 7: Rabin-Karp Collisions & Memory Evidence
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "6. Rabin–Karp Collisions, Comparisons & Memory", "Presenter: Muhammad Waleed Younas (461215)", 7)
    s7.shapes.add_picture(str(res_dir / "fig5_hash_collisions.png"), Inches(0.45), Inches(1.15), width=Inches(6.15))
    s7.shapes.add_picture(str(res_dir / "fig6_comparisons_and_memory.png"), Inches(6.75), Inches(1.15), width=Inches(6.2))
    add_bullets(
        s7, 0.5, 4.75, 12.3, 2.2,
        [
            ("Hash-Collision Law Confirmed", "Spurious hits track (n−m+1)/q within ~1% (14,337 at q=7 → 1,006 at q=101 → 0 at q=10⁹+7)."),
            ("Comparisons vs Wall-Clock Time", "RK executes 0 comparisons on miss (q=10⁹+7) yet is 2–3× slower than Naïve/KMP due to per-shift rolling modular arithmetic."),
            ("Auxiliary Space (tracemalloc)", "Naïve (188–216 B) & RK (332–392 B) stay strictly O(1), while KMP scales linearly Θ(m) (196 B at m=5 → 792 KiB at m=20,000)."),
        ],
        font_size=13.5,
    )

    # ------------------------------------------------------------------
    # Slide 8: Server-Log Case Study
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "7. Case Study: 50,000-Line Server-Log Incident Search", "Presenter: Muhammad Waleed Younas (461215)", 8)
    s8.shapes.add_picture(str(res_dir / "fig7_case_study_incidents.png"), Inches(0.55), Inches(1.15), width=Inches(12.2))
    add_bullets(
        s8, 0.55, 5.25, 12.2, 1.8,
        [
            ("Setup", "50,000-line (4.26 MB) server/SSH log (seed 251); 4 planted signatures mapped from byte offsets to 1-based line numbers via bisect."),
            ("100% Triple Validation", "All 3 algorithms match planted ground truth, system grep -ob -F, and a 30-line hand-checked excerpt (lines 104, 112, 119, 126)."),
            ("Practical Takeaway", "Naïve (400–562 ms) and KMP (378–898 ms) scan 4.26 MB ~2.5× faster than Rabin–Karp (1.1–1.7 s); KMP also prevents adversarial log DoS."),
        ],
        font_size=13,
    )

    # ------------------------------------------------------------------
    # Slide 9: Decision Guide & Live Demo
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "8. Answering the Central Question: Which Algorithm When?", "All Members — Conclusion & Live Demo", 9)

    add_bullets(
        s9, 0.6, 1.25, 12.1, 4.1,
        [
            ("Choose Naïve when...", "Searching trusted, high-entropy natural text or ASCII logs with short patterns — lowest constant factor (~1.00–1.04 cmp/char) and O(1) memory."),
            ("Choose KMP when...", "Inputs are untrusted, periodic, small-alphabet (DNA/binary), or streaming — sole strict worst-case Θ(n+m) guarantee (up to 143×–161× faster on adverse inputs) for Θ(m) memory."),
            ("Choose Rabin–Karp when...", "Matching multiple equal-length patterns simultaneously (amortizing rolling-hash cost via a hash set) or when O(1) auxiliary space is required on very long patterns with large prime q."),
        ],
        font_size=15.5,
    )

    dbox = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(5.35), Inches(12.1), Inches(1.35))
    dbox.fill.solid()
    dbox.fill.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    dbox.line.fill.background()
    dtf = dbox.text_frame
    dtf.word_wrap = True
    dp = dtf.paragraphs[0]
    dp.text = "Reproducible CLI & Verification Commands (conda env: cs251_t6):"
    dp.font.size = Pt(12)
    dp.font.bold = True
    dp.font.color.rgb = RGBColor(0x38, 0xBD, 0xF8)
    dp2 = dtf.add_paragraph()
    dp2.text = (
        "$ ./run_algorithm --algorithm kmp --input data/server_log.txt --pattern \"ERROR 503\" --repeats 7\n"
        "$ pytest -v tests/   # 66/66 correctness, collision, CLI & grep -ob validation tests"
    )
    dp2.font.name = "DejaVu Sans Mono"
    dp2.font.size = Pt(12)
    dp2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
    dp2.space_before = Pt(6)

    pptx_path = pres_dir / "CS251_Group04_T6_Presentation.pptx"
    prs.save(str(pptx_path))
    print(f"Saved {pptx_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_presentation()

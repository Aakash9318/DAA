"""Generate Aakash's distinct executive-styled Phase 1-5 Capstone Report (.docx)."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
OUT_DOCX = ROOT / "2501410038_Aakash_DAA_Capstone_Report.docx"


def _shade(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def _callout_box(doc: Document, heading: str, body: str) -> None:
    """Create a distinct left-bordered shaded callout box."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.15)
    p.paragraph_format.right_indent = Inches(0.15)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(8)

    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFF1F2"/>'))
    pPr.append(
        parse_xml(
            f'<w:pBdr {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="24" w:space="10" w:color="9F1239"/>'
            f"</w:pBdr>"
        )
    )

    r_h = p.add_run(f"{heading}\n")
    r_h.bold = True
    r_h.font.name = "Georgia"
    r_h.font.size = Pt(10)
    r_h.font.color.rgb = RGBColor(0x88, 0x13, 0x37)

    r_b = p.add_run(body)
    r_b.font.name = "Calibri"
    r_b.font.size = Pt(9.8)
    r_b.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)


def _section_heading(doc: Document, text: str, level: int = 1) -> None:
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.name = "Georgia"
        r.font.color.rgb = RGBColor(0x88, 0x13, 0x37) if level == 1 else RGBColor(0x1E, 0x3A, 0x8A)


def _styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    hdr_hex: str = "881337",
    alt_hex: str = "FFF1F2",
) -> None:
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    for i, text in enumerate(headers):
        c = tbl.rows[0].cells[i]
        c.text = text
        _shade(c, hdr_hex)
        for p in c.paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_i, row in enumerate(rows):
        cells = tbl.add_row().cells
        bg = alt_hex if r_i % 2 == 1 else "FFFFFF"
        for c_i, val in enumerate(row):
            cells[c_i].text = str(val)
            _shade(cells[c_i], bg)
            for p in cells[c_i].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)


def _code(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>'))
    r = p.add_run(text)
    r.font.name = "Menlo"
    r.font.size = Pt(7.4)
    r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)


def _fig(doc: Document, img_path: Path, caption: str, width_in: float = 6.2) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(img_path), width=Inches(width_in))
    cap = doc.add_paragraph(caption)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in cap.runs:
        r.italic = True
        r.font.size = Pt(8.8)
        r.font.color.rgb = RGBColor(0x47, 0x55, 0x69)


def main() -> None:
    bench = json.loads((ROOT / "outputs" / "benchmark_results.json").read_text(encoding="utf-8"))
    mini_trace = (ROOT / "outputs" / "traces" / "faridabad_mini_trace.txt").read_text(encoding="utf-8")

    doc = Document()
    doc.core_properties.author = "Aakash"
    doc.core_properties.title = "Mini-Courier Planner — DAA Capstone Report (2501410038)"

    for sec in doc.sections:
        sec.top_margin = Inches(0.75)
        sec.bottom_margin = Inches(0.75)
        sec.left_margin = Inches(0.75)
        sec.right_margin = Inches(0.75)
        sec.different_first_page_header_footer = True
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hdr.add_run("Aakash (2501410038)  |  Mini-Courier Planner  |  ETCCDA302")
        hr.font.size = Pt(8.5)
        hr.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10.5)

    # ------------------------------------------------------------------
    # Dedicated Cover Page
    # ------------------------------------------------------------------
    uni = doc.add_paragraph()
    uni.alignment = WD_ALIGN_PARAGRAPH.CENTER
    uni.paragraph_format.space_before = Pt(24)
    r1 = uni.add_run("K.R. MANGALAM UNIVERSITY\nGURUGRAM, HARYANA\n\n")
    r1.bold = True
    r1.font.name = "Georgia"
    r1.font.size = Pt(16)
    r1.font.color.rgb = RGBColor(0x88, 0x13, 0x37)

    ttl = doc.add_paragraph()
    ttl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = ttl.add_run("CAPSTONE ASSIGNMENT TECHNICAL REPORT\n")
    r2.bold = True
    r2.font.name = "Georgia"
    r2.font.size = Pt(13)
    r2.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    r3 = ttl.add_run("Mini-Courier Planner: Integrated Sorting, Dynamic Programming,\nDijkstra Shortest Paths & TSP Route Optimization\n\n")
    r3.bold = True
    r3.font.size = Pt(14)
    r3.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    _styled_table(
        doc,
        ["Submission Field", "Details"],
        [
            ["Student Name", "Aakash"],
            ["Roll Number", "2501410038"],
            ["Programme & Branch", "B.Tech CSE (Cybersecurity) — 3rd Semester"],
            ["Course Title & Code", "Design & Analysis of Algorithms (ETCCDA302)"],
            ["Faculty Name", "Dr. Shweta Agarwal"],
            ["Network Focus", "Faridabad – Noida Industrial Courier Corridor"],
            ["Evaluation Platform", "Zosima / GitHub Repository"],
        ],
        hdr_hex="1E3A8A",
        alt_hex="EFF6FF",
    )
    doc.add_paragraph()

    _callout_box(
        doc,
        "Executive Summary",
        "The NCR Cargo Dispatch System v2.0 integrates four core DAA paradigms into a unified courier "
        "dispatch pipeline: (1) Stable Merge Sort (benchmarked against Heap Sort, Quick Sort, Bubble Sort, "
        "and Timsort), (2) 0/1 Knapsack Dynamic Programming (comparing Bottom-Up Tabulation, Top-Down "
        "Memoization, and 1D Rolling Array), (3) Dijkstra's Min-Heap Shortest Paths, and (4) Nearest-Neighbor "
        "TSP with 2-Opt Local Search refinement. Across three Faridabad-NCR datasets, the system achieves "
        "100.00% truck weight utilization and computes complete 62-node / 210-cargo plans in 2.57 ms.",
    )
    doc.add_page_break()

    # ------------------------------------------------------------------
    # Phase 1
    # ------------------------------------------------------------------
    _section_heading(doc, "Phase 1: Courier Problem Design and Planning (20 Marks)", level=1)
    doc.add_paragraph(
        "The dispatch center at Main_Depot manages heterogeneous cargo items bound for regional hubs across "
        "Faridabad and Noida. Each CargoItem carries a weight (kg), business value, deadline (hours), and "
        "priority tier (1=Critical .. 5=Standard). The road topology is modeled as an undirected weighted "
        "CityGraph G = (V, E) stored via adjacency lists."
    )
    _styled_table(
        doc,
        ["Stage", "Module", "Algorithm Chosen", "Time Complexity", "Space Complexity"],
        [
            ["2A: Ranking", "dispatch_core/sorter.py", "Stable Merge Sort (vs Heap/Quick/Bubble)", "O(n log n)", "O(n)"],
            ["2B: Packing", "dispatch_core/knapsack_dp.py", "0/1 Knapsack DP (2D, Memo, 1D)", "O(n * W)", "O(n*W) / O(W)"],
            ["3A: Graph", "dispatch_core/path_tsp.py", "Dijkstra Min-Heap SSSP", "O(k * (V+E) log V)", "O(V + k^2)"],
            ["3B: Routing", "dispatch_core/path_tsp.py", "Nearest-Neighbor TSP + 2-Opt", "O(k^2) / O(I * k^2)", "O(k)"],
        ],
    )

    # ------------------------------------------------------------------
    # Phase 2
    # ------------------------------------------------------------------
    _section_heading(doc, "Phase 2: Package Prioritization and Box Filling (20 Marks)", level=1)
    doc.add_paragraph(
        "Cargo ranking orders items by (priority, -value, deadline, weight, item_id) using Stable Merge Sort. "
        "Next, 0/1 Knapsack Dynamic Programming constructs an (n+1) x (W+1) table and backtracks from dp[n][W] "
        "to obtain the exact optimal cargo subset."
    )
    _callout_box(
        doc,
        "DP Recurrence & Greedy Counterexample Evidence",
        "Recurrence: dp[i][w] = max(dp[i-1][w], v_i + dp[i-1][w - w_i]) for w_i <= w.\n"
        "On Faridabad Mini Express (W = 24 kg), Greedy V/W selects 3 items weighing 23/24 kg (Value = 258), "
        "leaving 1 kg unusable. 0/1 Knapsack DP loads C02 + C03 = 24/24 kg (100.00% utilized) for Value = 260 (+2). "
        "On Faridabad-Noida Corridor (W = 48 kg), DP reaches 48/48 kg and Value = 837 vs Greedy's 47/48 kg and Value = 830 (+7).",
    )
    _code(doc, mini_trace)

    # ------------------------------------------------------------------
    # Phase 3
    # ------------------------------------------------------------------
    _section_heading(doc, "Phase 3: Route Maker and Graph Processing (20 Marks)", level=1)
    doc.add_paragraph(
        "Using the destinations of packed cargo items plus Main_Depot, Dijkstra's algorithm runs once per "
        "active stop to build the metric shortest-path matrix and hop-by-hop road paths. Nearest-Neighbor TSP "
        "then selects the closest unvisited delivery point greedily before returning to Main_Depot."
    )
    _fig(
        doc,
        ROOT / "outputs" / "charts" / "05_faridabad_route_maps.png",
        "Figure 1: Numbered Delivery Stop Sequence & Road Traversal (Faridabad Mini and Faridabad-Noida Corridor).",
        width_in=6.4,
    )

    # ------------------------------------------------------------------
    # Phase 4
    # ------------------------------------------------------------------
    _section_heading(doc, "Phase 4: Performance Testing and Optimization (20 Marks)", level=1)
    _section_heading(doc, "4.1 Sorting Scaling: Bubble vs Heap vs Quick vs Merge vs Timsort", level=2)
    _styled_table(
        doc,
        ["Cargo (n)", "Bubble (ms)", "Heap (ms)", "Quick (ms)", "Merge (ms)", "Timsort (ms)"],
        [
            [r["n"], f"{r['bubble_ms']:.4f}", f"{r['heap_ms']:.4f}", f"{r['quick_ms']:.4f}", f"{r['merge_ms']:.4f}", f"{r['timsort_ms']:.4f}"]
            for r in bench["sorting"]
        ],
    )
    _fig(
        doc,
        ROOT / "outputs" / "charts" / "01_sorting_comparison.png",
        "Figure 2: Sorting Scaling Curve & Snapshot at n = 3000 Items.",
        width_in=6.3,
    )

    _section_heading(doc, "4.2 0/1 Knapsack DP Variants: Memoization vs Tabulation vs Rolling 1D", level=2)
    _styled_table(
        doc,
        ["Items (n)", "Capacity (W)", "Top-Down Memo (ms)", "Bottom-Up 2D (ms)", "Rolling 1D (ms)"],
        [
            [r["n"], r["capacity"], f"{r['top_down_ms']:.4f}", f"{r['bottom_up_ms']:.4f}", f"{r['rolling_1d_ms']:.4f}"]
            for r in bench["knapsack"]["vary_n"] + bench["knapsack"]["vary_w"]
        ],
    )
    _fig(
        doc,
        ROOT / "outputs" / "charts" / "02_knapsack_variants.png",
        "Figure 3: Top-Down Memoization vs Bottom-Up 2D & 1D Rolling Array Speedup.",
        width_in=6.3,
    )

    _section_heading(doc, "4.3 Dijkstra Scaling & TSP Approximation Excess (%)", level=2)
    _styled_table(
        doc,
        ["Stops (k)", "NN (km)", "NN+2-Opt (km)", "Exact (km)", "NN Ratio", "2-Opt Ratio", "NN (ms)", "Exact (ms)"],
        [
            [
                r["stops"], r["nn_km"], r["two_opt_km"], r["exact_km"],
                f"{r['nn_ratio']:.3f}x", f"{r['two_opt_ratio']:.3f}x",
                f"{r['nn_ms']:.4f}", f"{r['exact_ms']:.4f}",
            ]
            for r in bench["routing"]["tsp_quality"]
        ],
    )
    _fig(
        doc,
        ROOT / "outputs" / "charts" / "03_routing_tsp_quality.png",
        "Figure 4: Dijkstra Graph Vertex Scaling & TSP Optimality Gap (%).",
        width_in=6.3,
    )

    _section_heading(doc, "4.4 End-to-End Pipeline Breakdown & Optimization Takeaways", level=2)
    _styled_table(
        doc,
        ["Scenario", "Scale (V / n / W)", "Sorting (ms)", "Knapsack DP (ms)", "Dijkstra+TSP (ms)", "Total (ms)"],
        [
            [
                r["name"], f"{r['vertices']} / {r['items']} / {r['capacity']} kg",
                f"{r['sorting_ms']:.4f}", f"{r['knapsack_dp_ms']:.4f}",
                f"{r['dijkstra_tsp_ms']:.4f}", f"{r['total_ms']:.4f}",
            ]
            for r in bench["pipeline"]
        ],
    )
    _fig(
        doc,
        ROOT / "outputs" / "charts" / "04_pipeline_breakdown.png",
        "Figure 5: Horizontal Pipeline Stage Runtime Breakdown Across Dataset Scales.",
        width_in=6.0,
    )
    _callout_box(
        doc,
        "Measured Optimization Gains",
        "1. Iterative Tabulation over Memoization: At n=350, W=190, Bottom-Up DP (1.6867 ms) and Rolling 1D "
        "(1.3830 ms) run ~8.6x to ~10.5x faster than Top-Down Memoization (14.4679 ms).\n"
        "2. 2-Opt Local Search: On Faridabad-Noida Corridor (11 stops), 2-Opt cuts NN-TSP from 78.60 km to the "
        "Held-Karp exact 69.20 km optimum; at k=10 synthetic stops, 2-Opt eliminates an 18.8% excess in 0.0121 ms.",
    )

    # ------------------------------------------------------------------
    # Phase 5
    # ------------------------------------------------------------------
    _section_heading(doc, "Phase 5: Verification, Execution Screenshots & Viva Notes (20 Marks)", level=1)
    doc.add_paragraph(
        "All 12 unit and integration tests in tests/test_dispatch_core.py pass, verifying all five sorting "
        "algorithms, equivalence across DP formulations, Dijkstra shortest paths, and end-to-end routing."
    )
    _fig(
        doc,
        ROOT / "outputs" / "screenshots" / "01_pytest_results.png",
        "Screenshot 1: Automated Pytest Verification Suite (12/12 Passed).",
        width_in=6.2,
    )
    _fig(
        doc,
        ROOT / "outputs" / "screenshots" / "02_faridabad_mini_dp.png",
        "Screenshot 2: Faridabad Mini Express — Boxed CLI Trace with DP Table.",
        width_in=6.2,
    )
    _fig(
        doc,
        ROOT / "outputs" / "screenshots" / "03_ncr_express_medium.png",
        "Screenshot 3: Faridabad-Noida Industrial Corridor — Route & TSP Comparison.",
        width_in=6.2,
    )
    _fig(
        doc,
        ROOT / "outputs" / "screenshots" / "04_regional_stress_large.png",
        "Screenshot 4: Regional Stress Network (62 Nodes, 210 Cargo Items).",
        width_in=6.2,
    )

    _section_heading(doc, "Viva-Voce Quick Reference", level=2)
    _styled_table(
        doc,
        ["Algorithm / Design Choice", "Key Viva Explanation"],
        [
            ["Why Merge Sort over Heap/Quick?", "Merge Sort is stable (preserves tie order across multi-key ranks) with guaranteed O(n log n) worst-case."],
            ["Why 0/1 Knapsack DP over Greedy?", "Cargo items are indivisible; Greedy V/W leaves slack capacity gaps (e.g., 258 vs 260 on Mini, 830 vs 837 on Medium)."],
            ["Why Dijkstra with Min-Heap?", "Road distances are non-negative; binary heap Dijkstra runs in O((V+E) log V) vs O(V^2) naive scan."],
            ["Why Nearest-Neighbor TSP + 2-Opt?", "Exact TSP (Held-Karp) scales as O(k^2 2^k); NN + 2-Opt runs in sub-millisecond O(k^2) while reaching near-optimal tours."],
        ],
        hdr_hex="1E3A8A",
        alt_hex="EFF6FF",
    )

    doc.save(OUT_DOCX)
    print(f"Saved redesigned Aakash report: {OUT_DOCX}")


if __name__ == "__main__":
    main()

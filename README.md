# Mini-Courier Planner — DAA Capstone Assignment

**University:** K.R. Mangalam University, Gurugram, Haryana  
**Course:** Design & Analysis of Algorithms (`ETCCDA302`)  
**Faculty:** Dr. Shweta Agarwal  
**Student Name:** Aakash  
**Roll No:** `2501410038`  
**Branch & Semester:** B.Tech CSE (Cybersecurity) — 3rd Semester  

---

## 1. Architecture & Distinct Algorithmic Highlights

This project implements the **Mini-Courier Planner** for a **Faridabad–Noida NCR** dispatch network using four integrated algorithmic phases:

1. **Cargo Ranking (`dispatch_core/sorter.py`):** Compares **Stable Merge Sort** ($O(n \log n)$), **Max-Heap Sort** ($O(n \log n)$ worst-case), **Randomized Quick Sort** ($O(n \log n)$ expected), **Early-Exit Bubble Sort** ($O(n^2)$ baseline), and **Timsort** using composite key `(priority, -value, deadline, weight, item_id)`.
2. **Optimal Cargo Packing (`dispatch_core/knapsack_dp.py`):** Implements **Bottom-Up 2D Tabulation** ($O(nW)$ time/space with backtracking), **Top-Down Memoized DP**, and **1D Rolling Array DP** ($O(W)$ space), plus a Greedy Value/Weight baseline proving DP optimality.
3. **Shortest-Path Road Processing (`dispatch_core/path_tsp.py`):** Uses binary min-heap **Dijkstra's Algorithm** ($O(k(V+E)\log V)$) to compute the metric distance matrix and hop-by-hop road paths.
4. **Tour Approximation & Optimization (`dispatch_core/path_tsp.py`):** Applies **Nearest-Neighbor TSP** ($O(k^2)$), optional **2-Opt Local Search**, and **Held-Karp Exact TSP** ($O(k^2 2^k)$) for approximation-ratio analysis.

---

## 2. Project Structure

```text
Aakash_2501410038/
├── dispatch_cli.py                            # CLI entry point
├── pyproject.toml                             # Pytest configuration
├── requirements.txt                           # Python dependencies
├── README.md                                  # Project documentation
├── 2501410038_Aakash_DAA_Capstone_Report.docx # Complete Phase 1–5 report
├── dispatch_core/
│   ├── __init__.py
│   ├── entities.py                            # CargoItem, CityGraph, I/O & synthetic city
│   ├── sorter.py                              # Merge, Heap, Randomized Quick, Bubble, Timsort
│   ├── knapsack_dp.py                         # Bottom-Up, Top-Down Memoized, 1D Rolling, Greedy
│   ├── path_tsp.py                            # Dijkstra, NN-TSP, 2-Opt, Held-Karp exact TSP
│   ├── workflow.py                            # Integrated pipeline + timing telemetry
│   └── cli_app.py                             # Trace formatter & CLI parser
├── scenarios/
│   ├── faridabad_mini.json                    # 7 nodes, 8 cargo items, W=24 kg
│   ├── ncr_express_medium.json                # 12 nodes, 18 cargo items, W=48 kg
│   └── regional_stress_large.json             # 62 nodes, 210 cargo items, W=155 kg
├── analysis/
│   ├── run_analysis.py                        # Phase 4 benchmarks & charts
│   ├── make_screenshots.py                    # Terminal screenshots & trace saver
│   └── build_aakash_report.py                 # Generates .docx submission report
├── tests/
│   └── test_dispatch_core.py                  # 12 pytest unit & integration tests
└── outputs/
    ├── benchmark_results.json
    ├── sorting_benchmark.csv
    ├── charts/                                # 5 PNG charts & route maps
    ├── screenshots/                           # 4 terminal execution PNGs
    └── traces/                                # Saved text traces
```

---

## 3. Execution Commands

```bash
cd Aakash_2501410038

# Run pytest suite
pytest -v

# Mini Faridabad dataset (with DP table, Greedy & TSP comparisons, and JSON export)
python3 dispatch_cli.py --dataset scenarios/faridabad_mini.json --show-dp --compare-greedy --compare-tsp --json-out outputs/faridabad_plan.json

# Medium Faridabad-Noida Industrial Corridor
python3 dispatch_cli.py --dataset scenarios/ncr_express_medium.json --compare-greedy --compare-tsp

# Large Regional Stress Network (with 2-Opt optimization)
python3 dispatch_cli.py --dataset scenarios/regional_stress_large.json --two-opt

# Regenerate benchmarks, charts, screenshots, and Word report
python3 analysis/run_analysis.py
python3 analysis/make_screenshots.py
python3 analysis/build_aakash_report.py
```

---

## 4. Observed Results Summary

| Scenario | Size (V / n / W) | Packed (Util %) | DP Value (vs Greedy) | NN Tour (km) | 2-Opt Tour (km) | Total Runtime |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `faridabad_mini.json` | 7 / 8 / 24 kg | 24/24 kg (100.00%) | 260 (vs 258, +2) | 26.10 km | 26.10 km | 0.0547 ms |
| `ncr_express_medium.json` | 12 / 18 / 48 kg | 48/48 kg (100.00%) | 837 (vs 830, +7) | 78.60 km | 69.20 km (Exact) | 0.1335 ms |
| `regional_stress_large.json` | 62 / 210 / 155 kg | 155/155 kg (100.00%) | 4485 | — | 284.91 km (with 2-Opt) | 2.5703 ms |

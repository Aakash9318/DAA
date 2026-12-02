"""Phase 4 Benchmarks & Visualizations for Aakash's Mini-Courier Planner (2501410038)."""

from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dispatch_core.entities import create_synthetic_city, read_scenario_json
from dispatch_core.knapsack_dp import (
    knapsack_bottom_up,
    knapsack_memoized_top_down,
    knapsack_rolling_1d,
)
from dispatch_core.path_tsp import (
    compute_stop_matrix,
    compute_tour_km,
    exact_held_karp_tour,
    nearest_neighbor_tour,
    refine_tour_2opt,
)
from dispatch_core.sorter import sort_cargo
from dispatch_core.workflow import execute_dispatch_plan

OUT = ROOT / "outputs"
CHARTS = OUT / "charts"


def _avg_ms(fn, reps: int = 3) -> float:
    vals: list[float] = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        vals.append((time.perf_counter() - t0) * 1000.0)
    return round(sum(vals) / len(vals), 4)


def bench_sorting() -> list[dict]:
    sizes = [50, 100, 250, 500, 1000, 2000, 3000]
    algos = ["bubble", "heap", "quick", "merge", "timsort"]
    rows: list[dict] = []
    for n in sizes:
        _, _, _, items, _ = create_synthetic_city(20, n, 120, seed=300 + n)
        row: dict = {"n": n}
        for a in algos:
            row[f"{a}_ms"] = _avg_ms(lambda al=a, it=items: sort_cargo(it, algo=al), reps=3)
        rows.append(row)
    return rows


def bench_knapsack() -> dict:
    vary_n: list[dict] = []
    for n in [25, 50, 100, 200, 350]:
        _, _, _, items, _ = create_synthetic_city(15, n, 190, seed=400 + n)
        t_bu = _avg_ms(lambda it=items: knapsack_bottom_up(it, 190, keep_table=False), reps=3)
        t_td = _avg_ms(lambda it=items: knapsack_memoized_top_down(it, 190), reps=2)
        t_1d = _avg_ms(lambda it=items: knapsack_rolling_1d(it, 190), reps=3)
        vary_n.append({"n": n, "capacity": 190, "bottom_up_ms": t_bu, "top_down_ms": t_td, "rolling_1d_ms": t_1d})

    vary_w: list[dict] = []
    _, _, _, base_items, _ = create_synthetic_city(15, 100, 200, seed=555)
    for cap in [50, 120, 250, 500, 850]:
        t_bu = _avg_ms(lambda c=cap: knapsack_bottom_up(base_items, c, keep_table=False), reps=3)
        t_td = _avg_ms(lambda c=cap: knapsack_memoized_top_down(base_items, c), reps=2)
        t_1d = _avg_ms(lambda c=cap: knapsack_rolling_1d(base_items, c), reps=3)
        vary_w.append({"n": 100, "capacity": cap, "bottom_up_ms": t_bu, "top_down_ms": t_td, "rolling_1d_ms": t_1d})

    return {"vary_n": vary_n, "vary_w": vary_w}


def bench_routing() -> dict:
    graph_scaling: list[dict] = []
    for v_cnt in [12, 28, 60, 120, 240, 360]:
        _, depot, _, items, graph = create_synthetic_city(
            v_cnt, max(24, v_cnt), 140, edge_density=0.18, seed=700 + v_cnt
        )
        stops = list(dict.fromkeys(it.destination for it in items))[: min(15, v_cnt - 1)]
        req = [depot] + stops
        t_dijk = _avg_ms(lambda: compute_stop_matrix(graph, req), reps=3)
        dmat, _ = compute_stop_matrix(graph, req)
        t_nn = _avg_ms(lambda: nearest_neighbor_tour(depot, stops, dmat), reps=5)
        nn_seq = nearest_neighbor_tour(depot, stops, dmat)
        t_2opt = _avg_ms(lambda: refine_tour_2opt(nn_seq, dmat), reps=5)
        graph_scaling.append(
            {
                "vertices": v_cnt,
                "edges": graph.num_edges,
                "stops": len(stops),
                "dijkstra_ms": t_dijk,
                "nn_tsp_ms": t_nn,
                "two_opt_ms": t_2opt,
            }
        )

    _, depot, _, _, net26 = create_synthetic_city(26, 30, 100, edge_density=0.33, seed=2501410038)
    cand = [v for v in net26.vertices if v != depot]
    tsp_quality: list[dict] = []
    for k in [4, 6, 8, 10, 12]:
        stops = cand[:k]
        dmat, _ = compute_stop_matrix(net26, [depot] + stops)
        t0 = time.perf_counter()
        nn_seq = nearest_neighbor_tour(depot, stops, dmat)
        nn_ms = (time.perf_counter() - t0) * 1000.0
        nn_km = compute_tour_km(nn_seq, dmat)

        t0 = time.perf_counter()
        opt2_seq = refine_tour_2opt(nn_seq, dmat)
        opt2_ms = (time.perf_counter() - t0) * 1000.0
        opt2_km = compute_tour_km(opt2_seq, dmat)

        t0 = time.perf_counter()
        ex_km, _ = exact_held_karp_tour(depot, stops, dmat)
        ex_ms = (time.perf_counter() - t0) * 1000.0

        tsp_quality.append(
            {
                "stops": k,
                "nn_km": round(nn_km, 2),
                "two_opt_km": round(opt2_km, 2),
                "exact_km": round(ex_km, 2),
                "nn_ratio": round(nn_km / ex_km, 4) if ex_km else 1.0,
                "two_opt_ratio": round(opt2_km / ex_km, 4) if ex_km else 1.0,
                "nn_ms": round(nn_ms, 4),
                "two_opt_ms": round(opt2_ms, 4),
                "exact_ms": round(ex_ms, 4),
            }
        )
    return {"graph_scaling": graph_scaling, "tsp_quality": tsp_quality}


def bench_pipeline() -> list[dict]:
    cases = [
        ("Mini\n(7V, 8C, W=24)", *read_scenario_json(ROOT / "scenarios" / "faridabad_mini.json")),
        ("Medium\n(12V, 18C, W=48)", *read_scenario_json(ROOT / "scenarios" / "ncr_express_medium.json")),
        ("Large\n(62V, 210C, W=155)", *read_scenario_json(ROOT / "scenarios" / "regional_stress_large.json")),
        ("X-Large\n(155V, 520C, W=310)", *create_synthetic_city(155, 520, 310, edge_density=0.12, seed=888)),
    ]
    rows: list[dict] = []
    for lbl, name, depot, cap, items, graph in cases:
        runs = [execute_dispatch_plan(items, graph, depot, cap, scenario_name=name, keep_dp_table=False) for _ in range(3)]
        rows.append(
            {
                "label": lbl,
                "name": name,
                "vertices": graph.num_vertices,
                "items": len(items),
                "capacity": cap,
                "sorting_ms": round(sum(r.timings_ms["sorting_ms"] for r in runs) / 3, 4),
                "knapsack_dp_ms": round(sum(r.timings_ms["knapsack_dp_ms"] for r in runs) / 3, 4),
                "dijkstra_tsp_ms": round(sum(r.timings_ms["dijkstra_tsp_ms"] for r in runs) / 3, 4),
                "total_ms": round(sum(r.timings_ms["total_ms"] for r in runs) / 3, 4),
            }
        )
    return rows


def _tidy(ax, bg: str = "#FFFDF9") -> None:
    ax.set_facecolor(bg)
    ax.grid(True, linestyle="-.", alpha=0.35, color="#CBD5E1")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def render_charts(data: dict) -> None:
    plt.rcParams["font.family"] = "sans-serif"

    # 1. Sorting: 2-panel (Scaling curve + n=3000 Horizontal Bar)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.9), dpi=180, gridspec_kw={"width_ratios": [1.3, 1]})
    sr = data["sorting"]
    ns = [r["n"] for r in sr]
    ax1.plot(ns, [r["bubble_ms"] for r in sr], "o-", lw=2.2, color="#9F1239", label="Bubble Sort O(n^2)")
    ax1.plot(ns, [r["heap_ms"] for r in sr], "v-", lw=2.0, color="#0F766E", label="Heap Sort O(n log n)")
    ax1.plot(ns, [r["quick_ms"] for r in sr], "s-", lw=2.0, color="#D97706", label="Randomized Quick Sort")
    ax1.plot(ns, [r["merge_ms"] for r in sr], "^-", lw=2.2, color="#1D4ED8", label="Merge Sort (Stable)")
    ax1.plot(ns, [r["timsort_ms"] for r in sr], "D--", lw=1.8, color="#334155", label="Python Timsort")
    ax1.fill_between(ns, [r["merge_ms"] for r in sr], [r["bubble_ms"] for r in sr], color="#FECDD3", alpha=0.25)
    ax1.set_yscale("log")
    ax1.set_title("Runtime Scaling Curve (Log Scale)", fontweight="bold")
    ax1.set_xlabel("Cargo Manifest Size (n)")
    ax1.set_ylabel("Runtime (ms)")
    ax1.legend(frameon=True, fontsize=8.5)
    _tidy(ax1)

    last = sr[-1]
    alg_names = ["Bubble O(n^2)", "Heap O(n log n)", "Merge O(n log n)", "Quick O(n log n)", "Timsort"]
    alg_vals = [last["bubble_ms"], last["heap_ms"], last["merge_ms"], last["quick_ms"], last["timsort_ms"]]
    alg_cols = ["#9F1239", "#0F766E", "#1D4ED8", "#D97706", "#334155"]
    y_pos = np.arange(len(alg_names))
    bars = ax2.barh(y_pos, alg_vals, color=alg_cols, height=0.58)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(alg_names)
    ax2.invert_yaxis()
    ax2.set_xscale("log")
    ax2.set_title(f"Snapshot at n = {last['n']} Items", fontweight="bold")
    ax2.set_xlabel("Runtime (ms, log scale)")
    for b, val in zip(bars, alg_vals):
        ax2.text(val * 1.15, b.get_y() + b.get_height() / 2, f"{val:.2f} ms", va="center", fontsize=8.5, fontweight="bold")
    ax2.set_xlim(0.2, max(alg_vals) * 4.5)
    _tidy(ax2)

    fig.suptitle("Phase 4: Sorting Benchmark — Asymptotic Scaling & Speed Snapshot", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(CHARTS / "01_sorting_comparison.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 2. Knapsack DP variants: Scaling vs n + Speedup Factor over Memoization
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.9), dpi=180)
    vn = data["knapsack"]["vary_n"]
    ax1.plot([r["n"] for r in vn], [r["top_down_ms"] for r in vn], "o-", lw=2.2, color="#9F1239", label="Top-Down Memoized DP")
    ax1.plot([r["n"] for r in vn], [r["bottom_up_ms"] for r in vn], "s-", lw=2.2, color="#1D4ED8", label="Bottom-Up 2D Table DP")
    ax1.plot([r["n"] for r in vn], [r["rolling_1d_ms"] for r in vn], "^-", lw=2.2, color="#0F766E", label="1D Rolling Array O(W)")
    ax1.fill_between([r["n"] for r in vn], [r["rolling_1d_ms"] for r in vn], [r["top_down_ms"] for r in vn], color="#FFE4E6", alpha=0.3)
    ax1.set_title("Runtime vs Cargo Count (W = 190 kg)", fontweight="bold")
    ax1.set_xlabel("Cargo Items (n)")
    ax1.set_ylabel("Runtime (ms)")
    ax1.legend(frameon=True)
    _tidy(ax1)

    vw = data["knapsack"]["vary_w"]
    caps = [str(r["capacity"]) for r in vw]
    bu_speedup = [r["top_down_ms"] / r["bottom_up_ms"] for r in vw]
    r1_speedup = [r["top_down_ms"] / r["rolling_1d_ms"] for r in vw]
    x = np.arange(len(caps))
    bw = 0.34
    ax2.bar(x - bw / 2, bu_speedup, bw, color="#1D4ED8", label="Bottom-Up 2D Speedup")
    ax2.bar(x + bw / 2, r1_speedup, bw, color="#0F766E", label="Rolling 1D Speedup")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"W={c}" for c in caps])
    ax2.set_title("Speedup Factor Over Top-Down Memoization (n = 100)", fontweight="bold")
    ax2.set_ylabel("Speedup (x times faster)")
    ax2.legend(frameon=True)
    for xi, (v1, v2) in enumerate(zip(bu_speedup, r1_speedup)):
        ax2.text(xi - bw / 2, v1 + 0.15, f"{v1:.1f}x", ha="center", fontsize=8, fontweight="bold")
        ax2.text(xi + bw / 2, v2 + 0.15, f"{v2:.1f}x", ha="center", fontsize=8, fontweight="bold")
    ax2.set_ylim(0, max(r1_speedup) * 1.18)
    _tidy(ax2)

    fig.suptitle("Phase 4: 0/1 Knapsack DP — Tabulation & Rolling 1D vs Memoization", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(CHARTS / "02_knapsack_variants.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 3. Routing Scaling + TSP Optimality Gap (%)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.9), dpi=180)
    gs = data["routing"]["graph_scaling"]
    verts = [r["vertices"] for r in gs]
    ax1.plot(verts, [r["dijkstra_ms"] for r in gs], "o-", lw=2.3, color="#9F1239", label="Dijkstra Matrix (<=15 stops)")
    ax1.fill_between(verts, 0, [r["dijkstra_ms"] for r in gs], color="#FECDD3", alpha=0.25)
    ax1.plot(verts, [r["nn_tsp_ms"] for r in gs], "^-", lw=2.0, color="#0F766E", label="Nearest-Neighbor TSP")
    ax1.plot(verts, [r["two_opt_ms"] for r in gs], "s-", lw=2.0, color="#1D4ED8", label="2-Opt Refinement")
    ax1.set_title("Dijkstra & TSP Runtime vs Graph Size (V)", fontweight="bold")
    ax1.set_xlabel("Road Network Vertices (V)")
    ax1.set_ylabel("Runtime (ms)")
    ax1.legend(frameon=True)
    _tidy(ax1)

    tq = data["routing"]["tsp_quality"]
    x = np.arange(len(tq))
    nn_gap = [((r["nn_km"] - r["exact_km"]) / r["exact_km"]) * 100.0 for r in tq]
    opt2_gap = [((r["two_opt_km"] - r["exact_km"]) / r["exact_km"]) * 100.0 for r in tq]
    bw = 0.34
    ax2.bar(x - bw / 2, nn_gap, bw, color="#D97706", label="Nearest-Neighbor Gap (%)")
    ax2.bar(x + bw / 2, opt2_gap, bw, color="#0F766E", label="NN + 2-Opt Gap (%)")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"k={r['stops']}" for r in tq])
    ax2.set_title("Tour Excess Over Held-Karp Exact Optimum (%)", fontweight="bold")
    ax2.set_xlabel("Unique Delivery Stops (k)")
    ax2.set_ylabel("Excess Distance Over Optimal (%)")
    ax2.legend(frameon=True)
    for xi, (g1, g2) in enumerate(zip(nn_gap, opt2_gap)):
        ax2.text(xi - bw / 2, g1 + 0.35, f"{g1:.1f}%", ha="center", fontsize=8)
        ax2.text(xi + bw / 2, g2 + 0.35, f"{g2:.1f}%", ha="center", fontsize=8)
    ax2.set_ylim(0, max(nn_gap + [5.0]) * 1.22)
    _tidy(ax2)

    fig.suptitle("Phase 4: Graph Shortest-Path Scaling & TSP Approximation Gap", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(CHARTS / "03_routing_tsp_quality.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 4. Horizontal Stacked Pipeline Breakdown
    fig, ax = plt.subplots(figsize=(9.8, 4.7), dpi=180)
    pr = data["pipeline"]
    y = np.arange(len(pr))
    s_v = np.array([r["sorting_ms"] for r in pr])
    k_v = np.array([r["knapsack_dp_ms"] for r in pr])
    r_v = np.array([r["dijkstra_tsp_ms"] for r in pr])
    h = 0.52
    ax.barh(y, s_v, h, color="#0F766E", label="Stage 2A: Merge Sort")
    ax.barh(y, k_v, h, left=s_v, color="#1D4ED8", label="Stage 2B: 0/1 Knapsack DP")
    ax.barh(y, r_v, h, left=s_v + k_v, color="#9F1239", label="Stage 3: Dijkstra + NN-TSP")
    tots = s_v + k_v + r_v
    for yi, tot in zip(y, tots):
        ax.text(tot + max(tots) * 0.015, yi, f"{tot:.2f} ms", va="center", fontweight="bold", fontsize=9.5)
    ax.set_yticks(y)
    ax.set_yticklabels([r["label"].replace("\n", " ") for r in pr])
    ax.invert_yaxis()
    ax.set_xlim(0, max(tots) * 1.18)
    ax.set_title("Phase 4: Horizontal Pipeline Stage Runtime Breakdown", fontsize=13, fontweight="bold")
    ax.set_xlabel("Average Execution Time (ms)")
    ax.legend(frameon=True, loc="lower right")
    _tidy(ax)
    fig.tight_layout()
    fig.savefig(CHARTS / "04_pipeline_breakdown.png", dpi=180)
    plt.close(fig)

    # 5. Numbered-Stop Route Maps (distinct blueprint-warm styling)
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.9), dpi=180)
    cfgs = [
        ("Faridabad Mini (W=24 kg, NN Tour)", ROOT / "scenarios" / "faridabad_mini.json", False),
        ("Faridabad-Noida Corridor (W=48 kg, NN + 2-Opt)", ROOT / "scenarios" / "ncr_express_medium.json", True),
    ]
    for ax, (title, p, opt2) in zip(axes, cfgs):
        _, depot, cap, items, graph = read_scenario_json(p)
        rep = execute_dispatch_plan(items, graph, depot, cap, keep_dp_table=False, apply_2opt=opt2)
        visited = set(rep.tour.stop_order)
        visit_num = {}
        for idx, stop in enumerate(rep.tour.stop_order[1:-1], start=1):
            visit_num[stop] = idx

        seen = set()
        for u, nbrs in graph.edges_map.items():
            for v, km in nbrs:
                k = tuple(sorted((u, v)))
                if k in seen:
                    continue
                seen.add(k)
                ux, uy = graph.coords[u]
                vx, vy = graph.coords[v]
                ax.plot([ux, vx], [uy, vy], color="#CBD5E1", lw=1.4, ls="--", zorder=1)
                ax.text((ux + vx) / 2, (uy + vy) / 2, f"{km:g}", fontsize=7.2, color="#475569",
                        ha="center", va="center", bbox=dict(boxstyle="round,pad=0.14", fc="#FFFDF9", ec="none", alpha=0.8))

        rp = rep.tour.road_path
        for i in range(len(rp) - 1):
            ux, uy = graph.coords[rp[i]]
            vx, vy = graph.coords[rp[i + 1]]
            ax.annotate("", xy=(vx, vy), xytext=(ux, uy),
                        arrowprops=dict(arrowstyle="-|>", color="#9F1239", lw=2.3, alpha=0.88, shrinkA=7, shrinkB=7), zorder=2)

        for v in graph.vertices:
            vx, vy = graph.coords[v]
            if v == depot:
                ax.scatter(vx, vy, s=240, color="#1D4ED8", marker="D", edgecolors="white", lw=1.4, zorder=4)
                ax.text(vx, vy + 0.55, f"{v} (Hub)", fontsize=8.0, fontweight="bold", ha="center", va="bottom", color="#1E3A8A", zorder=5)
            elif v in visited:
                ax.scatter(vx, vy, s=220, color="#0F766E", marker="o", edgecolors="white", lw=1.2, zorder=4)
                ax.text(vx, vy, str(visit_num[v]), fontsize=8.0, fontweight="bold", ha="center", va="center", color="white", zorder=5)
                ax.text(vx, vy + 0.55, v, fontsize=7.8, fontweight="bold", ha="center", va="bottom", color="#0F172A", zorder=5)
            else:
                ax.scatter(vx, vy, s=85, color="#94A3B8", marker="o", edgecolors="#475569", lw=0.8, zorder=3)
                ax.text(vx, vy + 0.45, v, fontsize=7.4, ha="center", va="bottom", color="#64748B", zorder=5)

        ax.set_title(
            f"{title}\nTour: {rep.tour.total_distance_km:.2f} km | Packed: {rep.packing.packed_weight}/{cap} kg (Val: {rep.packing.packed_value})",
            fontsize=10.3,
            fontweight="bold",
        )
        ax.set_xlabel("X Coordinate (km)")
        ax.set_ylabel("Y Coordinate (km)")
        ax.margins(0.15)
        _tidy(ax)

    fig.suptitle("Phase 3: Numbered Delivery Stop Sequence on Faridabad-NCR Graph", fontsize=13, fontweight="bold", y=1.01)
    fig.tight_layout()
    fig.savefig(CHARTS / "05_faridabad_route_maps.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    res = {
        "sorting": bench_sorting(),
        "knapsack": bench_knapsack(),
        "routing": bench_routing(),
        "pipeline": bench_pipeline(),
    }
    (OUT / "benchmark_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")

    with (OUT / "sorting_benchmark.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=res["sorting"][0].keys())
        w.writeheader()
        w.writerows(res["sorting"])

    render_charts(res)
    print("Aakash benchmarks & charts saved.")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()

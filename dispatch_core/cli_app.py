"""CLI interface and box-styled dispatch report formatter for Aakash (2501410038)."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from .entities import CargoItem, PlannerReport, read_scenario_json
from .knapsack_dp import knapsack_greedy_value
from .path_tsp import compute_tour_km, exact_held_karp_tour, refine_tour_2opt
from .workflow import execute_dispatch_plan


def _cargo_table(items: list[CargoItem], label: str) -> str:
    lines = [f"\n[{label}] ({len(items)} items)"]
    if not items:
        lines.append("  (none)")
        return "\n".join(lines)
    hdr = f"  {'ID':<5} | {'Destination':<16} | {'Prio':>4} | {'Due':>4} | {'Wt':>5} | {'Val':>5} | Notes"
    sep = "  " + "-" * (len(hdr) - 2)
    lines.extend([hdr, sep])
    for it in items:
        lines.append(
            f"  {it.item_id:<5} | {it.destination:<16} | {it.priority:>4} | {it.deadline:>3}h | "
            f"{it.weight:>3}kg | {it.value:>5} | {it.notes}"
        )
    return "\n".join(lines)


def _dp_table_str(dp: list[list[int]], items: list[CargoItem], max_cols: int = 26) -> str:
    rows = len(dp)
    cols = len(dp[0]) if rows else 0
    if cols > max_cols:
        return f"\n[STAGE 2B: DP Table {rows}x{cols} omitted (W > {max_cols - 1}); optimal = {dp[-1][-1]}]"

    lines = ["\n[STAGE 2B: 0/1 Knapsack DP Matrix] (rows = items 0..n, cols = capacity 0..W)"]
    hdr = f"  {'Cargo':<11} | " + " ".join(f"{w:>3}" for w in range(cols))
    lines.append(hdr)
    lines.append("  " + "-" * (len(hdr) - 2))
    for i, row in enumerate(dp):
        tag = "0 (empty)" if i == 0 else f"{items[i - 1].item_id}(w={items[i - 1].weight})"
        lines.append(f"  {tag:<11} | " + " ".join(f"{v:>3}" for v in row))
    return "\n".join(lines)


def format_report(
    rep: PlannerReport,
    show_dp: bool = False,
    compare_greedy: bool = False,
    compare_tsp: bool = False,
) -> str:
    out: list[str] = []
    line1 = f"  NCR CARGO DISPATCH SYSTEM v2.0  |  Aakash (Roll No: 2501410038)"
    line2 = f"  Scenario : {rep.scenario_name}"
    line3 = (
        f"  Depot    : {rep.depot:<14} | Capacity: {rep.capacity:<3} kg | "
        f"Sort: {rep.packing.sort_algo:<6} | TSP: {rep.tour.tsp_mode}"
    )
    box_w = max(78, len(line1) + 2, len(line2) + 2, len(line3) + 2)
    border = "+" + "-" * box_w + "+"
    out.append(border)
    out.append(f"|{line1:<{box_w}}|")
    out.append(f"|{line2:<{box_w}}|")
    out.append(f"|{line3:<{box_w}}|")
    out.append(border)

    out.append(_cargo_table(rep.packing.sorted_items, "STAGE 2A: Ranked Cargo Manifest"))
    if show_dp and rep.packing.dp_table is not None:
        out.append(_dp_table_str(rep.packing.dp_table, rep.packing.sorted_items))

    out.append(_cargo_table(rep.packing.selected_items, "STAGE 2B: Optimal Loaded Cargo (0/1 Knapsack DP)"))
    out.append(_cargo_table(rep.packing.deferred_items, "Deferred Cargo (Next Trip)"))
    out.append(
        f"\n  >> Load Result : {rep.packing.packed_weight}/{rep.capacity} kg "
        f"({rep.packing.utilization_pct:.2f}% utilized) | Total Value = {rep.packing.packed_value}"
    )

    if compare_greedy:
        g_items, g_wt, g_val = knapsack_greedy_value(rep.packing.sorted_items, rep.capacity)
        out.append(
            f"  >> Greedy V/W  : {len(g_items)} items, {g_wt}/{rep.capacity} kg, Value = {g_val} "
            f"(DP gain = +{rep.packing.packed_value - g_val})"
        )

    out.append("\n[STAGE 3A: Dijkstra All-Stops Shortest-Path Matrix (km)]")
    nodes = list(rep.tour.distance_matrix.keys())
    if len(nodes) <= 12:
        cw = max(8, max((len(n) for n in nodes), default=8) + 1)
        out.append("  " + f"{'From \\ To':<{cw}} " + " ".join(f"{n:>{cw}}" for n in nodes))
        out.append("  " + "-" * ((cw + 1) * (len(nodes) + 1)))
        for u in nodes:
            vals = [
                f"{'INF':>{cw}}" if math.isinf(rep.tour.distance_matrix[u][v]) else f"{rep.tour.distance_matrix[u][v]:>{cw}.2f}"
                for v in nodes
            ]
            out.append("  " + f"{u:<{cw}} " + " ".join(vals))
    else:
        out.append(f"  [{len(nodes)}x{len(nodes)} shortest-path matrix computed via {len(nodes)} Dijkstra runs]")

    out.append("\n[STAGE 3B: Ordered Delivery Tour]")
    out.append(f"  Stop Sequence : {' -> '.join(rep.tour.stop_order)}")
    out.append(f"  Road Traversal: {' -> '.join(rep.tour.road_path)}")
    out.append("\n  Leg-by-Leg Route:")
    for idx, (u, v, km, sub) in enumerate(rep.tour.legs, start=1):
        out.append(f"    [{idx:02d}] {u:<16} -> {v:<16} | {km:6.2f} km | via {' -> '.join(sub)}")
    out.append(f"\n  >> Total Tour Distance: {rep.tour.total_distance_km:.2f} km")

    if compare_tsp and len(rep.tour.stop_order) > 4:
        nn_km = rep.tour.total_distance_km
        opt2_seq = refine_tour_2opt(rep.tour.stop_order, rep.tour.distance_matrix)
        opt2_km = compute_tour_km(opt2_seq, rep.tour.distance_matrix)
        out.append("\n[STAGE 4: Route Quality Comparison]")
        out.append(f"  Nearest-Neighbor TSP : {nn_km:.2f} km")
        out.append(f"  NN + 2-Opt Refined   : {opt2_km:.2f} km ({' -> '.join(opt2_seq)})")
        stops_only = [s for s in dict.fromkeys(rep.tour.stop_order) if s != rep.depot]
        if len(stops_only) <= 12:
            ex_km, ex_seq = exact_held_karp_tour(rep.depot, stops_only, rep.tour.distance_matrix)
            ratio = nn_km / ex_km if ex_km > 0 else 1.0
            out.append(f"  Held-Karp Exact TSP  : {ex_km:.2f} km ({' -> '.join(ex_seq)}) [NN/Exact = {ratio:.3f}x]")

    out.append("\n[STAGE 4: Runtime Telemetry]")
    out.append(f"  * Sorting ({rep.packing.sort_algo:<10}) : {rep.timings_ms['sorting_ms']:8.4f} ms")
    out.append(f"  * 0/1 Knapsack DP      : {rep.timings_ms['knapsack_dp_ms']:8.4f} ms")
    out.append(f"  * Dijkstra + TSP       : {rep.timings_ms['dijkstra_tsp_ms']:8.4f} ms")
    out.append(f"  * Total End-to-End     : {rep.timings_ms['total_ms']:8.4f} ms")
    out.append("+------------------------------------------------------------------------------+")
    return "\n".join(out)


def _export_json(rep: PlannerReport, out_path: Path) -> None:
    payload = {
        "scenario": rep.scenario_name,
        "depot": rep.depot,
        "capacity_kg": rep.capacity,
        "packing": {
            "sort_algo": rep.packing.sort_algo,
            "packed_weight": rep.packing.packed_weight,
            "packed_value": rep.packing.packed_value,
            "utilization_pct": rep.packing.utilization_pct,
            "selected_ids": [i.item_id for i in rep.packing.selected_items],
            "deferred_ids": [i.item_id for i in rep.packing.deferred_items],
        },
        "tour": {
            "tsp_mode": rep.tour.tsp_mode,
            "stop_order": rep.tour.stop_order,
            "road_path": rep.tour.road_path,
            "total_distance_km": rep.tour.total_distance_km,
        },
        "timings_ms": rep.timings_ms,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NCR Cargo Dispatch v2.0 (Aakash - 2501410038)")
    parser.add_argument("--dataset", type=str, default="scenarios/faridabad_mini.json")
    parser.add_argument("--capacity", type=int, default=None)
    parser.add_argument(
        "--sort",
        type=str,
        default="merge",
        choices=["merge", "heap", "quick", "bubble", "timsort"],
    )
    parser.add_argument("--show-dp", action="store_true")
    parser.add_argument("--compare-greedy", action="store_true")
    parser.add_argument("--compare-tsp", action="store_true")
    parser.add_argument("--two-opt", action="store_true")
    parser.add_argument("--save-trace", type=str, default=None)
    parser.add_argument("--json-out", type=str, default=None)
    args = parser.parse_args(argv)

    name, depot, default_cap, items, graph = read_scenario_json(args.dataset)
    cap = args.capacity if args.capacity is not None else default_cap
    rep = execute_dispatch_plan(
        items=items,
        graph=graph,
        depot=depot,
        capacity=cap,
        scenario_name=name,
        sort_algo=args.sort,
        keep_dp_table=args.show_dp,
        apply_2opt=args.two_opt,
    )
    txt = format_report(
        rep,
        show_dp=args.show_dp,
        compare_greedy=args.compare_greedy,
        compare_tsp=args.compare_tsp,
    )
    print(txt)
    if args.save_trace:
        p = Path(args.save_trace)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt + "\n", encoding="utf-8")
    if args.json_out:
        _export_json(rep, Path(args.json_out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

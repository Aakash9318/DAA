"""End-to-end courier workflow connecting sorting, 0/1 Knapsack DP, Dijkstra, and TSP."""

from __future__ import annotations

import time

from .entities import CargoItem, CityGraph, PackingOutput, PlannerReport
from .knapsack_dp import knapsack_bottom_up
from .path_tsp import build_tour_plan
from .sorter import sort_cargo


def execute_dispatch_plan(
    items: list[CargoItem],
    graph: CityGraph,
    depot: str,
    capacity: int,
    scenario_name: str = "Custom",
    sort_algo: str = "merge",
    keep_dp_table: bool = True,
    apply_2opt: bool = False,
) -> PlannerReport:
    t_total = time.perf_counter()

    t0 = time.perf_counter()
    sorted_items = sort_cargo(items, algo=sort_algo)
    t_sort = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    selected, deferred, wt, val, dp_tbl = knapsack_bottom_up(
        sorted_items, capacity=capacity, keep_table=keep_dp_table
    )
    t_kp = (time.perf_counter() - t0) * 1000.0

    util = round((wt / capacity) * 100.0, 2) if capacity > 0 else 0.0
    packing = PackingOutput(
        sorted_items=sorted_items,
        selected_items=selected,
        deferred_items=deferred,
        capacity=capacity,
        packed_weight=wt,
        packed_value=val,
        utilization_pct=util,
        dp_table=dp_tbl,
        sort_algo=sort_algo,
    )

    t0 = time.perf_counter()
    tour = build_tour_plan(
        graph=graph,
        depot=depot,
        stops=[it.destination for it in selected],
        apply_2opt=apply_2opt,
    )
    t_route = (time.perf_counter() - t0) * 1000.0
    total_ms = (time.perf_counter() - t_total) * 1000.0

    return PlannerReport(
        scenario_name=scenario_name,
        depot=depot,
        capacity=capacity,
        packing=packing,
        tour=tour,
        timings_ms={
            "sorting_ms": round(t_sort, 4),
            "knapsack_dp_ms": round(t_kp, 4),
            "dijkstra_tsp_ms": round(t_route, 4),
            "total_ms": round(total_ms, 4),
        },
    )

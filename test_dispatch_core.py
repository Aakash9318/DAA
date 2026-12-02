"""Unit and integration test suite for Aakash's Mini-Courier Planner (2501410038)."""

from __future__ import annotations

import math
import random
from pathlib import Path

import pytest

from dispatch_core.entities import CargoItem, CityGraph, create_synthetic_city, read_scenario_json
from dispatch_core.knapsack_dp import (
    knapsack_bottom_up,
    knapsack_greedy_value,
    knapsack_memoized_top_down,
    knapsack_rolling_1d,
)
from dispatch_core.path_tsp import (
    compute_dijkstra,
    compute_stop_matrix,
    compute_tour_km,
    exact_held_karp_tour,
    nearest_neighbor_tour,
    refine_tour_2opt,
    trace_road_path,
)
from dispatch_core.sorter import (
    bubble_sort,
    cargo_rank_key,
    heap_sort,
    merge_sort_stable,
    randomized_quick_sort,
    sort_cargo,
)
from dispatch_core.workflow import execute_dispatch_plan

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("algo", ["merge", "heap", "quick", "bubble", "timsort"])
def test_all_sorting_algorithms(algo: str) -> None:
    c1 = CargoItem("C1", "A", weight=5, value=50, deadline=4, priority=2)
    c2 = CargoItem("C2", "B", weight=3, value=90, deadline=2, priority=1)
    c3 = CargoItem("C3", "C", weight=2, value=90, deadline=3, priority=1)
    c4 = CargoItem("C4", "D", weight=7, value=40, deadline=5, priority=3)

    assert sort_cargo([], algo=algo) == []
    assert sort_cargo([c1], algo=algo) == [c1]
    assert sort_cargo([c1, c2, c3, c4], algo=algo) == sorted(
        [c1, c2, c3, c4], key=cargo_rank_key
    )


def test_merge_and_heap_sort_determinism_on_ties() -> None:
    sample = [(2, "p"), (1, "q"), (2, "r"), (1, "s"), (2, "t")]
    expected = [(1, "q"), (1, "s"), (2, "p"), (2, "r"), (2, "t")]
    assert merge_sort_stable(sample, key=lambda x: x[0]) == expected
    assert heap_sort(sample, key=lambda x: x[0]) == expected
    assert bubble_sort(sample, key=lambda x: x[0]) == expected
    assert [x[0] for x in randomized_quick_sort(sample, key=lambda x: x[0])] == [1, 1, 2, 2, 2]


def test_knapsack_variants_and_greedy_gap() -> None:
    _, _, cap, items, _ = read_scenario_json(ROOT / "scenarios" / "faridabad_mini.json")
    sel, def_, wt, val, tbl = knapsack_bottom_up(items, cap, keep_table=True)
    memo_val = knapsack_memoized_top_down(items, cap)
    roll_val = knapsack_rolling_1d(items, cap)
    _, _, greedy_val = knapsack_greedy_value(items, cap)

    assert tbl is not None
    assert val == memo_val == roll_val
    assert val > greedy_val
    assert wt <= cap
    assert len(sel) + len(def_) == len(items)

    rng = random.Random(2501410038)
    for _ in range(20):
        n = rng.randint(1, 14)
        c = rng.randint(5, 30)
        rand_items = [
            CargoItem(f"R{i}", "N1", weight=rng.randint(1, 10), value=rng.randint(10, 95), deadline=2)
            for i in range(n)
        ]
        _, _, w_bu, v_bu, _ = knapsack_bottom_up(rand_items, c, keep_table=False)
        assert v_bu == knapsack_memoized_top_down(rand_items, c)
        assert v_bu == knapsack_rolling_1d(rand_items, c)
        assert w_bu <= c


def test_dijkstra_and_tsp_properties() -> None:
    g = CityGraph(directed=False)
    g.add_road_link("Main", "X", 6.0)
    g.add_road_link("Main", "Y", 2.5)
    g.add_road_link("Y", "X", 2.0)
    g.add_road_link("X", "Z", 3.5)
    g.add_vertex("Island")

    dists, pred = compute_dijkstra(g, "Main")
    assert dists["X"] == 4.5
    assert dists["Z"] == 8.0
    assert math.isinf(dists["Island"])
    assert trace_road_path(pred, "Main", "Z") == ["Main", "Y", "X", "Z"]
    assert trace_road_path(pred, "Main", "Island") == []

    _, depot, _, items, city = read_scenario_json(ROOT / "scenarios" / "faridabad_mini.json")
    stops = list({it.destination for it in items if it.destination != depot})
    dmat, _ = compute_stop_matrix(city, [depot] + stops)
    nn = nearest_neighbor_tour(depot, stops, dmat)
    opt2 = refine_tour_2opt(nn, dmat)
    ex_km, _ = exact_held_karp_tour(depot, stops, dmat)

    assert nn[0] == depot and nn[-1] == depot
    assert set(nn[1:-1]) == set(stops)
    assert compute_tour_km(opt2, dmat) <= compute_tour_km(nn, dmat) + 1e-9
    assert ex_km <= compute_tour_km(opt2, dmat) + 1e-9


@pytest.mark.parametrize(
    "rel",
    [
        "scenarios/faridabad_mini.json",
        "scenarios/ncr_express_medium.json",
        "scenarios/regional_stress_large.json",
    ],
)
def test_end_to_end_scenarios(rel: str) -> None:
    name, depot, cap, items, graph = read_scenario_json(ROOT / rel)
    rep = execute_dispatch_plan(items, graph, depot, cap, scenario_name=name, keep_dp_table=(cap <= 50))
    assert rep.packing.packed_weight <= cap
    assert rep.packing.packed_value > 0
    assert rep.tour.stop_order[0] == depot and rep.tour.stop_order[-1] == depot
    assert rep.tour.total_distance_km > 0


def test_synthetic_city_pipeline() -> None:
    name, depot, cap, items, graph = create_synthetic_city(20, 45, 75, seed=77)
    rep = execute_dispatch_plan(items, graph, depot, cap, scenario_name=name, keep_dp_table=False)
    assert rep.packing.packed_weight <= cap
    assert rep.tour.total_distance_km > 0

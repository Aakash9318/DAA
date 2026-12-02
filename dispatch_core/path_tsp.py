"""Phase 3: Dijkstra Shortest Paths, Nearest-Neighbor TSP, 2-Opt, and Held-Karp Exact TSP."""

from __future__ import annotations

import heapq
import math
from typing import Iterable

from .entities import CityGraph, TourPlan


def compute_dijkstra(
    graph: CityGraph,
    source: str,
) -> tuple[dict[str, float], dict[str, str | None]]:
    """Run Dijkstra's shortest-path algorithm from `source` using a min-heap."""
    if source not in graph.edges_map:
        raise ValueError(f"Source '{source}' not present in CityGraph.")

    dist: dict[str, float] = {v: math.inf for v in graph.edges_map}
    pred: dict[str, str | None] = {v: None for v in graph.edges_map}
    dist[source] = 0.0

    heap: list[tuple[float, str]] = [(0.0, source)]
    while heap:
        curr_dist, u = heapq.heappop(heap)
        if curr_dist > dist[u]:
            continue
        for v, w in graph.adjacent(u):
            cand = curr_dist + w
            if cand < dist[v]:
                dist[v] = cand
                pred[v] = u
                heapq.heappush(heap, (cand, v))
    return dist, pred


def trace_road_path(pred: dict[str, str | None], source: str, target: str) -> list[str]:
    """Reconstruct shortest node sequence from predecessor dictionary."""
    if source == target:
        return [source]
    if pred.get(target) is None:
        return []
    path: list[str] = []
    curr: str | None = target
    while curr is not None:
        path.append(curr)
        if curr == source:
            break
        curr = pred.get(curr)
    if not path or path[-1] != source:
        return []
    path.reverse()
    return path


def compute_stop_matrix(
    graph: CityGraph,
    active_stops: Iterable[str],
) -> tuple[dict[str, dict[str, float]], dict[str, dict[str, list[str]]]]:
    """Compute pairwise shortest-path distances and paths across depot + active stops."""
    nodes = list(dict.fromkeys(active_stops))
    for v in nodes:
        if v not in graph.edges_map:
            raise ValueError(f"Stop '{v}' does not exist in CityGraph.")

    dmat: dict[str, dict[str, float]] = {}
    pmat: dict[str, dict[str, list[str]]] = {}
    for u in nodes:
        dists, preds = compute_dijkstra(graph, u)
        dmat[u] = {v: dists[v] for v in nodes}
        pmat[u] = {v: trace_road_path(preds, u, v) for v in nodes}
    return dmat, pmat


def compute_tour_km(order: list[str], dmat: dict[str, dict[str, float]]) -> float:
    if len(order) <= 1:
        return 0.0
    return round(sum(dmat[order[i]][order[i + 1]] for i in range(len(order) - 1)), 4)


def nearest_neighbor_tour(
    depot: str,
    stops: Iterable[str],
    dmat: dict[str, dict[str, float]],
) -> list[str]:
    """Nearest-Neighbor TSP heuristic returning a closed tour starting at `depot`."""
    pending = sorted({s for s in stops if s != depot})
    if not pending:
        return [depot]

    tour = [depot]
    curr = depot
    while pending:
        nxt = min(pending, key=lambda s: (dmat[curr][s], s))
        if math.isinf(dmat[curr][nxt]):
            raise ValueError(f"Unreachable stop '{nxt}' from '{curr}'.")
        tour.append(nxt)
        pending.remove(nxt)
        curr = nxt

    if math.isinf(dmat[curr][depot]):
        raise ValueError(f"Depot '{depot}' unreachable from '{curr}'.")
    tour.append(depot)
    return tour


def refine_tour_2opt(
    order: list[str],
    dmat: dict[str, dict[str, float]],
    max_iters: int = 500,
) -> list[str]:
    """2-Opt edge-reversal local search over internal tour stops."""
    if len(order) <= 4:
        return list(order)
    tour = list(order)
    improved = True
    it = 0
    while improved and it < max_iters:
        improved = False
        it += 1
        n = len(tour)
        for i in range(1, n - 2):
            for j in range(i + 1, n - 1):
                a, b = tour[i - 1], tour[i]
                c, d = tour[j], tour[j + 1]
                if dmat[a][c] + dmat[b][d] + 1e-9 < dmat[a][b] + dmat[c][d]:
                    tour[i : j + 1] = reversed(tour[i : j + 1])
                    improved = True
    return tour


def exact_held_karp_tour(
    depot: str,
    stops: Iterable[str],
    dmat: dict[str, dict[str, float]],
) -> tuple[float, list[str]]:
    """Exact Held-Karp bitmask DP TSP for small stop counts (k <= 14)."""
    locs = sorted({s for s in stops if s != depot})
    k = len(locs)
    if k == 0:
        return 0.0, [depot]
    if k > 14:
        raise ValueError(f"Held-Karp exact TSP supports <= 14 stops (got {k}).")

    dp: dict[tuple[int, int], tuple[float, int]] = {}
    for i in range(k):
        dp[(1 << i, i)] = (dmat[depot][locs[i]], -1)

    for mask in range(1, 1 << k):
        for last in range(k):
            if not (mask & (1 << last)):
                continue
            pmask = mask ^ (1 << last)
            if pmask == 0:
                continue
            best_c = math.inf
            best_p = -1
            for prev in range(k):
                if not (pmask & (1 << prev)):
                    continue
                cand = dp[(pmask, prev)][0] + dmat[locs[prev]][locs[last]]
                if cand < best_c:
                    best_c = cand
                    best_p = prev
            dp[(mask, last)] = (best_c, best_p)

    full = (1 << k) - 1
    best_total = math.inf
    last_idx = -1
    for i in range(k):
        cand = dp[(full, i)][0] + dmat[locs[i]][depot]
        if cand < best_total:
            best_total = cand
            last_idx = i

    seq: list[str] = []
    mask = full
    curr = last_idx
    while curr != -1:
        seq.append(locs[curr])
        _, prev = dp[(mask, curr)]
        mask ^= 1 << curr
        curr = prev
    seq.reverse()
    return round(best_total, 4), [depot] + seq + [depot]


def build_tour_plan(
    graph: CityGraph,
    depot: str,
    stops: Iterable[str],
    apply_2opt: bool = False,
) -> TourPlan:
    unique_stops = list(dict.fromkeys(s for s in stops if s != depot))
    dmat, pmat = compute_stop_matrix(graph, [depot] + unique_stops)

    order = nearest_neighbor_tour(depot, unique_stops, dmat)
    mode = "nearest_neighbor"
    if apply_2opt and len(order) > 4:
        order = refine_tour_2opt(order, dmat)
        mode = "nearest_neighbor_2opt"

    legs: list[tuple[str, str, float, list[str]]] = []
    road_path: list[str] = []
    if len(order) == 1:
        road_path = [depot]
    else:
        for i in range(len(order) - 1):
            u, v = order[i], order[i + 1]
            km = round(dmat[u][v], 4)
            sub = pmat[u][v]
            legs.append((u, v, km, sub))
            if not road_path:
                road_path.extend(sub)
            else:
                road_path.extend(sub[1:])

    return TourPlan(
        depot=depot,
        stop_order=order,
        road_path=road_path,
        legs=legs,
        total_distance_km=round(sum(leg[2] for leg in legs), 4),
        distance_matrix=dmat,
        tsp_mode=mode,
    )

"""Domain entities, JSON dataset reader, and synthetic network builder."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CargoItem:
    """Represents a parcel/cargo item queued for courier dispatch."""

    item_id: str
    destination: str
    weight: int
    value: int
    deadline: int
    priority: int = 3
    notes: str = ""

    def __post_init__(self) -> None:
        if self.weight <= 0:
            raise ValueError(f"CargoItem {self.item_id}: weight must be positive, got {self.weight}")
        if self.value < 0:
            raise ValueError(f"CargoItem {self.item_id}: value cannot be negative, got {self.value}")
        if self.deadline <= 0:
            raise ValueError(f"CargoItem {self.item_id}: deadline must be positive, got {self.deadline}")


class CityGraph:
    """Weighted road network graph represented with adjacency lists."""

    def __init__(self, directed: bool = False) -> None:
        self.directed = directed
        self.edges_map: dict[str, list[tuple[str, float]]] = {}
        self.coords: dict[str, tuple[float, float]] = {}

    def add_vertex(self, name: str, coord: tuple[float, float] | None = None) -> None:
        if name not in self.edges_map:
            self.edges_map[name] = []
        if coord is not None:
            self.coords[name] = coord

    def add_road_link(self, u: str, v: str, dist_km: float) -> None:
        if dist_km < 0:
            raise ValueError(f"Road ({u}, {v}) distance must be non-negative, got {dist_km}")
        self.add_vertex(u)
        self.add_vertex(v)
        self.edges_map[u].append((v, float(dist_km)))
        if not self.directed and u != v:
            self.edges_map[v].append((u, float(dist_km)))

    @property
    def vertices(self) -> list[str]:
        return list(self.edges_map.keys())

    @property
    def num_vertices(self) -> int:
        return len(self.edges_map)

    @property
    def num_edges(self) -> int:
        total = sum(len(nbrs) for nbrs in self.edges_map.values())
        return total if self.directed else total // 2

    def adjacent(self, vertex: str) -> list[tuple[str, float]]:
        return self.edges_map.get(vertex, [])

    @classmethod
    def from_mapping(cls, raw_graph: dict[str, Any]) -> "CityGraph":
        g = cls(directed=bool(raw_graph.get("directed", False)))
        for node in raw_graph.get("nodes", []):
            if isinstance(node, str):
                g.add_vertex(node)
            else:
                xy = node.get("coord")
                g.add_vertex(node["id"], (float(xy[0]), float(xy[1])) if xy else None)
        for edge in raw_graph.get("edges", []):
            g.add_road_link(edge["u"], edge["v"], float(edge["weight"]))
        return g


@dataclass
class PackingOutput:
    """Phase 2 result: sorted cargo items and optimal 0/1 Knapsack selection."""

    sorted_items: list[CargoItem]
    selected_items: list[CargoItem]
    deferred_items: list[CargoItem]
    capacity: int
    packed_weight: int
    packed_value: int
    utilization_pct: float
    dp_table: list[list[int]] | None = None
    sort_algo: str = "merge"


@dataclass
class TourPlan:
    """Phase 3 result: Dijkstra shortest-path matrix and TSP tour."""

    depot: str
    stop_order: list[str]
    road_path: list[str]
    legs: list[tuple[str, str, float, list[str]]]
    total_distance_km: float
    distance_matrix: dict[str, dict[str, float]] = field(default_factory=dict)
    tsp_mode: str = "nearest_neighbor"


@dataclass
class PlannerReport:
    """Integrated Phase 2 + Phase 3 execution output and stage timings."""

    scenario_name: str
    depot: str
    capacity: int
    packing: PackingOutput
    tour: TourPlan
    timings_ms: dict[str, float]


def read_scenario_json(path: str | Path) -> tuple[str, str, int, list[CargoItem], CityGraph]:
    """Load a courier planning scenario JSON file."""
    fp = Path(path)
    with fp.open("r", encoding="utf-8") as f:
        data = json.load(f)

    name = data.get("name", fp.stem)
    depot = data["depot"]
    cap = int(data["capacity"])
    graph = CityGraph.from_mapping(data["graph"])
    items = [
        CargoItem(
            item_id=p["parcel_id"],
            destination=p["destination"],
            weight=int(p["weight"]),
            value=int(p["value"]),
            deadline=int(p["deadline"]),
            priority=int(p.get("priority", 3)),
            notes=p.get("description", ""),
        )
        for p in data["parcels"]
    ]
    return name, depot, cap, items, graph


def create_synthetic_city(
    num_vertices: int,
    num_items: int,
    capacity: int,
    edge_density: float = 0.20,
    seed: int = 2501410038,
) -> tuple[str, str, int, list[CargoItem], CityGraph]:
    """Generate a connected synthetic road graph and cargo manifest."""
    rng = random.Random(seed)
    graph = CityGraph(directed=False)

    depot = "Main_Depot"
    names = [depot] + [f"Node_{i:03d}" for i in range(1, num_vertices)]
    for nm in names:
        graph.add_vertex(nm, (round(rng.uniform(0, 55), 2), round(rng.uniform(0, 55), 2)))

    for i in range(1, num_vertices):
        parent = rng.randrange(0, i)
        graph.add_road_link(names[i], names[parent], round(rng.uniform(1.6, 11.0), 2))

    existing = {tuple(sorted((u, v))) for u, nbrs in graph.edges_map.items() for v, _ in nbrs}
    max_e = (num_vertices * (num_vertices - 1)) // 2
    target_e = min(max_e, max(num_vertices - 1, int(max_e * edge_density)))
    tries = 0
    while len(existing) < target_e and tries < target_e * 5:
        tries += 1
        u, v = rng.sample(names, 2)
        pair = tuple(sorted((u, v)))
        if pair not in existing:
            existing.add(pair)
            graph.add_road_link(u, v, round(rng.uniform(2.2, 18.5), 2))

    zones = names[1:] if num_vertices > 1 else [depot]
    items: list[CargoItem] = []
    for idx in range(1, num_items + 1):
        w = rng.randint(1, max(2, min(14, capacity // 3)))
        prio = rng.randint(1, 5)
        dl = rng.randint(1, 24)
        val = rng.randint(18, 62) + (6 - prio) * 13
        items.append(
            CargoItem(
                item_id=f"C{idx:03d}",
                destination=rng.choice(zones),
                weight=w,
                value=val,
                deadline=dl,
                priority=prio,
                notes=f"Dispatch Cargo #{idx}",
            )
        )

    return f"Synthetic_{num_vertices}V_{num_items}C", depot, capacity, items, graph

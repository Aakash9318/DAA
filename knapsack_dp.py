"""Phase 2B: 0/1 Knapsack Dynamic Programming (Bottom-Up, Top-Down Memoized, 1D Rolling)."""

from __future__ import annotations

from .entities import CargoItem


def knapsack_bottom_up(
    items: list[CargoItem],
    capacity: int,
    keep_table: bool = True,
) -> tuple[list[CargoItem], list[CargoItem], int, int, list[list[int]] | None]:
    """Bottom-up 2D tabulation for 0/1 Knapsack with backtracking."""
    if capacity < 0:
        raise ValueError(f"Capacity cannot be negative, got {capacity}")
    n = len(items)
    if n == 0 or capacity == 0:
        tbl = [[0] * (capacity + 1) for _ in range(n + 1)] if keep_table else None
        return [], list(items), 0, 0, tbl

    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        it = items[i - 1]
        wt, val = it.weight, it.value
        prev = dp[i - 1]
        curr = dp[i]
        for w in range(capacity + 1):
            if wt <= w:
                take = val + prev[w - wt]
                skip = prev[w]
                curr[w] = take if take > skip else skip
            else:
                curr[w] = prev[w]

    picked_idx: set[int] = set()
    rem = capacity
    for i in range(n, 0, -1):
        if dp[i][rem] != dp[i - 1][rem]:
            picked_idx.add(i - 1)
            rem -= items[i - 1].weight

    selected = [it for idx, it in enumerate(items) if idx in picked_idx]
    deferred = [it for idx, it in enumerate(items) if idx not in picked_idx]
    return selected, deferred, sum(i.weight for i in selected), dp[n][capacity], (dp if keep_table else None)


def knapsack_memoized_top_down(items: list[CargoItem], capacity: int) -> int:
    """Top-down recursive DP with memoization dictionary for Phase 4 comparison."""
    if capacity <= 0 or not items:
        return 0
    memo: dict[tuple[int, int], int] = {}
    n = len(items)

    def solve(idx: int, rem: int) -> int:
        if idx == n or rem == 0:
            return 0
        state = (idx, rem)
        if state in memo:
            return memo[state]
        best = solve(idx + 1, rem)
        it = items[idx]
        if it.weight <= rem:
            best = max(best, it.value + solve(idx + 1, rem - it.weight))
        memo[state] = best
        return best

    return solve(0, capacity)


def knapsack_rolling_1d(items: list[CargoItem], capacity: int) -> int:
    """Space-optimized O(W) rolling-array 0/1 Knapsack."""
    if capacity <= 0 or not items:
        return 0
    dp = [0] * (capacity + 1)
    for it in items:
        if it.weight > capacity:
            continue
        for w in range(capacity, it.weight - 1, -1):
            cand = dp[w - it.weight] + it.value
            if cand > dp[w]:
                dp[w] = cand
    return dp[capacity]


def knapsack_greedy_value(items: list[CargoItem], capacity: int) -> tuple[list[CargoItem], int, int]:
    """Greedy-by-value/weight ratio heuristic (suboptimal reference for Phase 2/4)."""
    ranked = sorted(items, key=lambda x: (-(x.value / x.weight), -x.value, x.weight))
    chosen: list[CargoItem] = []
    wt = 0
    val = 0
    for it in ranked:
        if wt + it.weight <= capacity:
            chosen.append(it)
            wt += it.weight
            val += it.value
    return chosen, wt, val

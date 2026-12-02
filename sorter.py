"""Phase 2A: Cargo Prioritization & Sorting Algorithms.

Implements:
- Stable Top-Down Merge Sort (O(n log n) guaranteed)
- In-place Max-Heap Sort (O(n log n) worst-case, O(1) extra heap work)
- Randomized Quick Sort (O(n log n) expected)
- Early-Exit Bubble Sort (O(n^2) baseline for scaling comparison)
- Timsort wrapper (Python built-in)
"""

from __future__ import annotations

import random
from typing import Callable, TypeVar

from .entities import CargoItem

T = TypeVar("T")


def cargo_rank_key(item: CargoItem) -> tuple[int, int, int, int, str]:
    """Rank cargo by priority tier, business value, deadline, and weight."""
    return (item.priority, -item.value, item.deadline, item.weight, item.item_id)


def merge_sort_stable(seq: list[T], key: Callable[[T], object] | None = None) -> list[T]:
    """Stable O(n log n) top-down Merge Sort."""
    if len(seq) <= 1:
        return list(seq)
    kfn = key if key is not None else (lambda x: x)
    decorated = [(kfn(x), x) for x in seq]
    return [pair[1] for pair in _msort(decorated)]


def _msort(arr: list[tuple[object, T]]) -> list[tuple[object, T]]:
    if len(arr) <= 1:
        return arr
    mid = len(arr) // 2
    left = _msort(arr[:mid])
    right = _msort(arr[mid:])
    merged: list[tuple[object, T]] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i][0] <= right[j][0]:  # type: ignore[operator]
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def heap_sort(seq: list[T], key: Callable[[T], object] | None = None) -> list[T]:
    """O(n log n) worst-case Heap Sort using a max-heap over decorated pairs."""
    n = len(seq)
    if n <= 1:
        return list(seq)
    kfn = key if key is not None else (lambda x: x)
    # Include original index so equal keys retain deterministic order.
    arr = [(kfn(x), idx, x) for idx, x in enumerate(seq)]

    for start in range(n // 2 - 1, -1, -1):
        _sift_down(arr, start, n)

    for end in range(n - 1, 0, -1):
        arr[0], arr[end] = arr[end], arr[0]
        _sift_down(arr, 0, end)

    return [entry[2] for entry in arr]


def _sift_down(arr: list[tuple[object, int, T]], root: int, limit: int) -> None:
    while True:
        left = 2 * root + 1
        if left >= limit:
            break
        largest = left
        right = left + 1
        if right < limit and (arr[right][0], arr[right][1]) > (arr[left][0], arr[left][1]):  # type: ignore[operator]
            largest = right
        if (arr[largest][0], arr[largest][1]) > (arr[root][0], arr[root][1]):  # type: ignore[operator]
            arr[root], arr[largest] = arr[largest], arr[root]
            root = largest
        else:
            break


def randomized_quick_sort(
    seq: list[T],
    key: Callable[[T], object] | None = None,
    seed: int = 2501410038,
) -> list[T]:
    """Randomized 3-way Quick Sort (O(n log n) expected)."""
    if len(seq) <= 1:
        return list(seq)
    kfn = key if key is not None else (lambda x: x)
    rng = random.Random(seed)
    decorated = [(kfn(x), x) for x in seq]
    return [pair[1] for pair in _rqsort(decorated, rng)]


def _rqsort(arr: list[tuple[object, T]], rng: random.Random) -> list[tuple[object, T]]:
    if len(arr) <= 1:
        return arr
    pivot = arr[rng.randrange(len(arr))][0]
    lt, eq, gt = [], [], []
    for entry in arr:
        if entry[0] < pivot:  # type: ignore[operator]
            lt.append(entry)
        elif entry[0] > pivot:  # type: ignore[operator]
            gt.append(entry)
        else:
            eq.append(entry)
    return _rqsort(lt, rng) + eq + _rqsort(gt, rng)


def bubble_sort(seq: list[T], key: Callable[[T], object] | None = None) -> list[T]:
    """Early-exit Bubble Sort (O(n^2) average/worst baseline)."""
    n = len(seq)
    if n <= 1:
        return list(seq)
    kfn = key if key is not None else (lambda x: x)
    arr = [(kfn(x), x) for x in seq]
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            if arr[j][0] > arr[j + 1][0]:  # type: ignore[operator]
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swapped = True
        if not swapped:
            break
    return [pair[1] for pair in arr]


def sort_cargo(items: list[CargoItem], algo: str = "merge") -> list[CargoItem]:
    """Sort cargo manifest using the requested algorithm."""
    name = algo.lower().strip()
    if name in ("merge", "merge_sort"):
        return merge_sort_stable(items, key=cargo_rank_key)
    if name in ("heap", "heap_sort"):
        return heap_sort(items, key=cargo_rank_key)
    if name in ("quick", "quick_sort"):
        return randomized_quick_sort(items, key=cargo_rank_key)
    if name in ("bubble", "bubble_sort"):
        return bubble_sort(items, key=cargo_rank_key)
    if name in ("timsort", "builtin"):
        return sorted(items, key=cargo_rank_key)
    raise ValueError(f"Unsupported sorting algorithm: {algo}")

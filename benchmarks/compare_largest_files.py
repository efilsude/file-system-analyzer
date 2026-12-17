"""Compare the custom bounded Min-Heap against a sort-everything list baseline.

The project requirement is to justify the chosen data structure by measuring it
against an alternative. This script does exactly that for the "largest N files"
analysis:

* ``find_largest_files`` (the application's algorithm) walks the general tree
  with DFS and keeps at most ``K`` candidates in the custom ``MinHeap``.
* ``largest_files_sorted_list`` (defined **only in this script**) keeps *every*
  file candidate in a Python list and sorts it. The application's Min-Heap is
  not modified, and this baseline is never imported by the backend.

Both methods run over the same fixed-seed synthetic tree so the comparison is
reproducible. Timings are medians over several repetitions; peak additional
memory is captured in a *separate* run because ``tracemalloc`` distorts timing.

Every number printed here is measured in-process on the local machine. The
"local API" rows use FastAPI's in-process ``TestClient``; they are **not**
browser timings and must not be presented as such.

Run:

    python -m benchmarks.compare_largest_files
    python -m benchmarks.compare_largest_files --repeats 9 --json results.json
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
import time
import tracemalloc
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.algorithms.disk_analyzer import (  # noqa: E402
    calculate_disk_statistics,
    find_largest_files,
    get_folder_sizes,
)
from backend.core.file_system import FileSystem  # noqa: E402
from backend.core.node import Node  # noqa: E402
from backend.core.tree_operations import calculate_size, dfs  # noqa: E402

DEFAULT_SEED = 20251218
DEFAULT_SCALES = (100, 10_000)
DEFAULT_K = 10
DEFAULT_REPEATS = 7
FILES_PER_FOLDER = 8
FOLDER_FAN_OUT = 4
SIZE_UNIVERSE = 1_000_000_000


# ---------------------------------------------------------------------------
# Synthetic tree construction (fixed seed -> identical tree on every run)
# ---------------------------------------------------------------------------


def build_synthetic_tree(
    file_count: int,
    seed: int = DEFAULT_SEED,
    *,
    distinct_sizes: bool = True,
) -> FileSystem:
    """Build a deterministic virtual tree holding ``file_count`` files.

    Folders are created through ``FileSystem`` only, so every business rule of
    the general tree still holds. With ``distinct_sizes`` the file sizes are
    sampled without replacement, which removes equal-size ties and makes the
    two methods' outputs comparable element by element.
    """
    if file_count <= 0:
        raise ValueError("file_count must be greater than zero")

    file_system = FileSystem()
    rng = random.Random(seed)

    folders: list[Node] = [file_system.get_root()]
    folder_count = max(1, math.ceil(file_count / FILES_PER_FOLDER))
    parent_index = 0
    children_of_parent = 0
    for index in range(folder_count):
        parent = folders[parent_index]
        folders.append(file_system.add_folder(parent.id, f"dir-{index:05d}"))
        children_of_parent += 1
        if children_of_parent == FOLDER_FAN_OUT:
            parent_index += 1
            children_of_parent = 0

    if distinct_sizes:
        sizes = rng.sample(range(1, SIZE_UNIVERSE), file_count)
    else:
        # Deliberately few distinct values so equal sizes occur constantly.
        sizes = [rng.randrange(1, 32) * 1024 for _ in range(file_count)]

    for index, size in enumerate(sizes):
        target = folders[index % len(folders)]
        file_system.add_file(target.id, f"file-{index:06d}.bin", size)

    return file_system


# ---------------------------------------------------------------------------
# Alternative data structure: keep every candidate in a list and sort it
# ---------------------------------------------------------------------------


def largest_files_sorted_list(nodes: Iterable[Node], k: int) -> list[Node]:
    """Return the ``k`` largest files by storing *all* candidates and sorting.

    This is the alternative the project report compares against the Min-Heap.
    It keeps one tuple per file in memory - O(F) additional space for F files -
    and pays O(F log F) for the sort, instead of the heap's O(K) space and
    O(V log K) time. It exists only for measurement and is never used by the
    application.
    """
    if isinstance(k, bool) or not isinstance(k, int):
        raise TypeError("k must be an integer")
    if k <= 0:
        raise ValueError("k must be greater than zero")

    candidates: list[tuple[int, int, Node]] = []
    for sequence, node in enumerate(nodes):
        if getattr(node, "type", None) != "file":
            continue
        candidates.append((int(node.size), sequence, node))

    # Largest size first; earlier DFS position wins an equal-size comparison.
    candidates.sort(key=lambda candidate: (-candidate[0], candidate[1]))
    return [candidate[2] for candidate in candidates[:k]]


# ---------------------------------------------------------------------------
# Measurement helpers
# ---------------------------------------------------------------------------


def median_seconds(operation: Callable[[], Any], repeats: int) -> dict[str, float]:
    """Run ``operation`` ``repeats`` times and summarise the wall-clock cost."""
    samples: list[float] = []
    for _ in range(repeats):
        start = time.perf_counter()
        operation()
        samples.append(time.perf_counter() - start)
    return {
        "median_ms": statistics.median(samples) * 1000.0,
        "min_ms": min(samples) * 1000.0,
        "max_ms": max(samples) * 1000.0,
        "repeats": repeats,
    }


def peak_memory_bytes(operation: Callable[[], Any]) -> int:
    """Return the peak additional allocation of a single ``operation`` call.

    Measured on its own, never together with the timing runs, because
    ``tracemalloc`` adds per-allocation overhead.
    """
    tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        operation()
        _current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return peak


def describe_result(files: Sequence[Node]) -> list[dict[str, Any]]:
    return [{"id": str(node.id), "name": node.name, "size": int(node.size)} for node in files]


# ---------------------------------------------------------------------------
# Scale measurements
# ---------------------------------------------------------------------------


def measure_scale(file_count: int, k: int, repeats: int, seed: int) -> dict[str, Any]:
    """Measure both methods plus the statistics and full-tree responses."""
    file_system = build_synthetic_tree(file_count, seed=seed)
    root = file_system.get_root()

    # Materialise the DFS order once so the comparison isolates the data
    # structure rather than re-measuring the shared traversal.
    nodes = list(dfs(root))
    node_count = len(nodes)

    heap_files = find_largest_files(nodes, k)
    list_files = largest_files_sorted_list(nodes, k)
    heap_desc = describe_result(heap_files)
    list_desc = describe_result(list_files)
    identical = heap_desc == list_desc

    heap_timing = median_seconds(lambda: find_largest_files(nodes, k), repeats)
    list_timing = median_seconds(lambda: largest_files_sorted_list(nodes, k), repeats)
    dfs_timing = median_seconds(lambda: list(dfs(root)), repeats)

    heap_peak = peak_memory_bytes(lambda: find_largest_files(nodes, k))
    list_peak = peak_memory_bytes(lambda: largest_files_sorted_list(nodes, k))

    statistics_timing = median_seconds(lambda: calculate_disk_statistics(dfs(root)), repeats)
    single_subtree_timing = median_seconds(lambda: calculate_size(root), repeats)
    all_folders_timing = median_seconds(
        lambda: get_folder_sizes(dfs(root), calculate_size), repeats
    )
    # The real /api/tree payload is produced by the service layer, which
    # recomputes every folder's size recursively while serialising.
    from backend.services.file_service import FileService

    service = FileService(file_system=file_system)
    tree_payload_timing = median_seconds(service.get_tree, repeats)
    tree_payload_bytes = len(json.dumps(service.get_tree()).encode("utf-8"))

    stats = calculate_disk_statistics(dfs(root))

    return {
        "file_count": file_count,
        "k": k,
        "node_count": node_count,
        "folder_count": stats["folder_count"],
        "total_size": stats["total_size"],
        "results_identical": identical,
        "heap_result": heap_desc,
        "list_result": list_desc,
        "min_heap": {**heap_timing, "peak_memory_bytes": heap_peak},
        "sorted_list": {**list_timing, "peak_memory_bytes": list_peak},
        "dfs_traversal": dfs_timing,
        "statistics": statistics_timing,
        "single_subtree_size": single_subtree_timing,
        "all_folder_sizes": all_folders_timing,
        "full_tree_payload": {**tree_payload_timing, "json_bytes": tree_payload_bytes},
    }


def measure_local_api(file_count: int, k: int, repeats: int, seed: int) -> dict[str, Any]:
    """Measure the FastAPI endpoints in-process (never a browser measurement)."""
    try:
        from fastapi.testclient import TestClient

        from backend.main import create_app
        from backend.services.file_service import FileService
    except ImportError as exc:  # pragma: no cover - optional dependency path
        return {"available": False, "reason": str(exc)}

    file_system = build_synthetic_tree(file_count, seed=seed)
    service = FileService(file_system=file_system)
    client = TestClient(create_app(file_service=service))

    endpoints = {
        "GET /api/tree": "/api/tree",
        "GET /api/analysis/statistics": "/api/analysis/statistics",
        f"GET /api/analysis/largest-files?n={k}": f"/api/analysis/largest-files?n={k}",
        "GET /api/analysis/folders": "/api/analysis/folders",
    }

    measured: dict[str, Any] = {"available": True, "transport": "in-process TestClient"}
    for label, url in endpoints.items():
        response = client.get(url)
        response.raise_for_status()
        timing = median_seconds(lambda u=url: client.get(u), repeats)
        measured[label] = {**timing, "response_bytes": len(response.content)}
    return measured


def verify_tie_handling(file_count: int, k: int, seed: int) -> dict[str, Any]:
    """Check both methods on a tree built from deliberately repeated sizes.

    With equal sizes the two methods may legitimately pick different files of
    the same size, so the contract verified here is that the returned *size*
    sequences match - i.e. both return a valid top-K by size.
    """
    file_system = build_synthetic_tree(file_count, seed=seed, distinct_sizes=False)
    nodes = list(dfs(file_system.get_root()))
    heap_sizes = [node.size for node in find_largest_files(nodes, k)]
    list_sizes = [node.size for node in largest_files_sorted_list(nodes, k)]
    return {
        "file_count": file_count,
        "k": k,
        "distinct_sizes": len({node.size for node in nodes if node.is_file}),
        "heap_sizes": heap_sizes,
        "sorted_list_sizes": list_sizes,
        "size_sequences_identical": heap_sizes == list_sizes,
    }


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


def _fmt(value: float) -> str:
    return f"{value:.3f}"


def _kib(value: int) -> str:
    return f"{value / 1024:.1f}"


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    scales = report["scales"]

    lines.append("### Largest-N selection: custom Min-Heap vs. sort-all list")
    lines.append("")
    lines.append(
        "| Files (V nodes) | N | Method | Median (ms) | Min-Max (ms) | Peak extra memory (KiB) | Same result |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for scale in scales:
        label = f"{scale['file_count']} ({scale['node_count']})"
        heap = scale["min_heap"]
        lst = scale["sorted_list"]
        same = "yes" if scale["results_identical"] else "NO"
        lines.append(
            f"| {label} | {scale['k']} | Custom Min-Heap (app) | {_fmt(heap['median_ms'])} | "
            f"{_fmt(heap['min_ms'])}-{_fmt(heap['max_ms'])} | {_kib(heap['peak_memory_bytes'])} | {same} |"
        )
        lines.append(
            f"| {label} | {scale['k']} | Sorted list (baseline) | {_fmt(lst['median_ms'])} | "
            f"{_fmt(lst['min_ms'])}-{_fmt(lst['max_ms'])} | {_kib(lst['peak_memory_bytes'])} | {same} |"
        )
    lines.append("")

    lines.append("### Scale effects on traversal, statistics and the full-tree response")
    lines.append("")
    lines.append(
        "| Files | DFS (ms) | Statistics (ms) | One subtree size (ms) | All folder sizes (ms) | Tree payload (ms) | Payload (KiB) |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for scale in scales:
        lines.append(
            f"| {scale['file_count']} | {_fmt(scale['dfs_traversal']['median_ms'])} | "
            f"{_fmt(scale['statistics']['median_ms'])} | "
            f"{_fmt(scale['single_subtree_size']['median_ms'])} | "
            f"{_fmt(scale['all_folder_sizes']['median_ms'])} | "
            f"{_fmt(scale['full_tree_payload']['median_ms'])} | "
            f"{_kib(scale['full_tree_payload']['json_bytes'])} |"
        )
    lines.append("")

    api = report.get("local_api", {})
    if api.get("available"):
        lines.append("### Local API (in-process TestClient, not browser time)")
        lines.append("")
        lines.append("| Files | Endpoint | Median (ms) | Response (KiB) |")
        lines.append("|---|---|---|---|")
        for file_count, endpoints in api["by_scale"].items():
            for label, value in endpoints.items():
                if not isinstance(value, dict) or "median_ms" not in value:
                    continue
                lines.append(
                    f"| {file_count} | `{label}` | {_fmt(value['median_ms'])} | "
                    f"{_kib(value['response_bytes'])} |"
                )
        lines.append("")

    tie = report.get("tie_handling")
    if tie:
        lines.append(
            f"Equal-size check ({tie['file_count']} files, only {tie['distinct_sizes']} distinct "
            f"sizes): size sequences identical = {tie['size_sequences_identical']}."
        )
        lines.append("")

    env = report["environment"]
    lines.append(
        f"Measured on {env['platform']}, Python {env['python']}, seed {report['seed']}, "
        f"median of {report['repeats']} repetitions."
    )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__ and __doc__.splitlines()[0])
    parser.add_argument(
        "--scales",
        type=int,
        nargs="+",
        default=list(DEFAULT_SCALES),
        help="File counts to measure (default: 100 10000).",
    )
    parser.add_argument("--k", type=int, default=DEFAULT_K, help="Number of largest files (N).")
    parser.add_argument(
        "--repeats", type=int, default=DEFAULT_REPEATS, help="Timing repetitions per measurement."
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="Synthetic tree seed.")
    parser.add_argument("--json", type=Path, default=None, help="Write the raw report as JSON.")
    parser.add_argument(
        "--skip-api", action="store_true", help="Skip the in-process FastAPI measurements."
    )
    args = parser.parse_args(argv)

    if args.k <= 0:
        parser.error("--k must be greater than zero")
    if args.repeats <= 0:
        parser.error("--repeats must be greater than zero")

    scales = [measure_scale(count, args.k, args.repeats, args.seed) for count in args.scales]

    local_api: dict[str, Any] = {"available": False, "reason": "skipped"}
    if not args.skip_api:
        by_scale: dict[str, Any] = {}
        available = True
        reason = ""
        for count in args.scales:
            measured = measure_local_api(count, args.k, args.repeats, args.seed)
            if not measured.get("available"):
                available = False
                reason = measured.get("reason", "unavailable")
                break
            by_scale[str(count)] = {
                key: value for key, value in measured.items() if key not in ("available", "transport")
            }
        local_api = (
            {"available": True, "transport": "in-process TestClient", "by_scale": by_scale}
            if available
            else {"available": False, "reason": reason}
        )

    report = {
        "seed": args.seed,
        "repeats": args.repeats,
        "k": args.k,
        "environment": {"python": sys.version.split()[0], "platform": sys.platform},
        "scales": scales,
        "local_api": local_api,
        "tie_handling": verify_tie_handling(args.scales[0], args.k, args.seed),
    }

    print(render_markdown(report))

    mismatched = [scale["file_count"] for scale in scales if not scale["results_identical"]]
    if mismatched:
        print(f"\nFAILED: methods disagreed at file counts {mismatched}.")

    if args.json:
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nRaw report written to {args.json}")

    return 1 if mismatched else 0


if __name__ == "__main__":
    raise SystemExit(main())

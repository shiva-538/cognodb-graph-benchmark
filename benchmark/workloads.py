import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

from benchmark.load import read_nodes


def percentiles(latencies_ms):
    arr = np.array(latencies_ms)
    return {
        "p50_ms": round(float(np.percentile(arr, 50)), 3),
        "p95_ms": round(float(np.percentile(arr, 95)), 3),
        "mean_ms": round(float(np.mean(arr)), 3),
        "n": len(arr),
    }


def _timed(fn, *args, **kwargs):
    t0 = time.perf_counter()
    fn(*args, **kwargs)
    return (time.perf_counter() - t0) * 1000.0


def run_traversals(adapter, iterations=100, seed=42):
    rng = random.Random(seed)
    nodes = read_nodes()
    results = {}
    for hops in (1, 2, 3):
        latencies = []
        for _ in range(iterations):
            start = rng.choice(nodes)
            latencies.append(_timed(adapter.query_nhop, start, hops))
        results[f"{hops}hop"] = percentiles(latencies)
    return results


def run_lookups(adapter, iterations=100, seed=43):
    rng = random.Random(seed)
    nodes = read_nodes()
    point_lat = [_timed(adapter.point_lookup, rng.choice(nodes)) for _ in range(iterations)]
    filtered_lat = [_timed(adapter.filtered_lookup, 3) for _ in range(iterations)]
    return {
        "point_lookup": percentiles(point_lat),
        "filtered_lookup": percentiles(filtered_lat),
    }


def run_aggregation(adapter, iterations=100):
    lat = [_timed(adapter.aggregation) for _ in range(iterations)]
    return {"aggregation": percentiles(lat)}


def run_mixed_workload(adapter, concurrency=10, duration_seconds=15, write_ratio=0.2, seed=44):
    """Sustained read/write throughput at a given client concurrency.
    Each thread opens its own session/connection via the adapter."""
    rng = random.Random(seed)
    stop_at = time.perf_counter() + duration_seconds
    completed = {"reads": 0, "writes": 0, "errors": 0}

    def worker(worker_seed):
        local_rng = random.Random(worker_seed)
        local_ops = {"reads": 0, "writes": 0, "errors": 0}
        while time.perf_counter() < stop_at:
            is_write = local_rng.random() < write_ratio
            try:
                adapter.mixed_op(is_write, local_rng)
                local_ops["writes" if is_write else "reads"] += 1
            except Exception:
                local_ops["errors"] += 1
        return local_ops

    with ThreadPoolExecutor(max_workers=concurrency) as ex:
        futures = [ex.submit(worker, rng.randint(0, 1 << 30)) for _ in range(concurrency)]
        for f in as_completed(futures):
            r = f.result()
            for k in completed:
                completed[k] += r[k]

    total_ops = completed["reads"] + completed["writes"]
    return {
        "concurrency": concurrency,
        "duration_seconds": duration_seconds,
        "write_ratio": write_ratio,
        "total_ops": total_ops,
        "errors": completed["errors"],
        "throughput_qps": round(total_ops / duration_seconds, 2),
    }


def run_all_workloads(adapter, iterations=100, concurrency_sweep=(1, 10, 40)):
    out = {
        "traversals": run_traversals(adapter, iterations=iterations),
        "lookups": run_lookups(adapter, iterations=iterations),
        "aggregation": run_aggregation(adapter, iterations=iterations),
        "mixed_workload": [
            run_mixed_workload(adapter, concurrency=c) for c in concurrency_sweep
        ],
    }
    return out

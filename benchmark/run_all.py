"""
One-command entry point. Loads data into every configured platform, runs
every required workload, and writes results/results.json. Platforms that
fail to connect or error out are recorded with the error, not silently
skipped, per the assignment's "record every caveat honestly" rule.

Usage:
    python -m benchmark.run_all --platforms cognodb neo4j memgraph arangodb dgraph
    python -m benchmark.run_all --iterations 100 --concurrency 1 10 40
"""
import argparse
import json
import os
import time
import traceback

from benchmark.platforms import get_platforms
from benchmark.load import load_platform
from benchmark.workloads import run_all_workloads

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--platforms", nargs="+", default=None,
                     help="subset of: cognodb neo4j memgraph arangodb dgraph")
    ap.add_argument("--iterations", type=int, default=100)
    ap.add_argument("--concurrency", nargs="+", type=int, default=[1, 10, 40])
    ap.add_argument("--batch-size", type=int, default=1000)
    args = ap.parse_args()

    platforms = get_platforms(args.platforms)
    all_results = {}

    for name, adapter in platforms.items():
        print(f"\n=== {name} ===")
        entry = {"platform": name, "started_at": time.time()}
        try:
            entry["load"] = load_platform(adapter, batch_size=args.batch_size)
            print(f"[{name}] load: {entry['load']}")
            entry["workloads"] = run_all_workloads(
                adapter, iterations=args.iterations, concurrency_sweep=args.concurrency
            )
            entry["status"] = "ok"
        except Exception as e:
            entry["status"] = "error"
            entry["error"] = str(e)
            entry["traceback"] = traceback.format_exc()
            print(f"[{name}] FAILED: {e}")
        finally:
            try:
                adapter.close()
            except Exception:
                pass
        entry["finished_at"] = time.time()
        all_results[name] = entry

    os.makedirs(RESULTS_DIR, exist_ok=True)
    out_path = os.path.join(RESULTS_DIR, "results.json")
    existing = {}
    if os.path.exists(out_path):
        with open(out_path) as f:
            existing = json.load(f)
    existing.update(all_results)
    with open(out_path, "w") as f:
        json.dump(existing, f, indent=2, default=str)
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()

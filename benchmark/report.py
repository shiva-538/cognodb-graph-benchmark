"""
Reads results/results.json and generates:
  - results/results_matrix.md   (markdown tables to paste into README)
  - results/*.png               (bar charts per metric)

Usage: python -m benchmark.report
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")


def load_results():
    with open(os.path.join(RESULTS_DIR, "results.json")) as f:
        return json.load(f)


def md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)


def bar_chart(title, labels, values, ylabel, out_name):
    plt.figure(figsize=(7, 4))
    plt.bar(labels, values)
    plt.title(title)
    plt.ylabel(ylabel)
    plt.xticks(rotation=20)
    plt.tight_layout()
    path = os.path.join(RESULTS_DIR, out_name)
    plt.savefig(path)
    plt.close()
    return path


def main():
    data = load_results()
    ok_platforms = {k: v for k, v in data.items() if v.get("status") == "ok"}
    failed = {k: v for k, v in data.items() if v.get("status") != "ok"}

    sections = []

    # --- Data loading ---
    rows = []
    for name, entry in ok_platforms.items():
        l = entry["load"]
        rows.append([name, l["node_count"], l["edge_count"],
                     round(l["nodes_per_sec"] or 0, 1),
                     round(l["edges_per_sec"] or 0, 1),
                     round(l["total_load_seconds"], 1)])
    sections.append("## Data loading\n" + md_table(
        ["Platform", "Nodes", "Edges", "Nodes/sec", "Edges/sec", "Total load time (s)"], rows))

    if rows:
        bar_chart("Ingest throughput (edges/sec)",
                   [r[0] for r in rows], [r[4] for r in rows],
                   "edges/sec", "chart_ingest.png")

    # --- Traversals ---
    for hop in ("1hop", "2hop", "3hop"):
        rows = []
        for name, entry in ok_platforms.items():
            t = entry["workloads"]["traversals"].get(hop, {})
            rows.append([name, t.get("p50_ms"), t.get("p95_ms")])
        sections.append(f"## Traversal latency — {hop}\n" + md_table(
            ["Platform", "p50 (ms)", "p95 (ms)"], rows))

    # --- Lookups ---
    rows = []
    for name, entry in ok_platforms.items():
        pl = entry["workloads"]["lookups"]["point_lookup"]
        fl = entry["workloads"]["lookups"]["filtered_lookup"]
        idx = ", ".join(entry["load"].get("indexed_properties", [])) or "none"
        rows.append([name, pl["p50_ms"], pl["p95_ms"], fl["p50_ms"], fl["p95_ms"], idx])
    sections.append("## Lookups\n" + md_table(
        ["Platform", "Point p50", "Point p95", "Filtered p50", "Filtered p95", "Indexed properties"],
        rows))

    # --- Aggregation ---
    rows = []
    for name, entry in ok_platforms.items():
        a = entry["workloads"]["aggregation"]["aggregation"]
        rows.append([name, a["p50_ms"], a["p95_ms"]])
    sections.append("## Aggregation\n" + md_table(["Platform", "p50 (ms)", "p95 (ms)"], rows))

    # --- Mixed workload ---
    rows = []
    for name, entry in ok_platforms.items():
        for m in entry["workloads"]["mixed_workload"]:
            rows.append([name, m["concurrency"], m["write_ratio"], m["throughput_qps"], m["errors"]])
    sections.append("## Mixed read/write throughput\n" + md_table(
        ["Platform", "Concurrency", "Write ratio", "Throughput (qps)", "Errors"], rows))

    # --- Failures / caveats ---
    if failed:
        rows = [[name, entry.get("error", "unknown")] for name, entry in failed.items()]
        sections.append("## Platforms that failed to complete\n" + md_table(
            ["Platform", "Error"], rows))

    out_path = os.path.join(RESULTS_DIR, "results_matrix.md")
    with open(out_path, "w") as f:
        f.write("\n\n".join(sections) + "\n")
    print(f"Wrote {out_path}")
    print("Charts written to results/*.png")


if __name__ == "__main__":
    main()

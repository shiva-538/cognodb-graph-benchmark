"""
Downloads a subset of the SNAP soc-Pokec social network and writes
data/nodes.csv and data/edges.csv sized to ~150k-200k relationships
(well inside every platform's free tier).

If SNAP is unreachable (firewalled, rate-limited, etc.), falls back to a
synthetic scale-free graph of the same target size via networkx, so the
harness never blocks on network access. This fallback is logged loudly and
MUST be disclosed in the README if it's what actually got used.

Usage: python data/download_dataset.py --target-edges 150000
"""
import argparse
import csv
import gzip
import io
import os
import random
import sys
from collections import defaultdict, deque

import requests

SNAP_URL = "https://snap.stanford.edu/data/soc-pokec-relationships.txt.gz"
OUT_DIR = os.path.dirname(__file__)


def bfs_sample(edge_iter, target_edges, seed=42):
    """Stream edges, build adjacency lazily, BFS from a seed node until
    we've collected ~target_edges edges in a single connected component.
    Keeps memory bounded instead of materializing the full ~30M-edge file."""
    random.seed(seed)
    adj = defaultdict(list)
    first_node = None
    for i, (a, b) in enumerate(edge_iter):
        adj[a].append(b)
        if first_node is None:
            first_node = a
        if i > target_edges * 40:  # enough raw edges to guarantee a dense BFS
            break

    visited = {first_node}
    queue = deque([first_node])
    kept_edges = []
    while queue and len(kept_edges) < target_edges:
        node = queue.popleft()
        for nbr in adj.get(node, []):
            if len(kept_edges) >= target_edges:
                break
            kept_edges.append((node, nbr))
            if nbr not in visited:
                visited.add(nbr)
                queue.append(nbr)
    return kept_edges, visited


def try_snap(target_edges):
    print(f"Downloading {SNAP_URL} ...", file=sys.stderr)
    r = requests.get(SNAP_URL, stream=True, timeout=30)
    r.raise_for_status()
    buf = io.BytesIO(r.content)
    with gzip.open(buf, "rt") as f:
        def gen():
            for line in f:
                if line.startswith("#"):
                    continue
                a, b = line.strip().split("\t")
                yield a, b
        edges, nodes = bfs_sample(gen(), target_edges)
    return edges, nodes


def synthetic_fallback(target_edges):
    import networkx as nx
    print("WARNING: falling back to synthetic scale-free graph "
          "(SNAP unreachable). Disclose this in README.", file=sys.stderr)
    n_nodes = max(target_edges // 6, 1000)  # ~6 edges/node, similar to soc-Pokec avg degree
    g = nx.barabasi_albert_graph(n_nodes, 3, seed=42)
    edges = [(str(a), str(b)) for a, b in g.edges()][:target_edges]
    nodes = {str(n) for e in edges for n in e}
    return edges, nodes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target-edges", type=int, default=150000)
    args = ap.parse_args()

    try:
        edges, nodes = try_snap(args.target_edges)
        source = "SNAP soc-Pokec (https://snap.stanford.edu/data/soc-pokec-relationships.html)"
    except Exception as e:
        print(f"SNAP download failed ({e}); using synthetic fallback.", file=sys.stderr)
        edges, nodes = synthetic_fallback(args.target_edges)
        source = "SYNTHETIC (barabasi_albert_graph, SNAP unreachable)"

    nodes_path = os.path.join(OUT_DIR, "nodes.csv")
    edges_path = os.path.join(OUT_DIR, "edges.csv")
    with open(nodes_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id"])
        for n in sorted(nodes):
            w.writerow([n])
    with open(edges_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["src", "dst"])
        for a, b in edges:
            w.writerow([a, b])

    with open(os.path.join(OUT_DIR, "SOURCE.txt"), "w") as f:
        f.write(f"source: {source}\nnodes: {len(nodes)}\nedges: {len(edges)}\n")

    print(f"Wrote {len(nodes)} nodes, {len(edges)} edges from: {source}")


if __name__ == "__main__":
    main()

import csv
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def read_nodes():
    with open(os.path.join(DATA_DIR, "nodes.csv")) as f:
        return [row["id"] for row in csv.DictReader(f)]


def read_edges():
    with open(os.path.join(DATA_DIR, "edges.csv")) as f:
        return [(row["src"], row["dst"]) for row in csv.DictReader(f)]


def load_platform(adapter, batch_size=1000):
    """Wipes, indexes, and bulk-loads one platform. Returns a metrics dict
    matching the 'Data loading' row of the required metrics table."""
    nodes = read_nodes()
    edges = read_edges()

    adapter.connect()
    adapter.wipe()
    adapter.create_indexes()

    n_count, n_seconds = adapter.load_nodes(nodes, batch_size=batch_size)
    e_count, e_seconds = adapter.load_edges(edges, batch_size=batch_size)

    total_seconds = n_seconds + e_seconds
    return {
        "platform": adapter.name,
        "node_count": n_count,
        "edge_count": e_count,
        "nodes_per_sec": n_count / n_seconds if n_seconds else None,
        "edges_per_sec": e_count / e_seconds if e_seconds else None,
        "total_load_seconds": total_seconds,
        "indexed_properties": getattr(adapter, "indexed_properties", []),
    }

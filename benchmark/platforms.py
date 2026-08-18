"""
Central registry mapping platform name -> adapter instance, built from env
vars (see .env.example). Add/remove entries here to change which platforms
a run covers.
"""
import os

from dotenv import load_dotenv

from benchmark.adapters.bolt_adapter import BoltAdapter
from benchmark.adapters.arango_adapter import ArangoAdapter
from benchmark.adapters.dgraph_adapter import DgraphAdapter

load_dotenv()


def get_platforms(only=None):
    all_platforms = {
        "cognodb": lambda: BoltAdapter(
            "cognodb",
            os.environ["COGNODB_URI"],
            os.environ.get("COGNODB_USER", "cognodb"),
            os.environ["COGNODB_PASSWORD"],
        ),
        "neo4j": lambda: BoltAdapter(
            "neo4j",
            os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
            os.environ.get("NEO4J_USER", "neo4j"),
            os.environ.get("NEO4J_PASSWORD", "benchmarkpass"),
        ),
        "memgraph": lambda: BoltAdapter(
            "memgraph",
            os.environ.get("MEMGRAPH_URI", "bolt://localhost:7688"),
            os.environ.get("MEMGRAPH_USER", ""),
            os.environ.get("MEMGRAPH_PASSWORD", ""),
        ),
        "arangodb": lambda: ArangoAdapter(
            os.environ.get("ARANGO_URL", "http://localhost:8529"),
            os.environ.get("ARANGO_USER", "root"),
            os.environ.get("ARANGO_PASSWORD", "benchmarkpass"),
            os.environ.get("ARANGO_DB", "benchmark"),
        ),
        "dgraph": lambda: DgraphAdapter(
            os.environ.get("DGRAPH_URI", "localhost:9080"),
        ),
    }
    names = only or list(all_platforms.keys())
    return {n: all_platforms[n]() for n in names}

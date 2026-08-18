"""
One adapter for every bolt+Cypher-speaking platform: CognoDB Cloud, Neo4j,
and Memgraph are all wire-compatible with the official Neo4j Python driver,
so they share this implementation. This is also why CognoDB's setup docs
say 'connect with an official Neo4j driver' - it's a Bolt/Cypher-compatible
server.
"""
import random
import time

from neo4j import GraphDatabase

from .base import BaseAdapter


class BoltAdapter(BaseAdapter):
    def __init__(self, name, uri, user, password, encrypted=None):
        self.name = name
        self.uri = uri
        self.user = user
        self.password = password
        self.driver = None
        self.indexed_properties = []

    def connect(self):
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        self.driver.verify_connectivity()

    def close(self):
        if self.driver:
            self.driver.close()

    def wipe(self):
        with self.driver.session() as s:
            s.run("MATCH (n) DETACH DELETE n")

    def create_indexes(self):
        with self.driver.session() as s:
            try:
                s.run("CREATE INDEX node_id_idx IF NOT EXISTS FOR (n:Node) ON (n.id)")
                self.indexed_properties = ["Node.id"]
            except Exception as e:
                print(f"[{self.name}] index creation failed/unsupported: {e}")

    def load_nodes(self, node_ids, batch_size=1000):
        t0 = time.perf_counter()
        node_ids = list(node_ids)
        with self.driver.session() as s:
            for i in range(0, len(node_ids), batch_size):
                batch = node_ids[i:i + batch_size]
                s.run(
                    "UNWIND $ids AS id CREATE (:Node {id: id})",
                    ids=batch,
                )
        return len(node_ids), time.perf_counter() - t0

    def load_edges(self, edges, batch_size=1000):
        t0 = time.perf_counter()
        edges = list(edges)
        with self.driver.session() as s:
            for i in range(0, len(edges), batch_size):
                batch = [{"src": a, "dst": b} for a, b in edges[i:i + batch_size]]
                s.run(
                    "UNWIND $rows AS row "
                    "MATCH (a:Node {id: row.src}), (b:Node {id: row.dst}) "
                    "CREATE (a)-[:FOLLOWS]->(b)",
                    rows=batch,
                )
        return len(edges), time.perf_counter() - t0

    def query_nhop(self, start_id, hops: int):
        with self.driver.session() as s:
            q = (
                f"MATCH (a:Node {{id: $id}})-[:FOLLOWS*{hops}..{hops}]->(b) "
                "RETURN DISTINCT b.id AS id"
            )
            return [r["id"] for r in s.run(q, id=start_id)]

    def point_lookup(self, node_id):
        with self.driver.session() as s:
            r = s.run("MATCH (n:Node {id: $id}) RETURN n.id AS id", id=node_id).single()
            return r["id"] if r else None

    def filtered_lookup(self, min_degree):
        with self.driver.session() as s:
            q = (
                "MATCH (n:Node)-[:FOLLOWS]->(m) "
                "WITH n, count(m) AS deg "
                "WHERE deg >= $min_degree "
                "RETURN n.id AS id LIMIT 100"
            )
            return [r["id"] for r in s.run(q, min_degree=min_degree)]

    def aggregation(self):
        with self.driver.session() as s:
            q = (
                "MATCH (n:Node)-[:FOLLOWS]->(m) "
                "RETURN count(*) AS edge_count"
            )
            return s.run(q).single()["edge_count"]

    def mixed_op(self, is_write, rng):
        with self.driver.session() as s:
            if is_write:
                a, b = rng.randint(0, 999999), rng.randint(0, 999999)
                s.run(
                    "MERGE (a:Node {id: $a}) MERGE (b:Node {id: $b}) "
                    "CREATE (a)-[:FOLLOWS]->(b)",
                    a=f"mixed-{a}", b=f"mixed-{b}",
                )
            else:
                s.run(
                    "MATCH (n:Node)-[:FOLLOWS]->(m) RETURN m.id LIMIT 1"
                ).consume()

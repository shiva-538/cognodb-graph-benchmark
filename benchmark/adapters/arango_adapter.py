import time

from arango import ArangoClient

from .base import BaseAdapter


class ArangoAdapter(BaseAdapter):
    name = "arangodb"

    def __init__(self, url, user, password, db_name):
        self.url = url
        self.user = user
        self.password = password
        self.db_name = db_name
        self.db = None
        self.indexed_properties = []

    def connect(self):
        client = ArangoClient(hosts=self.url)
        sys_db = client.db("_system", username=self.user, password=self.password)
        if not sys_db.has_database(self.db_name):
            sys_db.create_database(self.db_name)
        self.db = client.db(self.db_name, username=self.user, password=self.password)
        if not self.db.has_collection("nodes"):
            self.db.create_collection("nodes")
        if not self.db.has_collection("edges"):
            self.db.create_collection("edges", edge=True)

    def close(self):
        pass

    def wipe(self):
        self.db.collection("nodes").truncate()
        self.db.collection("edges").truncate()

    def create_indexes(self):
        self.db.collection("nodes").add_persistent_index(fields=["gid"], unique=True)
        self.indexed_properties = ["nodes.gid"]

    def load_nodes(self, node_ids, batch_size=1000):
        t0 = time.perf_counter()
        node_ids = list(node_ids)
        coll = self.db.collection("nodes")
        for i in range(0, len(node_ids), batch_size):
            batch = [{"_key": gid, "gid": gid} for gid in node_ids[i:i + batch_size]]
            coll.insert_many(batch, overwrite=True)
        return len(node_ids), time.perf_counter() - t0

    def load_edges(self, edges, batch_size=1000):
        t0 = time.perf_counter()
        edges = list(edges)
        coll = self.db.collection("edges")
        for i in range(0, len(edges), batch_size):
            batch = [
                {"_from": f"nodes/{a}", "_to": f"nodes/{b}"}
                for a, b in edges[i:i + batch_size]
            ]
            coll.insert_many(batch, overwrite=True)
        return len(edges), time.perf_counter() - t0

    def query_nhop(self, start_id, hops: int):
        aql = f"""
        FOR v IN {hops}..{hops} OUTBOUND @start edges
          RETURN DISTINCT v.gid
        """
        cursor = self.db.aql.execute(aql, bind_vars={"start": f"nodes/{start_id}"})
        return list(cursor)

    def point_lookup(self, node_id):
        doc = self.db.collection("nodes").get(node_id)
        return doc["gid"] if doc else None

    def filtered_lookup(self, min_degree):
        aql = """
        FOR n IN nodes
          LET deg = LENGTH(FOR v IN 1..1 OUTBOUND n edges RETURN 1)
          FILTER deg >= @min_degree
          LIMIT 100
          RETURN n.gid
        """
        cursor = self.db.aql.execute(aql, bind_vars={"min_degree": min_degree})
        return list(cursor)

    def aggregation(self):
        aql = "RETURN LENGTH(edges)"
        return list(self.db.aql.execute(aql))[0]

    def mixed_op(self, is_write, rng):
        if is_write:
            a, b = f"mixed-{rng.randint(0, 999999)}", f"mixed-{rng.randint(0, 999999)}"
            coll = self.db.collection("nodes")
            coll.insert({"_key": a, "gid": a}, overwrite=True)
            coll.insert({"_key": b, "gid": b}, overwrite=True)
            self.db.collection("edges").insert(
                {"_from": f"nodes/{a}", "_to": f"nodes/{b}"}
            )
        else:
            aql = "FOR e IN edges LIMIT 1 RETURN e._to"
            list(self.db.aql.execute(aql))

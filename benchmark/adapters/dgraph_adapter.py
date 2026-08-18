import json
import time

import pydgraph

from .base import BaseAdapter


class DgraphAdapter(BaseAdapter):
    name = "dgraph"

    def __init__(self, uri):
        self.uri = uri
        self.client_stub = None
        self.client = None
        self.indexed_properties = []

    def connect(self):
        self.client_stub = pydgraph.DgraphClientStub(self.uri)
        self.client = pydgraph.DgraphClient(self.client_stub)

    def close(self):
        if self.client_stub:
            self.client_stub.close()

    def wipe(self):
        self.client.alter(pydgraph.Operation(drop_all=True))
        self.create_indexes()

    def create_indexes(self):
        schema = "gid: string @index(exact) . follows: [uid] @reverse ."
        self.client.alter(pydgraph.Operation(schema=schema))
        self.indexed_properties = ["gid (exact)"]

    def load_nodes(self, node_ids, batch_size=1000):
        t0 = time.perf_counter()
        node_ids = list(node_ids)
        for i in range(0, len(node_ids), batch_size):
            batch = node_ids[i:i + batch_size]
            txn = self.client.txn()
            try:
                mutation = [{"gid": gid} for gid in batch]
                txn.mutate(set_obj=mutation)
                txn.commit()
            finally:
                txn.discard()
        return len(node_ids), time.perf_counter() - t0

    def _uid_for(self, gid):
        query = f'{{ q(func: eq(gid, "{gid}")) {{ uid }} }}'
        res = json.loads(self.client.txn(read_only=True).query(query).json)
        return res["q"][0]["uid"] if res["q"] else None

    def load_edges(self, edges, batch_size=500):
        t0 = time.perf_counter()
        edges = list(edges)
        uid_cache = {}

        def uid(gid):
            if gid not in uid_cache:
                u = self._uid_for(gid)
                uid_cache[gid] = u
            return uid_cache[gid]

        for i in range(0, len(edges), batch_size):
            batch = edges[i:i + batch_size]
            txn = self.client.txn()
            try:
                mutation = []
                for a, b in batch:
                    ua, ub = uid(a), uid(b)
                    if ua and ub:
                        mutation.append({"uid": ua, "follows": [{"uid": ub}]})
                if mutation:
                    txn.mutate(set_obj=mutation)
                    txn.commit()
            finally:
                txn.discard()
        return len(edges), time.perf_counter() - t0

    def query_nhop(self, start_id, hops: int):
        chain = "follows { " * hops + "uid " + "}" * hops
        query = f"""
        {{ q(func: eq(gid, "{start_id}")) {{ {chain} }} }}
        """
        res = json.loads(self.client.txn(read_only=True).query(query).json)
        # walk to the deepest level and flatten uids
        out = res["q"]
        for _ in range(hops):
            nxt = []
            for node in out:
                nxt.extend(node.get("follows", []))
            out = nxt
        return [n["uid"] for n in out]

    def point_lookup(self, node_id):
        query = f'{{ q(func: eq(gid, "{node_id}")) {{ gid }} }}'
        res = json.loads(self.client.txn(read_only=True).query(query).json)
        return res["q"][0]["gid"] if res["q"] else None

    def filtered_lookup(self, min_degree):
        query = f"""
        {{ q(func: has(follows)) @filter(ge(count(follows), {min_degree})) (first: 100) {{ gid }} }}
        """
        res = json.loads(self.client.txn(read_only=True).query(query).json)
        return [n.get("gid") for n in res["q"]]

    def aggregation(self):
        query = "{ q(func: has(follows)) { c: count(follows) } }"
        res = json.loads(self.client.txn(read_only=True).query(query).json)
        return sum(n["c"] for n in res["q"])

    def mixed_op(self, is_write, rng):
        if is_write:
            a, b = f"mixed-{rng.randint(0, 999999)}", f"mixed-{rng.randint(0, 999999)}"
            txn = self.client.txn()
            try:
                txn.mutate(set_obj=[{"gid": a, "follows": [{"gid": b}]}])
                txn.commit()
            finally:
                txn.discard()
        else:
            query = "{ q(func: has(follows), first: 1) { follows { uid } } }"
            self.client.txn(read_only=True).query(query)

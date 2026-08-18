"""
Common interface every platform adapter implements, so workloads.py and
load.py never branch on "which database" — they just call these methods.
This is what makes the harness fair: identical logical operations, timed
identically, across every backend.
"""
from abc import ABC, abstractmethod


class BaseAdapter(ABC):
    name: str = "base"

    @abstractmethod
    def connect(self):
        ...

    @abstractmethod
    def close(self):
        ...

    @abstractmethod
    def wipe(self):
        """Clear all data before a fresh load."""

    @abstractmethod
    def create_indexes(self):
        """Create whatever index the platform needs for the 'id' lookup
        property. Must record what was actually created (some free tiers
        cap index count/type) via self.indexed_properties."""

    @abstractmethod
    def load_nodes(self, node_ids, batch_size=1000):
        """Bulk-load nodes. Return (count, seconds_elapsed)."""

    @abstractmethod
    def load_edges(self, edges, batch_size=1000):
        """Bulk-load edges as (src, dst) id pairs. Return (count, seconds_elapsed)."""

    @abstractmethod
    def query_nhop(self, start_id, hops: int):
        """Return list of node ids reachable in exactly `hops` hops (or the
        platform's closest equivalent) from start_id."""

    @abstractmethod
    def point_lookup(self, node_id):
        """Fetch a single node by id (uses the id index)."""

    @abstractmethod
    def filtered_lookup(self, min_degree):
        """Fetch nodes with out-degree >= min_degree (a filtered/indexed scan)."""

    @abstractmethod
    def aggregation(self):
        """Count nodes grouped by some derived bucket (e.g. out-degree bucket),
        or relationship count by type — whatever is the natural analogue."""

    @abstractmethod
    def mixed_op(self, is_write: bool, rng):
        """One unit of work for the mixed workload: either a random 1-hop
        read or a single edge write (rng is a random.Random for reproducibility)."""

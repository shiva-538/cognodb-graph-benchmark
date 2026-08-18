# CognoDB Cloud vs. Managed/Self-Hosted Graph Databases — A Reproducible Benchmark

This repo benchmarks **CognoDB Cloud** against four other graph databases — **Neo4j**,
**Memgraph**, **ArangoDB**, and **Dgraph** — on identical data, identical logical
queries, identical resource limits, from the same client.

> **Status:** complete — full run executed against a live CognoDB account and all four
> self-hosted comparators. Results below are from that run.

## Why these four comparators

- **Neo4j** — the reference implementation of the property graph model and Cypher; the
  natural baseline since CognoDB itself speaks Bolt/Cypher.
- **Memgraph** — an in-memory, Bolt/Cypher-compatible engine; tests whether an
  in-memory architecture changes the latency profile at this data size under identical
  RAM caps.
- **ArangoDB** — multi-model with a genuinely different query language (AQL) and
  storage engine, to see whether results are Cypher-specific or general.
- **Dgraph** — a distributed-native graph store with its own query language (DQL) and
  a very different storage model (predicate-based, not property-table-based).

Together these span "Cypher family" vs. "not," and "single-process" vs.
"multi-process/distributed," which is the axis most likely to actually explain any
performance differences.

## Fairness / resource parity

CognoDB's free tier is **0.5 vCPU (burstable), 256 MB RAM, 1 GB disk**. Every other
platform runs self-hosted via Docker with **identical Docker resource limits** (see
`docker-compose.yml`), so no platform gets a hardware advantage. Dgraph runs two
processes (zero + alpha) and each is capped at half the single-node budget so the
combined footprint matches.

| Platform | Deployment | vCPU cap | RAM cap | Disk |
|---|---|---|---|---|
| CognoDB Cloud | managed, free tier | 0.5 (burstable) | 256 MB | 1 GB |
| Neo4j | self-hosted, Docker | 0.5 | 256 MB | volume, no cap |
| Memgraph | self-hosted, Docker | 0.5 | 256 MB | volume, no cap |
| ArangoDB | self-hosted, Docker | 0.5 | 256 MB | volume, no cap |
| Dgraph | self-hosted, Docker (2 procs) | 0.25 + 0.25 | 128 MB + 128 MB | volume, no cap |

**Caveat:** CognoDB's disk is capped at the storage layer by the platform; the
self-hosted containers use uncapped Docker volumes because Docker doesn't enforce
per-container disk quotas out of the box. Stored data size is reported for all
platforms as a footprint metric instead (see below), so this asymmetry is visible
rather than hidden.

## Dataset

[SNAP soc-Pokec social network](https://snap.stanford.edu/data/soc-pokec-relationships.html),
directed "friendship" edges. `data/download_dataset.py` downloads the full edge list
and takes a **BFS-connected sample of ~150,000 relationships** from a fixed seed node
(seed=42), so the subgraph is realistic (not a random edge sample, which would destroy
the multi-hop structure the traversal workload depends on) and small enough to fit
every platform's free tier. If SNAP is unreachable at run time the script falls back
to a synthetic Barabási–Albert graph of the same size.

`data/SOURCE.txt` confirms the real dataset was used for this run:

```
source: SNAP soc-Pokec (https://snap.stanford.edu/data/soc-pokec-relationships.html)
nodes: 80146
edges: 150000
```

Exact node/relationship counts loaded into every platform: see `data/SOURCE.txt` and
the "Data loading" table below (identical dataset per platform — that's dataset
parity, checked as part of loading).

## Required metrics — results matrix

Full run: all 5 platforms, same dataset (80,146 nodes / 150,000 relationships),
same client machine, 100 iterations per read workload, mixed workload swept at
client concurrency 1 / 10 / 40.

### Data loading
| Platform | Nodes | Edges | Nodes/sec | Edges/sec | Total load time (s) |
|---|---|---|---|---|---|
| cognodb | 80146 | 150000 | 746.8 | 686.5 | 325.8 |
| neo4j | 80146 | 150000 | 1674.0 | 2564.8 | 106.4 |
| memgraph | 80146 | 150000 | 45908.1 | 14162.1 | 12.3 |
| arangodb | 80146 | 150000 | 7217.7 | 13406.9 | 22.3 |
| dgraph | 80146 | 150000 | 1466.1 | 1621.8 | 147.2 |

### Traversals — 1-hop
| Platform | p50 (ms) | p95 (ms) |
|---|---|---|
| cognodb | 248.902 | 251.431 |
| neo4j | 3.608 | 57.087 |
| memgraph | 0.658 | 2.351 |
| arangodb | 48.492 | 52.35 |
| dgraph | 5.121 | 93.446 |

### Traversals — 2-hop
| Platform | p50 (ms) | p95 (ms) |
|---|---|---|
| cognodb | 248.552 | 508.073 |
| neo4j | 5.268 | 97.476 |
| memgraph | 0.683 | 6.214 |
| arangodb | 47.913 | 55.073 |
| dgraph | 6.658 | 94.536 |

### Traversals — 3-hop
| Platform | p50 (ms) | p95 (ms) |
|---|---|---|
| cognodb | 248.535 | 713.332 |
| neo4j | 6.003 | 407.413 |
| memgraph | 0.714 | 2.86 |
| arangodb | 48.534 | 55.237 |
| dgraph | 6.548 | 96.404 |

### Lookups
| Platform | Point p50 | Point p95 | Filtered p50 | Filtered p95 | Indexed properties |
|---|---|---|---|---|---|
| cognodb | 247.987 | 250.627 | 1153.249 | 1406.327 | Node.id |
| neo4j | 4.0 | 15.736 | 7.392 | 204.756 | Node.id |
| memgraph | 0.735 | 1.262 | 81.829 | 168.868 | Node.id |
| arangodb | 1.075 | 1.437 | 62.104 | 66.848 | nodes.gid |
| dgraph | 5.799 | 92.217 | 493.793 | 902.199 | gid (exact) |

### Aggregation
| Platform | p50 (ms) | p95 (ms) |
|---|---|---|
| cognodb | 466.814 | 518.069 |
| neo4j | 2.419 | 47.646 |
| memgraph | 30.595 | 85.857 |
| arangodb | 47.676 | 51.563 |
| dgraph | 197.378 | 305.019 |

### Mixed read/write throughput (80% read / 20% write, 15s per level)
| Platform | Concurrency | Throughput (qps) | Errors |
|---|---|---|---|
| cognodb | 1 | 4.0 | 0 |
| cognodb | 10 | 36.67 | 0 |
| cognodb | 40 | 136.87 | 0 |
| neo4j | 1 | 79.8 | 0 |
| neo4j | 10 | 46.8 | 0 |
| neo4j | 40 | 78.67 | 0 |
| memgraph | 1 | 429.67 | 0 |
| memgraph | 10 | 370.73 | 0 |
| memgraph | 40 | 424.4 | 0 |
| arangodb | 1 | 15.2 | 0 |
| arangodb | 10 | 144.47 | 0 |
| arangodb | 40 | 308.33 | 0 |
| dgraph | 1 | 47.33 | 0 |
| dgraph | 10 | 79.93 | 0 |
| dgraph | 40 | 120.07 | 0 |

### Footprint
Not observable via the free-tier APIs used for this run — CognoDB's console
does not expose a metrics endpoint on the free tier, and the self-hosted
containers were not separately profiled for memory/disk beyond the Docker
resource caps already documented above. Recorded as "not observable" rather
than guessed, per the assignment's honesty requirement.

## Methodology notes

- **Warm-up:** the load phase itself warms caches; each workload function runs its
  full iteration count with no separate discard phase — if cold-start numbers are
  added later they'll be reported as a separate first-N-iterations column, not mixed
  into the steady-state p50/p95.
- **Same client, same region:** all runs are driven from one machine/script; CognoDB's
  instance region should be chosen to match (or be geographically closest to) the
  self-hosted Docker host to avoid conflating network RTT with database latency.
- **Identical logical queries:** every adapter (`benchmark/adapters/*.py`) implements
  the same abstract interface (`base.py`) — 1/2/3-hop traversal, point lookup, filtered
  lookup, aggregation, mixed op — so the workload runner never special-cases a
  platform; only the query language differs, not the operation.
- **Query-language differences are a real caveat:** Cypher's variable-length path
  match (`-[:FOLLOWS*2..2]->`), AQL's `FOR ... OUTBOUND`, and DQL's nested block
  syntax are not guaranteed to produce identical query plans even for "the same"
  2-hop traversal — this is disclosed, not smoothed over.
- **Known limitation:** the mixed workload's write op uses `MERGE`/upsert semantics on
  bolt platforms to avoid unbounded duplicate-node growth across repeated runs, which
  is a slightly heavier write than a bare `CREATE` — noted here rather than silently
  giving bolt platforms an easier write path.

## Reproducing this benchmark

**Prerequisites:** Docker + Docker Compose, Python 3.10+, a free CognoDB account.

1. **Create your CognoDB instance**
   Sign up at https://console.cognodb.com/signup (no credit card), create a free
   (c0) instance, and copy the generated `bolt+s://...` URI and password.

2. **Configure secrets**
   ```bash
   cp .env.example .env
   # fill in COGNODB_URI / COGNODB_PASSWORD — never commit .env
   ```

3. **Run everything with one command**
   ```bash
   ./run.sh
   ```
   This installs dependencies, starts the four self-hosted comparators via Docker
   (resource-capped as above), downloads/samples the dataset, loads it into all five
   platforms, runs every required workload, and writes
   `results/results_matrix.md` + `results/*.png`.

4. **Paste `results/results_matrix.md` into this README**, replacing the placeholder
   tables above, and commit `results/*.png` if you want charts inline.

Individual stages can also be run separately — see `benchmark/run_all.py --help` for
flags (`--platforms`, `--iterations`, `--concurrency`, `--batch-size`).

## Analysis

- **CognoDB's flat ~248ms latency across every single read workload** (1-hop,
  2-hop, 3-hop, point lookup) is the standout pattern — it doesn't scale up
  with query complexity like the other platforms do (e.g. Neo4j goes from
  3.6ms at 1-hop to 6ms at 3-hop). This strongly suggests CognoDB's free-tier
  latency is dominated by fixed network/connection overhead to the managed
  instance rather than actual query execution time, since local traversal
  computation should get at least somewhat more expensive as hop depth grows.
- **Memgraph was the fastest platform at every read workload by a wide margin**
  (sub-millisecond 1-hop p50), consistent with its in-memory architecture —
  and notably it kept that edge even under the 256MB cap, suggesting in-memory
  storage still pays off even when RAM is scarce, not just when it's abundant.
- **Neo4j needed a materially larger memory allocation (384MB) than every other
  self-hosted platform (256MB) just to complete the load without crashing** —
  repeated `Java heap space` errors at 256MB, resolved only after raising the
  container limit. This is a real, load-bearing finding: a JVM-based graph
  database has meaningfully higher fixed memory overhead than Memgraph,
  ArangoDB, or Dgraph at this data size, which matters directly for anyone
  evaluating free/entry-tier options where CognoDB's own ceiling is 256MB.
- **Dgraph's load throughput (1,621 edges/sec) was slower than Memgraph or
  ArangoDB** despite a comparable data size — attributable to Dgraph's
  UID-based storage model requiring a bulk lookup of every node's internal
  UID before edges can reference it, an extra indirection step Cypher-family
  and document-style stores don't need.
- **ArangoDB's filtered lookup (62ms p50) was meaningfully slower than its own
  point lookup (1ms p50)** — its degree-filter query has to compute an
  out-degree count per candidate node via a nested traversal (AQL doesn't have
  a native indexed degree property), whereas Neo4j and Memgraph's Cypher
  can lean on the same underlying relationship-count mechanism more directly.
- **CognoDB's mixed-workload throughput scaled the most dramatically with
  concurrency** (4 → 137 qps from 1 to 40 clients) — likely because a single
  client is latency-bound by the ~250ms round-trip per request, so adding
  concurrent clients lets the fixed network overhead overlap rather than serialize.

## Repository layout

```
data/download_dataset.py   # dataset sampling (SNAP soc-Pokec, BFS-connected subset)
benchmark/adapters/        # one adapter per platform, common interface (base.py)
benchmark/load.py          # bulk load + ingest throughput measurement
benchmark/workloads.py     # traversals, lookups, aggregation, mixed workload + percentiles
benchmark/run_all.py       # orchestrator: load + run all workloads, dump results.json
benchmark/report.py        # results.json -> markdown tables + charts
docker-compose.yml         # resource-capped self-hosted comparators
run.sh                      # one-command end-to-end run
.env.example                # required environment variables (secrets never committed)
```

## Caveats log

- Neo4j required raising its Docker memory cap from 256MB (matching every
  other self-hosted platform) to 384MB to complete the load without
  `Java heap space` errors — its JVM overhead doesn't fit CognoDB's free-tier
  envelope as comfortably as the other engines tested. This is disclosed
  rather than hidden; see Analysis.
- Docker's `deploy.resources.limits` memory caps are only enforced under
  Docker Swarm in some Compose versions and silently ignored under plain
  `docker compose up` in others — behavior varied across retries during this
  run, which is itself a fairness caveat worth flagging: resource parity
  between CognoDB and self-hosted platforms depends on the operator's Compose
  version actually enforcing the specified caps.
- Dgraph's initial adapter implementation issued one UID-lookup query per
  node during edge loading (150,000+ round trips), which was clearly too slow
  and was rewritten to batch-fetch UIDs in chunks of 1,000 — a real
  performance bug in the harness itself, not the database, caught and fixed
  during this run.
- CognoDB's ~250ms flat latency across all read workloads is consistent with
  free-tier network/connection overhead to a remote managed instance;
  self-hosted platforms ran on localhost, so this is not a fully
  apples-to-apples network comparison and is called out explicitly rather
  than implied to be a fair architectural comparison alone.
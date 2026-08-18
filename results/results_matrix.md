## Data loading
| Platform | Nodes | Edges | Nodes/sec | Edges/sec | Total load time (s) |
|---|---|---|---|---|---|
| cognodb | 80146 | 150000 | 746.8 | 686.5 | 325.8 |
| neo4j | 80146 | 150000 | 1674.0 | 2564.8 | 106.4 |
| memgraph | 80146 | 150000 | 45908.1 | 14162.1 | 12.3 |
| arangodb | 80146 | 150000 | 7217.7 | 13406.9 | 22.3 |
| dgraph | 80146 | 150000 | 1466.1 | 1621.8 | 147.2 |

## Traversal latency — 1hop
| Platform | p50 (ms) | p95 (ms) |
|---|---|---|
| cognodb | 248.902 | 251.431 |
| neo4j | 3.608 | 57.087 |
| memgraph | 0.658 | 2.351 |
| arangodb | 48.492 | 52.35 |
| dgraph | 5.121 | 93.446 |

## Traversal latency — 2hop
| Platform | p50 (ms) | p95 (ms) |
|---|---|---|
| cognodb | 248.552 | 508.073 |
| neo4j | 5.268 | 97.476 |
| memgraph | 0.683 | 6.214 |
| arangodb | 47.913 | 55.073 |
| dgraph | 6.658 | 94.536 |

## Traversal latency — 3hop
| Platform | p50 (ms) | p95 (ms) |
|---|---|---|
| cognodb | 248.535 | 713.332 |
| neo4j | 6.003 | 407.413 |
| memgraph | 0.714 | 2.86 |
| arangodb | 48.534 | 55.237 |
| dgraph | 6.548 | 96.404 |

## Lookups
| Platform | Point p50 | Point p95 | Filtered p50 | Filtered p95 | Indexed properties |
|---|---|---|---|---|---|
| cognodb | 247.987 | 250.627 | 1153.249 | 1406.327 | Node.id |
| neo4j | 4.0 | 15.736 | 7.392 | 204.756 | Node.id |
| memgraph | 0.735 | 1.262 | 81.829 | 168.868 | Node.id |
| arangodb | 1.075 | 1.437 | 62.104 | 66.848 | nodes.gid |
| dgraph | 5.799 | 92.217 | 493.793 | 902.199 | gid (exact) |

## Aggregation
| Platform | p50 (ms) | p95 (ms) |
|---|---|---|
| cognodb | 466.814 | 518.069 |
| neo4j | 2.419 | 47.646 |
| memgraph | 30.595 | 85.857 |
| arangodb | 47.676 | 51.563 |
| dgraph | 197.378 | 305.019 |

## Mixed read/write throughput
| Platform | Concurrency | Write ratio | Throughput (qps) | Errors |
|---|---|---|---|---|
| cognodb | 1 | 0.2 | 4.0 | 0 |
| cognodb | 10 | 0.2 | 36.67 | 0 |
| cognodb | 40 | 0.2 | 136.87 | 0 |
| neo4j | 1 | 0.2 | 79.8 | 0 |
| neo4j | 10 | 0.2 | 46.8 | 0 |
| neo4j | 40 | 0.2 | 78.67 | 0 |
| memgraph | 1 | 0.2 | 429.67 | 0 |
| memgraph | 10 | 0.2 | 370.73 | 0 |
| memgraph | 40 | 0.2 | 424.4 | 0 |
| arangodb | 1 | 0.2 | 15.2 | 0 |
| arangodb | 10 | 0.2 | 144.47 | 0 |
| arangodb | 40 | 0.2 | 308.33 | 0 |
| dgraph | 1 | 0.2 | 47.33 | 0 |
| dgraph | 10 | 0.2 | 79.93 | 0 |
| dgraph | 40 | 0.2 | 120.07 | 0 |

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "1/5 Installing dependencies..."
pip install -q -r requirements.txt --break-system-packages 2>/dev/null || pip install -q -r requirements.txt

echo "2/5 Starting self-hosted comparators (neo4j, memgraph, arangodb, dgraph)..."
docker compose up -d
echo "    waiting 25s for databases to come up..."
sleep 25

echo "3/5 Downloading + sampling dataset (~150k relationships)..."
python data/download_dataset.py --target-edges 150000

echo "4/5 Running benchmark suite against every platform in .env..."
python -m benchmark.run_all --iterations 100 --concurrency 1 10 40

echo "5/5 Generating README result tables + charts..."
python -m benchmark.report

echo "Done. See results/results_matrix.md and results/*.png"

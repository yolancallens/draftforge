#!/usr/bin/env bash
set -euo pipefail
# Verify zero licensed GRID data files or derived caches are tracked in git
LEAKS=$(git ls-files | grep -Ei '\.(zst|jsonl|parquet|sqlite|sqlite3|db|duckdb)$|stl-hackathon-2026-grid-starter|grid-starter|^\.cache/|^meta/|series\.csv$' || true)
if [ -n "$LEAKS" ]; then
  echo "ERROR: Prohibited GRID data files detected in git index:"
  echo "$LEAKS"
  exit 1
fi
echo "OK: Zero GRID data files or derived caches tracked in git."

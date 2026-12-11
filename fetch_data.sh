#!/usr/bin/env bash
# fetch_data.sh: downloads the WBM initial (unrelaxed) structures and the Materials Project computed
# structure entries (the reference set of the convex hull, about 1-2 GB) through the
# matbench-discovery package, which caches them under ~/.cache/matbench-discovery and checks them.
# budget_rules/ and the result records do not need these files; a full (non-mocked) run of
# research/results/MT29/mt29_hull_recompute_validation.py needs the structure entries.
# Re-running skips files that are already present. Check the DataFiles names of the installed
# matbench-discovery version with
#   python -c "from matbench_discovery.data import DataFiles; print([d.name for d in DataFiles])"
set -euo pipefail

echo "=== fetch_data.sh: WBM initial structures and MP reference entries ==="

python3 - <<'PY'
import sys
try:
    from matbench_discovery.data import DataFiles
except ImportError:
    sys.exit("ERROR: matbench-discovery is not installed (pip install matbench-discovery).")

# Each .path access downloads the file if it is missing and checks it.
print("Fetching WBM initial (unrelaxed) structures ...")
p1 = DataFiles.wbm_initial_structures.path
print(f"  -> {p1}")

print("Fetching MP computed structure entries (hull reference set) ...")
p2 = DataFiles.mp_computed_structure_entries.path
print(f"  -> {p2}")

print("OK. Pass the structure-entry path to mt29_hull_recompute_validation.py --mp-entries "
      "(or export MT_MP_ENTRIES).")
PY

echo "=== fetch_data.sh done ==="
echo "The WBM summary (2023-12-13-wbm-summary.csv.gz) is listed in DATA_MANIFEST.md and is read from"
echo "\$MT_DATA_ROOT (default ~/mt_stage0/data); this script does not fetch it."

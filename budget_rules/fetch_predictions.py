"""Download the Matbench Discovery files used by the budget-rule analysis and convert them.

Usage:
    python fetch_predictions.py --data-root ~/mbd [--only reference|roster|wbm]

Files are taken from the public Matbench Discovery Figshare records by file id (WBM summary:
article 22715158; predictions: article 28187990), checked against the published MD5, converted to
two columns (material_id, e_form_pred) with rows that lack a prediction removed, and checked
against the SHA-256 of the files that were analysed.  The CHGNet and Orb reference files and the
32 roster files are rebuilt byte for byte.  The M3GNet and MACE reference files come from an
earlier Matbench Discovery release that differs from the current Figshare files; place those
copies in mt_uip/ and the script confirms their SHA-256.  The layout under --data-root is the
one run_analysis.py expects:

    mt_stage0/data/2023-12-13-wbm-summary.csv.gz
    mt_uip/{chgnet,m3gnet,mace,orb}_pred.csv
    mt_uip_roster25/<record>_pred.csv          (the 32 records of roster.json)

File ids and digests: prediction_sources.json (WBM summary and reference models) and
../results_expansion_2026-07-13/ROSTER25_DATA_MANIFEST.json (roster).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
MANIFEST = HERE.parent / "results_expansion_2026-07-13" / "ROSTER25_DATA_MANIFEST.json"
SOURCES = HERE / "prediction_sources.json"
URL = "https://ndownloader.figshare.com/files/{}"


def digest(path: Path, algo: str) -> str:
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, algo).hexdigest()


def download(file_id: int, md5: str, target: Path) -> None:
    if target.exists() and digest(target, "md5") == md5:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL.format(file_id), headers={"User-Agent": "budget-rules-fetch"})
    with urllib.request.urlopen(req, timeout=600) as r, target.open("wb") as fh:
        while chunk := r.read(1 << 20):
            fh.write(chunk)
    got = digest(target, "md5")
    if got != md5:
        raise SystemExit(f"MD5 mismatch for Figshare file {file_id}: {got} != {md5}")


def convert(raw: Path, column: str, out: Path, sha256: str, wbm_order: list[str] | None = None) -> bool:
    """Two-column prediction table; reference tables keep WBM row order and CRLF line endings."""
    frame = pd.read_csv(raw).loc[:, ["material_id", column]].rename(columns={column: "e_form_pred"}).dropna()
    terminator = "\n"
    if wbm_order is not None:
        rank = {m: i for i, m in enumerate(wbm_order)}
        frame = frame.assign(k=frame["material_id"].map(rank)).sort_values("k", kind="stable").drop(columns="k")
        frame["e_form_pred"] = frame["e_form_pred"] + 0.0           # -0.0 is written as 0.0
        terminator = "\r\n"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(frame.to_csv(index=False, lineterminator=terminator).encode())
    ok = digest(out, "sha256") == sha256
    print(f"{out.name:28s} {'matches' if ok else 'DIFFERS from'} the analysed file")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", type=Path, required=True)
    ap.add_argument("--only", choices=("reference", "roster", "wbm"))
    a = ap.parse_args()
    root = a.data_root.expanduser()
    sources = json.loads(SOURCES.read_text())
    ok = True
    wbm_path = root / "mt_stage0/data/2023-12-13-wbm-summary.csv.gz"
    if a.only in (None, "wbm"):
        w = sources["wbm_summary"]
        download(w["figshare_file"], w["md5"], wbm_path)
        same = digest(wbm_path, "sha256") == w["sha256"]
        print(f"{wbm_path.name:28s} {'matches' if same else 'DIFFERS from'} the analysed file")
        ok &= same
    if a.only in (None, "reference"):
        order = pd.read_csv(wbm_path, usecols=["material_id"])["material_id"].tolist()
        for name, s in sources["reference"].items():
            out = root / "mt_uip" / f"{name}_pred.csv"
            if s["figshare_file"] is None:
                present = out.exists() and digest(out, "sha256") == s["sha256"]
                print(f"{out.name:28s} {'present' if present else 'MISSING'}: {s['note']}")
                ok &= present
                continue
            raw = root / "mt_uip/_raw" / f"{name}.csv.gz"
            download(s["figshare_file"], s["md5"], raw)
            ok &= convert(raw, s["column"], out, s["sha256"], order)
    if a.only in (None, "roster"):
        manifest = json.loads(MANIFEST.read_text())["models"]
        roster = json.loads((HERE / "roster.json").read_text())
        for name in roster["MP_arm"]["models"] + roster["OMat_arm"]["models"]:
            m = manifest[name]
            raw = root / "mt_uip_roster25/_raw" / f"{name}.csv.gz"
            download(m["figshare_id"], m["supplied_md5"], raw)
            ok &= convert(raw, m["pred_col"], root / "mt_uip_roster25" / f"{name}_pred.csv", m["out_sha256"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

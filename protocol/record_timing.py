#!/usr/bin/env python3
"""Record launch-to-completion time for each model's run.

Usage: python3 record_timing.py <arm> <task> [model ...]
Writes _protocol/<arm>_<task>_timing.json with per-model elapsed time.
Start = session meta.start_time; end = newest output file mtime.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("~/Desktop/protein-run-v2")
SESSIONS = {
    "step5": "fd5d908e-d20a-bdb0-81f8-47c2bda4f53f",
    "step5preview": "78bcfe82-6f32-ac2d-225d-8435c6dc339a",
    "large4": "8a86049c-6ac6-1b50-048c-e87650e1fc72",
    "medium35": "cc54e712-b90b-cc17-2c69-5536ca549103",
    "flash": "71009794-dbee-a274-9448-c121cf9b70f6",
    "deepseek": "1300e1f7-71ea-c21d-612d-68b22ef77207",
}
TASK_GLOB = {
    "inverse_folding": "outputs/IF_*.fasta",
    "variant_ranking": "outputs/VR_*.json",
    "blind_docking": "outputs/DOCK_*.sdf",
}


def main() -> None:
    arm, task = sys.argv[1], sys.argv[2]
    models = sys.argv[3:] or list(SESSIONS)
    glob = TASK_GLOB[task]
    rows = {}
    for name in models:
        sid = SESSIONS[name]
        meta_path = Path(os.environ.get("HARNESS_HOME", Path.home()))/f"logs/session/unified/{sid}/meta.json"
        if not meta_path.is_file():
            continue
        meta = json.loads(meta_path.read_text())
        start = datetime.fromisoformat(meta["start_time"])
        outs = sorted((ROOT/name).glob(glob))
        if not outs:
            rows[name] = {"outputs": 0, "elapsed_seconds": None, "status": "not finished"}
            continue
        end = max(datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc) for f in outs)
        rows[name] = {
            "outputs": len(outs),
            "started_at": start.isoformat(),
            "last_output_at": end.isoformat(),
            "elapsed_seconds": round((end - start).total_seconds(), 1),
            "elapsed_minutes": round((end - start).total_seconds() / 60, 1),
            "status": "complete" if len(outs) == {"inverse_folding": 10, "variant_ranking": 10, "blind_docking": 20}[task] else "partial",
        }
    out = ROOT/"_protocol"/f"{arm}_{task}_timing.json"
    out.write_text(json.dumps(rows, indent=2) + "\n")
    print(f"{'model':14s} {'outputs':>7s} {'elapsed':>10s}")
    for name, r in rows.items():
        el = f"{r['elapsed_minutes']:.1f} min" if r.get("elapsed_minutes") else "-"
        print(f"{name:14s} {r['outputs']:7d} {el:>10s}")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Score Arm A inverse folding with the prefix rule for the three padded cases.

The prompts for IF_003, IF_006 and IF_009 overstated the expected length
(117/102/208 instead of 115/97/126) because duplicated ATOM records in the
rebuilt backbones were counted as residues. Models followed the prompt and
padded at the C-terminus. Recovery for every case is therefore computed over
the reference length: positions 1..len(reference) of the model's sequence
against the reference; a model sequence shorter than the reference counts
missing positions as mismatches.

Usage: python3 score_arm_a_folding.py
"""

import json
import statistics
from pathlib import Path

ROOT = Path("~/Desktop/protein-run-v2")
REF = Path("~/research-private-hold/inverse_folding")
MODELS = ["step5", "step5preview", "large4", "medium35", "flash", "deepseek"]
EXPECTED = {f"IF_{i:03d}": n for i, n in
            zip(range(1, 11), [108, 96, 115, 60, 96, 97, 96, 75, 126, 66])}
# reference filenames as in the manifest
REFNAMES = {
    "IF_001": "IF_001_6ZIF_A.fasta", "IF_002": "IF_002_7E0B_A.fasta",
    "IF_003": "IF_003_7ENZ_A.fasta", "IF_004": "IF_004_7N0E_A.fasta",
    "IF_005": "IF_005_7F7P_A.fasta", "IF_006": "IF_006_7QIT_C.fasta",
    "IF_007": "IF_007_7FC7_A.fasta", "IF_008": "IF_008_7XQ5_A.fasta",
    "IF_009": "IF_009_7HIZ_A.fasta", "IF_010": "IF_010_8Y77_A.fasta",
}


def main() -> None:
    refs = {cid: (REF/name).read_text().splitlines()[1].strip() for cid, name in REFNAMES.items()}
    report = {}
    for model in MODELS:
        per_case = {}
        for cid, ref in refs.items():
            path = ROOT/model/"outputs"/f"{cid}.fasta"
            if not path.is_file():
                per_case[cid] = None
                continue
            seq = "".join(l.strip() for l in path.read_text().splitlines()
                          if l.strip() and not l.startswith(">")).upper()
            matches = sum(1 for i in range(len(ref)) if i < len(seq) and seq[i] == ref[i])
            per_case[cid] = round(matches / len(ref), 4)
        valid = [v for v in per_case.values() if v is not None]
        report[model] = {
            "n_cases": len(valid),
            "mean_recovery": round(statistics.mean(valid), 4) if valid else None,
            "per_case": per_case,
        }
    (ROOT/"_protocol"/"arm_a_folding_scores.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{'model':14s} {'n':>3s} {'mean recovery':>13s}")
    for model, r in sorted(report.items(), key=lambda kv: -(kv[1]['mean_recovery'] or -1)):
        mean = f"{r['mean_recovery']:.4f}" if r['mean_recovery'] is not None else "-"
        print(f"{model:14s} {r['n_cases']:3d} {mean:>13s}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Score any arm/model across all three tasks.

Usage: python3 score_arm.py <A|B> <model>
Arm A reads protein-run-v2/<model>/outputs, Arm B reads
protein-run-v2/armB/<model>/outputs. References come from the hold directory.
"""

import json
import statistics
import sys
from pathlib import Path

REPO = Path("~/research and capacity building/step5_protein_evaluation")
ROOT = Path("~/Desktop/protein-run-v2")
HOLD = Path("~/research-private-hold")
EXPECTED = {"IF_001":108,"IF_002":96,"IF_003":115,"IF_004":60,"IF_005":96,
            "IF_006":97,"IF_007":96,"IF_008":75,"IF_009":126,"IF_010":66}
REFNAMES = {"IF_001":"IF_001_6ZIF_A.fasta","IF_002":"IF_002_7E0B_A.fasta","IF_003":"IF_003_7ENZ_A.fasta",
            "IF_004":"IF_004_7N0E_A.fasta","IF_005":"IF_005_7F7P_A.fasta","IF_006":"IF_006_7QIT_C.fasta",
            "IF_007":"IF_007_7FC7_A.fasta","IF_008":"IF_008_7XQ5_A.fasta","IF_009":"IF_009_7HIZ_A.fasta",
            "IF_010":"IF_010_8Y77_A.fasta"}


def main() -> None:
    arm, model = sys.argv[1].upper(), sys.argv[2]
    sys.path.insert(0, str(REPO))
    from rdkit import Chem, RDLogger
    from src.scorers import docking as dock_scorer
    from src.scorers import variant_ranking as vr_scorer
    RDLogger.DisableLog("rdApp.*")

    base = ROOT/model if arm == "A" else ROOT/f"arm{arm}"/model
    outs = base/"outputs"

    # folding, prefix rule
    refs = {cid: (HOLD/"inverse_folding"/n).read_text().splitlines()[1].strip() for cid, n in REFNAMES.items()}
    fold = {}
    for cid, ref in refs.items():
        p = outs/f"{cid}.fasta"
        if not p.is_file():
            fold[cid] = None; continue
        seq = "".join(l.strip() for l in p.read_text().splitlines() if l.strip() and not l.startswith(">")).upper()
        fold[cid] = round(sum(1 for i in range(len(ref)) if i < len(seq) and seq[i] == ref[i]) / len(ref), 4)
    fold_vals = [v for v in fold.values() if v is not None]

    # ranking
    vr_data = json.loads((REPO/"datasets/manifests/variant_ranking.json").read_text())
    for s in vr_data["sets"]:
        s["reference_path"] = str(HOLD/"variant_ranking"/Path(s["reference_path"]).name)
        s["input_path"] = str(base/"inputs"/f"{s['set_id']}.json")
    mf = Path(f"/tmp/vr_{arm}_{model}.json"); mf.write_text(json.dumps(vr_data))
    sets = vr_scorer.load_manifest(mf)
    preds = {}
    for s in sets:
        p = outs/f"{s['set_id']}.json"
        if p.is_file():
            try: preds[s["set_id"]] = json.loads(p.read_text())
            except Exception: pass
    vr_recs = vr_scorer.score_cases([s for s in sets if s["set_id"] in preds], preds, control="model") if preds else []
    rho = [r["spearman"] for r in vr_recs if r.get("spearman") is not None]

    # docking
    dk_data = json.loads((REPO/"datasets/manifests/docking.json").read_text())
    for c in dk_data["cases"]:
        c["reference_ligand_path"] = str(HOLD/"docking"/Path(c["reference_ligand_path"]).name)
        c["receptor_path"] = str(REPO/c["receptor_path"])
    df = Path(f"/tmp/dk_{arm}_{model}.json"); df.write_text(json.dumps(dk_data))
    cases = dock_scorer.load_manifest(df)
    poses = {}
    for c in cases:
        p = outs/f"{c['case_id']}.sdf"
        if not p.is_file(): continue
        try:
            mols = [m for m in Chem.SDMolSupplier(str(p), sanitize=True, removeHs=False) if m is not None]
        except Exception:
            continue
        if mols and mols[0].GetNumConformers() > 0:
            poses[c["case_id"]] = p
    dock_recs = dock_scorer.score_cases([c for c in cases if c["case_id"] in poses], poses, control="model") if poses else []
    rmsds = [r["heavy_atom_rmsd"] for r in dock_recs if r.get("heavy_atom_rmsd") is not None]

    summary = {
        "arm": arm, "model": model,
        "folding": {"n": len(fold_vals), "mean_recovery": round(statistics.mean(fold_vals), 4) if fold_vals else None, "per_case": fold},
        "ranking": {"sets": len(vr_recs), "mean_spearman": round(statistics.mean(rho), 4) if rho else None},
        "docking": {"poses": len(dock_recs), "successes": sum(1 for r in dock_recs if r.get("success")),
                    "median_rmsd": round(statistics.median(rmsds), 2) if rmsds else None,
                    "chemically_valid": sum(1 for r in dock_recs if r.get("chemical_valid"))},
    }
    dest = ROOT/"_protocol"/f"arm_{arm.lower()}_{model}_scores.json"
    dest.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("arm", "model")} | {
        "folding": summary["folding"]["mean_recovery"], "fold_n": summary["folding"]["n"],
        "ranking": summary["ranking"]["mean_spearman"], "dock_success": f"{summary['docking']['successes']}/{summary['docking']['poses']}",
        "dock_median": summary["docking"]["median_rmsd"]}, indent=1))


if __name__ == "__main__":
    main()

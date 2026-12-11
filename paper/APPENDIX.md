# Appendix

Supplementary tables for the technical report. Generated from the score files in `results/`.

## A. Inverse-folding recovery per backbone

Rows are model / arm. Recovery is identity to the native reference over the reference length.

| Model / arm | IF_001 | IF_002 | IF_003 | IF_004 | IF_005 | IF_006 | IF_007 | IF_008 | IF_009 | IF_010 | mean |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Step 5 A | 0.07 | 0.10 | 0.10 | 0.08 | 0.14 | 0.04 | 0.05 | 0.07 | 0.06 | 0.09 | 0.081 |
| Step 5 B | 0.07 | 0.11 | 0.05 | 0.07 | 0.10 | 0.14 | 0.06 | 0.11 | 1.00 | 0.08 | 0.180 |
| Step 5 C | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 | 0.98 | 0.998 |
| Step 5 Preview A | 0.08 | 0.09 | 0.03 | 0.15 | 0.08 | 0.04 | 0.08 | 0.04 | 0.07 | 0.14 | 0.082 |
| Step 5 Preview B | 1.00 | 0.98 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 | 0.98 | 0.996 |
| Step 5 Preview C | 1.00 | 0.98 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 | 0.98 | 0.996 |
| Medium 3.5 A | 0.05 | 0.05 | 0.07 | 0.10 | 0.08 | 0.07 | 0.08 | 0.08 | 0.07 | 0.02 | 0.067 |
| Medium 3.5 B | 0.06 | 0.08 | 0.03 | 0.03 | 0.03 | 0.02 | 0.02 | 0.05 | 0.06 | 0.05 | 0.043 |
| Medium 3.5 C | 0.05 | 0.02 | 0.05 | 0.10 | 0.08 | 0.04 | 0.08 | 0.08 | 0.02 | 0.02 | 0.054 |
| GLM Flash A | 0.06 | 0.18 | 0.07 | 0.07 | 0.14 | 0.09 | 0.16 | 0.08 | 0.08 | 0.08 | 0.100 |
| GLM Flash B | 1.00 | 1.00 | 1.00 | 0.42 | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 | 1.00 | 0.941 |
| GLM Flash C | 0.06 | 0.18 | 0.14 | 0.07 | 0.14 | 0.13 | 0.16 | 0.08 | 0.10 | 0.08 | 0.113 |
| DeepSeek A | 0.10 | 0.18 | 0.16 | 0.08 | 0.15 | 0.12 | 0.15 | 0.05 | 0.13 | 0.14 | 0.126 |
| DeepSeek B | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 | 0.98 | 0.998 |
| DeepSeek C | 1.00 | 0.98 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 | 0.98 | 0.996 |

## B. Blind-docking heavy-atom RMSD per case (Arm A, closed book)

All values in Å; success is ≤ 2.0 Å. No closed-book pose succeeded on any case.
GLM Flash's closed-book poses were scored at aggregate level only (its per-case file was
empty), so its row is blank rather than zero.

| Model | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Step 5 | 12.4 | 30.3 | 15.9 | 21.9 | 31.1 | 46.6 | 23.3 | 33.1 | 28.6 | 9.1 | 34.9 | 45.3 | 28.2 | 20.6 | 29.2 | 34.8 | 19.3 | 50.3 | 36.8 | 14.5 |
| Step 5 Preview | 62.4 | 22.5 | 7.3 | 9.9 | 28.8 | 44.9 | 13.9 | 25.1 | 19.8 | 5.4 | 32.0 | 6.0 | 19.0 | 26.9 | 2.1 | 35.0 | 18.8 | 20.1 | 18.1 | 16.9 |
| Medium 3.5 | 45.3 | 20.1 | 10.3 | 14.7 | 13.6 | 28.4 | 10.5 | 8.8 | 16.7 | 16.0 | 24.1 | 24.3 | 27.4 | 19.3 | 9.4 | 9.3 | 16.2 | 32.4 | 18.8 | 11.2 |
| GLM Flash | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- |
| DeepSeek | 16.1 | 29.0 | 10.7 | 19.2 | 5.9 | 48.9 | 18.4 | 24.5 | 3.9 | 5.5 | 14.8 | 30.6 | 42.9 | 4.8 | 16.6 | 36.2 | 13.9 | 64.3 | 24.0 | 30.4 |

## C. Sessions and interventions

| Model | Arm A+C session / Arm B session |
|---|---|
| Step 5 | fd5d908e / 1ca3ce24 |
| Step 5 Preview | 78bcfe82 / d6de8388 |
| Medium 3.5 | cc54e712 / c864fb39 |
| GLM Flash | 71009794 / 632191dd |
| DeepSeek | 1300e1f7 / d17c4ab6 |

Nudge counts are logged in `results/nudges.json`. GLM Flash required roughly four
resumes per arm; other models zero to one.

## D. Mol-1 refold round 1, summary per model / arm

Best-sample RMSD to the target backbone, averaged over the jobs uploaded under that
label. Because of the payload assembly error (§11.4 of the report), 36 jobs carry
another arm's sequence; treat per-label attribution as indicative.

| Model | Arm | jobs | mean best RMSD (Å) |
|---|---|---|---|
| DeepSeek | A | 10 | 10.92 |
| DeepSeek | B | 2 | 7.41 |
| GLM Flash | A | 10 | 11.84 |
| GLM Flash | B | 2 | 12.90 |
| GLM Flash | C | 3 | 14.67 |
| Medium 3.5 | A | 10 | 12.95 |
| Medium 3.5 | B | 10 | 12.87 |
| Medium 3.5 | C | 4 | 16.85 |
| Step 5 | A | 10 | 9.95 |
| Step 5 | B | 9 | 9.19 |
| Step 5 Preview | A | 10 | 10.23 |
| Step 5 Preview | B | 3 | 7.61 |
| Step 5 Preview | C | 3 | 7.57 |

Overall: 0/86 within 2 Å; best single job 2.04 Å (armB_step5_IF_004, a 60-residue
three-helix bundle); mean Mol-1 pTM 0.431; correlation pTM vs refold error −0.40.

## E. Scoring pipeline (summary)

- **Folding.** Parse FASTA, strip non-standard residues, identity over the reference
 length (prefix rule), report per-case and mean.
- **Ranking.** Parse JSON id lists, validate the 50 ids against the input set, compute
 Spearman against measured ΔΔG, report per-set and mean.
- **Docking.** Read SDF, RDKit graph/stereo readback against the input SMILES, superimpose
 the receptor of the reference complex onto the input receptor (Kabsch on shared Cα),
 apply that transform to the ligand, compute heavy-atom RMSD, success ≤ 2.0 Å.
- **Controls.** Native structures superposed on stripped backbones: 0.000 Å. Every pose
 chemically valid in closed book, i.e. validity does not imply accuracy.
- **Refold.** Parse predicted CIF (Cα per residue), Kabsch to the target backbone,
 RMSD over the matched length, best of five samples per job.

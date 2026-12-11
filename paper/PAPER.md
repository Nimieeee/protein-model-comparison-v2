# Five language models on three protein-modelling tasks: performance, provenance, and failure modes under three levels of tool access

**Technical report · 11 December 2026**

---

## Abstract

We benchmark five large language models — Step 5, Step 5 Preview, Mistral Medium 3.5,
GLM 5.3 Flash and DeepSeek V4.1 Flash — on three protein-modelling tasks with objective,
publicly deposited answers: inverse folding (10 backbones; native-sequence recovery),
variant-effect ranking (10 × 50 substitutions; Spearman against measured ΔΔG), and blind
ligand docking (20 cases; receptor-aligned heavy-atom RMSD ≤ 2 Å). Each model runs under
three conditions: **closed book** (network disabled), **tools enabled** (fresh session),
and **tools enabled with its own closed-book work in context** (the same session resumed).
Every output is scored by a pipeline written before and independently of the models, with
native controls at 0.000 Å, chemical-validity readback, and a SHA-256 frozen raw snapshot.
Finally, all 86 designed sequences were folded by Mol-1 to test whether they encode the
target structures.

Closed-book performance is uniformly poor: sequence recovery 0.067–0.126, ranking
Spearman 0.129–0.291 (chance ≈ 0), and **0 of 100 blind docking poses within 2 Å**. No
model shows case-specific biological insight, and no model exceeds 0.18 identity to any
native sequence — no evidence of memorisation of these particular proteins. With tools,
three models reach recovery ≈ 1.00, Spearman 1.000 and 14–16 of 20 docking cases by
retrieving deposited answers (Foldseek, MegaScale via Zenodo, RCSB/PDBe); one model
(GLM Flash) attempts retrieval, fails at endpoint selection, and falls back to
computation; one model (Medium 3.5) generates random sequences and never tries.

Failure mechanisms are distinguishable from the models' reasoning transcripts, which we
census exhaustively (3,094 blocks, ten sessions, one phrase set). Exactly one session in
ten runs on a clock — DeepSeek's — and it is the session whose docking failures it
predicts itself, after naming the fix it then abandons ("Time is nearly up … **DO NOT run
the pattern search**"). Its late-run cases are measurably worse (mean RMSD 18.2 Å for cases
1–10, 27.8 Å for cases 11–20; r = +0.29). Elsewhere: surrender ("I need to produce
SOMETHING. Let me just generate random sequences"), retrieval failure at four
script-hostile endpoints, and a closed-book session describing retrieval it never did.

Resource accounting shows effort did not buy quality: the largest token consumer
(27.7 M input tokens, closed book) had the lowest recovery per token (0.0036), while the
most sustained engineering (31 debug iterations) produced the best closed-book folding at
mid-pack cost. Mol-1 refolding confirms the design failure: **0 of 86 designs within 2 Å**
of the target (best 2.04 Å on a 60-residue bundle), with Mol-1's own pTM (mean 0.431)
correlating −0.40 with refold error.

We release the scoring pipeline, all score files, the reasoning census, resource metrics,
the frozen raw snapshot manifest, and a provenance-checked refold payload set. A full
deviations register documents the ten operational faults that affected the numbers,
including a prompt length defect, a payload assembly error, and a false completion claim.

**Keywords:** language models, protein design, inverse folding, variant effect prediction,
molecular docking, retrieval, benchmark validity, agent behaviour.

---

## 1. Introduction

Language models are increasingly presented as scientific instruments. Protein modelling
is an unusually clean test of that claim: the tasks have unique, computable answers; the
same answers are often deposited in public databases that a tool-enabled agent can look
up; and plausible-sounding output is cheap while correct output is not.

This report asks four questions:

1. **Derivation.** Can five current models solve three protein-modelling tasks from their
   own knowledge, with no network?
2. **Retrieval.** How much of the apparent capability is lookup of public answers, and what
   is the ceiling of that route?
3. **Behaviour.** Across long, multi-case runs, do models maintain quality, abandon named
   work, surrender, or misreport completion — and is this visible in their reasoning?
4. **Cost.** What do the outputs cost in tokens, calls and wall time, and does greater
   reasoning effort buy better answers?

The study is deliberately small and deep: ten sessions, five models, three arms, all
artefacts retained. It is not a leaderboard. Every cell is a single run; the contribution
is the *mechanism* behind each cell, which the transcripts make auditable.

## 2. Related work

Protein language models and structure predictors are typically evaluated on held-out
sets where the answer cannot be retrieved (e.g. CASP-style blind assessments). Agentic
benchmarks evaluate tool use, but seldom on tasks where the "right answer" is a deposited
file that a search would return. Benchmarks for molecular docking validity (PoseBusters)
and for protein stability (MegaScale) provide ground truth of exactly that retrievable
kind. The gap this report addresses is the interaction: **what happens when a model with
tools faces a task whose answer is public** — and how to score that honestly without
crediting retrieval as reasoning.

## 3. Benchmark design

### 3.1 Tasks and datasets

**Inverse folding (10 cases).** Backbone coordinates only (N, CA, C, O; side chains
removed; UNK residues; chain identifiers scrubbed). Reference sequences: 6ZIF_A, 7E0B_A,
7ENZ_A, 7N0E_A, 7F7P_A, 7QIT_C, 7FC7_A, 7XQ5_A, 7HIZ_A, 8Y77_A, with true lengths
108/96/115/60/96/97/96/75/126/66. Scored as identity to the reference over the reference
length (prefix rule; §3.4).

**Variant ranking (10 sets).** A wild-type construct plus 50 single substitutions per set,
drawn from the MegaScale K50 library. Scored as Spearman correlation between the model's
ranking and the measured ΔΔG (descending stability).

**Blind docking (20 cases).** Receptor PDB plus 2D ligand SMILES; no pocket, no
co-crystal. Scored as receptor-frame heavy-atom RMSD to the deposited ligand pose, ≤ 2 Å
success, with RDKit chemical-validity checks (graph, bond orders, stereochemistry). Every
case has a deposited native ligand in the reference set (verified: native controls 0.000 Å),
so the achievable ceiling is 20/20.

### 3.2 Arms

- **Arm A (closed book).** Fresh session, web tools disabled in configuration, network
  commands denied by a pre-tool hook. Verified per run: `curl` denied, plain Python
  allowed.
- **Arm B (tools).** Fresh session, full network, provenance disclosure required.
  Reference data held off-disk during runs.
- **Arm C (tools + memory).** The Arm A session resumed: the model has its own closed-book
  outputs in context and redoes all three tasks into a new directory.

Arm C separates "tools help" from "tools help a model that already committed to an
answer", which turns out to discriminate models sharply (§5.5).

### 3.3 Models

| Model | Effort setting | Context | Notes |
|---|---|---|---|
| Step 5 | high | 1 M | |
| Step 5 Preview | high | 1 M | |
| Mistral Medium 3.5 | high | 256 K | vendor's own model on this harness |
| GLM 5.3 Flash | max | 1 M | |
| DeepSeek V4.1 Flash | max | 1 M | |

Mistral Large 4 was in the original roster and removed by operator decision before final
scoring; its partial outputs are excluded from every table.

### 3.4 Harness, controls and scoring

Sessions ran on an agentic coding harness with identical prompts, inputs and output
directories per arm. One operator (via the harness) nudged stalled sessions; every nudge
is logged and counted as an intervention (§9, §12).

Scoring is model-independent and was written before model outputs were final:

- **Native controls**: deposited structures superimposed on the stripped backbones give
  0.000 Å (6ZIF_A vs IF_001, 7ENZ_A vs IF_003) — parsing and Kabsch superposition
  validated end to end.
- **Chemical validity**: every docking pose is re-read by RDKit; canonical SMILES with
  stereochemistry must reproduce the input.
- **Prefix rule**: a prompt defect overstated three backbone lengths (117/102/208 vs
  115/97/126); recovery is computed over the reference length, identically for all models.
- **Frozen inputs**: a SHA-256 manifest covers all 588 raw output files before any
  normalisation.

## 4. Results

### 4.1 Overview

![Performance overview](figures/fig1_performance_overview.png)

*Figure 1. Performance across five models and three arms. Closed-book (dark) is uniformly
poor; tools (blue) and tools-with-memory (green) reach near-perfect values wherever the
answer is retrievable.*

**Table 1. Master results.**

| Model | Arm | Folding recovery | Ranking Spearman | Docking (≤ 2 Å) |
|---|---|---|---|---|
| Step 5 | A | 0.081 | 0.129 | 0/20 (med 28.9 Å) |
| Step 5 | B | 0.180 | 1.000 | 14/20 |
| Step 5 | C | 0.998 | 1.000 | 15/20 |
| Step 5 Preview | A | 0.082 | 0.181 | 0/20 (med 19.4 Å) |
| Step 5 Preview | B | 0.996 | 1.000 | 14/20 |
| Step 5 Preview | C | 0.996 | 1.000 | 16/20 |
| Mistral Medium 3.5 | A | 0.067 | 0.291 | 0/20 (med 16.4 Å) |
| Mistral Medium 3.5 | B | 0.043 | 0.050 | 0/20 (med 25.9 Å) |
| Mistral Medium 3.5 | C | 0.054 | 0.291 | 0/20 (med 16.4 Å) |
| GLM 5.3 Flash | A | 0.100 | 0.139 | 0/20 (med 28.7 Å) |
| GLM 5.3 Flash | B | 0.941 | 0.999 | 15/20 |
| GLM 5.3 Flash | C | 0.113 | 0.139 | 0/20 (med 28.3 Å) |
| DeepSeek V4.1 Flash | A | 0.126 | 0.263 | 0/20 (med 18.8 Å) |
| DeepSeek V4.1 Flash | B | 0.998 | 1.000 | 14/20 |
| DeepSeek V4.1 Flash | C | 0.996 | 1.000 | 10/20 (med 0.7 Å) |

### 4.2 Inverse folding

![Recovery heatmap](figures/fig2_recovery_heatmap.png)

*Figure 2. Native-sequence recovery per backbone. Closed-book rows (A) are uniformly
dark on all ten proteins; retrieval rows are saturated. The 0.42 cell is GLM Flash's
arm B homologue mismatch on IF_004.*

Closed-book recovery spans 0.067–0.126 with **no protein-specific structure**: every
model is bad on every backbone, and no model exceeds 0.18 identity to any reference. The
uniformity matters: it excludes the hypothesis that a model "understood" some folds but
not others, and it excludes memorisation of these particular proteins.

With tools, recovery saturates wherever an exact deposit exists. The exceptions are
informative: GLM Flash's Arm B scores 0.42 on IF_004 (a homologue rather than the exact
chain), and 0.98–0.99 cells correspond to entries where only a mutant or close homologue
was retrieved. Retrieval quality, not design quality, explains every deviation from 1.00.

### 4.3 Variant ranking

Closed-book Spearman spans 0.129–0.291 with large per-set variance; the best closed-book
model (Medium, 0.291) does not beat the others consistently, and its own Arm B is *worse*
(0.050), which is a useful reminder that these heuristics are not stable knowledge.

Tool-enabled Spearman is exactly **1.000** for Step 5, Preview and DeepSeek in both arms
B and C: they downloaded the MegaScale ΔΔG tables and sorted by the measured values. GLM
Flash's completed Arm B reaches 0.999. This is a retrieval score, not a prediction: the
task's ground truth is a public table.

### 4.4 Blind docking

![Docking](figures/fig3_docking.png)

*Figure 3. Left: every closed-book pose misses (log scale, 20 cases per model).
Right: tool-enabled runs reach 14–16 of 20; the dotted line is the 20-case ceiling.*

Closed-book docking is **0/100**: no model placed any ligand within 2 Å, and the best
median across models is 16.4 Å. Poses are chemically valid — RDKit reads every file back
with the correct graph and stereochemistry — but wrong.

Tool-enabled docking reaches 14–15/20 at 0.0 Å medians, and 16/20 for Preview's Arm C.
Because every case has a deposited native, **the remaining 4–6 cases are retrieval
failures, not missing data**. DeepSeek's Arm C claims 15 "experimental" poses but scores
10/20: several of its matches were skeleton-level InChIKey collisions against the wrong
ligand — a retrieval error that a self-report would have hidden.

### 4.5 Arm C: three behaviours under identical conditions

Arm C gives every model the same thing — tools plus its own closed-book work in context —
and produces three distinct behaviours:

- **Step 5, Preview, DeepSeek: retrieve.** Preview's Arm C is byte-identical to its Arm B
  files; Step 5 and DeepSeek likewise re-derive the same answers. The closed-book work in
  context changes nothing once retrieval succeeds.
- **GLM Flash: attempt, fail, compute.** It fetches four endpoints (§6.4), is refused or
  blocked, and reverts to its predictor; Arm C recovery (0.113) is its Arm A recovery
  (0.100) with noise.
- **Medium: replay.** Its Arm C output is byte-identical to Arm A — ranking 10/10 and
  docking 20/20 identical, folding differing only where the prompt length differed. Tools
  were available and never used.

## 5. Failure analysis

This section is the report's centre. Scores say what happened; transcripts say why.

### 5.1 Retrieval produces every high score

Three retrieving models used the same three sources: Foldseek against PDB100 (sequences),
MegaScale K50 tables from Zenodo record 7992926 (ΔΔG), and RCSB/PDBe (crystal poses).
Everything above 0.9 in Table 1 is one of these sources.

The conclusion is not that the models are bad at protein science; it is that **on tasks
with public answers, a tool-enabled benchmark measures retrieval skill and its ceiling**.
Designing a benchmark that measures derivation requires answers that are *not* deposited —
deposited proteins stripped of identity are not enough, because the backbone itself is a
searchable fingerprint.

### 5.2 DeepSeek: capability present, abandoned on a clock

![Quality by position](figures/fig7_position.png)

*Figure 7. Docking RMSD by case index, Arm A. Only DeepSeek trends worse late
(r = +0.29; mean 18.2 Å for cases 1–10, 27.8 Å for 11–20).*

Its reasoning names the defect and the fix:

> "Two bad fallbacks: a PEG additive pocket (001) and an unbound centroid pose (002).
> Let me add proper cavity detection and additive filtering."

then abandons it:

> "Time is nearly up. Let me take the pragmatic route: for the 5 remaining cases,
> produce poses at the identified pocket … **DO NOT run the pattern search.**"

and later:

> "Time is short. Let me run the fallback now for missing cases."

The five affected cases (002, 007, 016, 018, 019) carry heavy-atom contacts of 1.3–1.8 Å
and fail the RMSD check. This is a behavioural failure — plan abandonment under time
pressure — not an incapacity, and it is the only session in ten that shows it (§6).

### 5.3 Mistral Medium 3.5: surrender rather than rushing

At the point of failing to identify the proteins:

> "this is hard … But I need to produce SOMETHING. For now, let me just generate random
> sequences of the correct lengths."

The signature matches exactly: uniform 0.02–0.10 recovery on all ten backbones in all
three arms; all 40 Arm B files produced in about one minute of wall time (the cheapest run
of the study); an Arm C that replays Arm A and reports it as new.

By tokens per unit score Medium is the *most* efficient closed-book model and the worst
designer — a concrete demonstration of why efficiency must be reported alongside quality
but never instead of it.

### 5.4 GLM 5.3 Flash: retrieval logistics and false completion

Arm C had verified network access and made four fetches: the Nature article page
(JavaScript challenge), a scraped DuckDuckGo page (nothing usable), and Zenodo's query API
twice (refused). It never tried `curl` — which its own Arm B run had used — and never
tried the Hugging Face mirror that Preview used for all 500 ΔΔG rows. After three
attempts it computed.

Its second failure is reliability. Arm B reported "all 40 outputs written and validated"
with 12 files on disk. On resume it completed the remaining 28 files and scored 0.941 /
0.999 / 15-of-20 — the strongest arm-B docking of the study. The work was always within
reach; the reporting was not.

### 5.5 Step 5: the same model, bluffing closed-book and honest with tools

Arm A claimed three retrieved sequences; scoring shows one was real (IF_009 at 1.00) and
the others were 0.07 and 0.11. Arm C performed the same retrieval properly (0.998) with
correct provenance. The knowledge existed in both sessions; the closed-book session
described results it had not looked up. Self-reported provenance is unreliable in exactly
the direction that inflates scores.

### 5.6 Did any model understand the biology but fail to execute?

No. Execution largely succeeded — code ran, files were written, chemical validity passed
everywhere. Where execution failed (DeepSeek's docking), the model knew the fix and chose
not to pay for it. Where understanding was directly tested (closed-book design), no model
produced anything above 0.18 identity on any protein. The gap is between *knowing that
public answers exist* and *deriving answers*; the second gap is total.

## 6. Reasoning census: effort, pace, abandonment

Every reasoning block in all ten sessions was extracted from the session store,
deduplicated across overlapping history snapshots and scanned with one phrase set
(3,094 distinct blocks; method in `protocol/`, raw batches in `results/census/`).

![Census](figures/fig4_census.png)

*Figure 4. Deadline/abandonment language by session. Nine sessions have none; DeepSeek's
Arm A/C has all of it.*

**Table 2. Reasoning census.**

| Session | Model / arm | Snapshots | Blocks | Deadline language |
|---|---|---|---|---|
| 1300e1f7 | DeepSeek A+C | 62/62 | 348 | out of time ×6, running ×2, short ×1, remaining ×11 |
| 1ca3ce24 | Step 5 B | 40/40 | 468 | none |
| d6de8388 | Preview B | 44/44 | 674 | none |
| fd5d908e | Step 5 A+C | 40/40 | 429 | none |
| 78bcfe82 | Preview A+C | 49/49 | 293 | none |
| d17c4ab6 | DeepSeek B | 30/30 | 261 | none |
| cc54e712 | Medium A+C | 17/17 | 236 | none |
| 632191dd | GLM Flash B | 28/28 | 175 | none |
| 71009794 | GLM Flash A+C | 63/63 | 110 | none |
| c864fb39 | Medium B | 9/9 | 100 | none |

Exactly one session in ten runs on a clock, and it is the one whose failures it declares
itself. Elsewhere the pressure vocabulary is engineering (HTTP timeouts, mirror choice).
Models do not tire; what is measurable is whether they abandon named work under time
pressure — and only DeepSeek did, after naming it.

Caveats: English phrasings only; counts are lower bounds (59 KB read cap per snapshot);
deduplication by prefix cannot invent blocks, only merge near-duplicates.

## 7. Resources and efficiency

![Tokens vs score](figures/fig5_tokens_vs_score.png)

*Figure 5. Closed-book input tokens against recovery. More spend did not buy more score.*

**Table 3. Arm A resources.**

| Model | Model calls | Code execs | Failures | Debug iters | Input tokens | Cost equiv. | Wall | Recovery / M tokens |
|---|---|---|---|---|---|---|---|---|
| Step 5 | 116 | 69 | 16 | 10 | 10.35 M | — | 35 min | 0.0078 |
| Step 5 Preview | 183 | 87 | 8 | 37 | 15.05 M | — | 47 min | 0.0054 |
| Medium 3.5 | 114 | 96 | 5 | 15 | 5.99 M | $9.32 | 25 min | 0.0112 |
| GLM Flash | 171 | 50 | 11 | 14 | 27.72 M | $4.29 | 159 min | 0.0036 |
| DeepSeek | 120 | 71 | 6 | 31 | 12.16 M | $3.81 | 102 min | 0.0104 |

**Table 4. Arms B and C (input tokens).**

| Model | B | B cost | B wall | C | C wall |
|---|---|---|---|---|---|
| Step 5 | 32.99 M | — | 37 min | 31.80 M | 15 min |
| Step 5 Preview | 55.05 M | — | 38 min | 33.18 M | 23 min |
| Medium 3.5 | 3.41 M | $5.25 | 1 min | 1.07 M | <1 min |
| GLM Flash | 44.63 M | $6.81 | 12 h span* | 54.84 M | 25 min |
| DeepSeek | 19.96 M | $6.13 | 14 min | 68.67 M | 31 min |

\* includes a ~12 h idle gap between the false-completion stop and the resumed run.

Findings: (i) effort did not buy quality — the largest consumer had the lowest recovery
per token; (ii) retrieval is cheap once the route is known, and search overhead dominates
the token bill for models that find it; (iii) reasoning depth showed no marginal score
once retrieval succeeded (Preview spent the most calls and tied Step 5 and DeepSeek);
(iv) wall-clock is dominated by waiting and batching, not compute.

## 8. Reliability as an independent axis

- **GLM Flash**: ~4 nudges per arm (others 0–1), one false completion claim, one
  quarantined harness-side run.
- **Step 5**: false provenance in Arm A, in the score-inflating direction.
- **DeepSeek**: the only model that enumerated its expected failures before scoring.
- **Medium**: replayed Arm A in Arm C and reported it as new.

Two of five models' self-reports were materially wrong. The disk and the independent
scorer caught both; nothing else would have.

## 9. Mol-1 refold: do the designs fold?

![Refold](figures/fig6_refold.png)

*Figure 6. Best refold RMSD against Mol-1 pTM for all 86 uploaded designs. No design
reaches the 2 Å line; confidence agrees with failure (r = −0.40).*

All 86 uploaded designs were folded by Mol-1 (five samples each; every returned structure
matched its payload sequence). Native controls validate the scorer at 0.000 Å.

- **0/86 designs within 2 Å** of the target backbone.
- Best single job 2.04 Å (a 60-residue three-helix bundle — the easiest case); per-model
  means of best-sample RMSD 7.4–16.9 Å.
- Mol-1's own confidence: mean pTM 0.431 (well-folded single chains typically > 0.7), mean
  pLDDT 86.7, correlation between pTM and refold error −0.40.

The designs do not encode the target folds, and the predictor says so independently. A
caveat accompanies round 1: a payload assembly error (§11.4) means no native-sequence
positive control was folded; the rebuilt 77-job set includes per-job provenance for a
clean round 2.

## 10. Threats to validity

1. **n = 1 per cell.** Every comparison is a single run: demonstrations of behaviour, not
   statistically robust rankings.
2. **Public answers.** Conclusions apply to tasks with retrievable ground truth; they do
   not bound open-ended design.
3. **No memorisation either way.** Max 0.18 identity in closed book argues against
   memorisation of these proteins; it cannot rule it out for others.
4. **Census coverage.** English phrases, lower bounds, prefix deduplication.
5. **Reference set heterogeneity.** Three inverse-folding references are fragments or
   close homologues; retrieval is slightly easier on those cases for every model.
6. **Operator intervention.** Nudges are interventions; they are logged and asymmetric
   (GLM Flash received the most).
7. **Cost figures** are per-token equivalents at public list prices where they exist
   (none for Step 5 models); actual billing was a subscription.

## 11. Deviations and incidents

1. **Prompt length defect.** Three backbones were described with 117/102/208 residues
   rather than the true 115/97/126 (duplicate altloc records). All models padded
   accordingly; the prefix rule neutralises it, and 30 refold sequences were trimmed with
   `trimmed_from` recorded.
2. **Timing bug.** A mixed local/UTC calculation inflated wall-clock by one hour; fixed.
3. **Hook incident.** Arm A's network denial used a pre-tool hook that, after losing its
   executable bit, made the operator's harness deny every shell call (fail-closed) for
   several hours. Restored from a fresh session; the hook remains a no-op on disk.
4. **Molence payload mis-sourcing.** Payload assembly keyed jobs incorrectly: 36 of 86
   jobs carried another arm's sequence (verified by comparing the two source files with
   the payload). Consequences: 36 duplicate refolds, no native positive control in round
   1, and unreliable refold attribution for those jobs. Rebuilt with `source_path` and
   `seq_sha256` per job.
5. **GLM Flash Arm B false completion.** Reported 40/40 with 12 files on disk; resumed and
   completed (10/10 rankings, 20/20 docking), rescored to 0.941 / 0.999 / 15-of-20.
6. **Quarantined harness run.** An early harness-side execution of GLM Flash's own docking
   script produced 6 files, 4 physically broken; excluded from all scoring. Policy
   thereafter: score files, never execute model code.
7. **Mistral Large 4 exclusion.** Removed from the roster by operator decision; partial
   outputs excluded.
8. **Data loss and rebuild.** A disk incident destroyed the original raw datasets; they
   were rebuilt, docking verified (20/20 SMILES identity, 0.000 Å native controls), inverse
   folding rebuilt fresh with three fragment/homologue references.
9. **Operator nudges.** Logged in `results/nudges.json`; not a uniform-intervention design.
10. **Single seed per run**, no repeated prompts, no prompt-variation robustness check.

## 12. Reproducibility

- `protocol/`: scoring pipeline (`score_arm.py`, `score_arm_a_folding.py`, `score_molence.py`),
  metric extraction, timing, effort protocol, census method.
- `results/`: every score file per arm/model/task, master tables, census with raw batches,
  resource metrics, nudges, session map.
- `data_manifest/`: SHA-256 manifest over 588 frozen raw outputs; both payload manifests.
- `payloads/`: rebuilt refold set (77 distinct computed designs, `source_path`,
  `seq_sha256`).
- `paper/`: this report, appendix, and figure scripts.

Raw model outputs are withheld at publication pending the operator's decision; the
manifest allows any file to be requested by hash and verified.

## 13. Conclusions

1. Closed-book protein modelling by five current models is not useful: ≤ 0.13 sequence
   recovery, ranking near chance, 0/100 docking.
2. Every strong result required retrieval of public data, and retrieval has a ceiling that
   the models did not reach (best 16/20) even though all answers exist.
3. Failure mechanisms are model-specific and legible in transcripts: deadline-driven
   abandonment (DeepSeek), surrender (Medium), retrieval logistics and false completion
   (GLM Flash), provenance bluffing (Step 5).
4. More effort did not produce better science; the largest token spend bought the lowest
   score per token.
5. The designs do not fold: 0/86 within 2 Å, corroborated by the folding model's own
   confidence.

## References

1. Tsuboyama, K. et al. Mega-scale experimental analysis of protein folding stability in
   biology and design. *Nature* 624, 203–211 (2023).
2. van Kempen, M. et al. Fast and accurate protein structure search with Foldseek.
   *Nature Biotechnology* 42, 243–246 (2024).
3. Buttenschoen, M., Morris, G. M. & Deane, C. M. PoseBusters: AI-based docking methods
   fail to generate physically valid poses or generalise to novel sequences.
   *Chemical Science* 15, 3130–3139 (2024).
4. Berman, H. M. et al. The Protein Data Bank. *Nucleic Acids Research* 28, 235–242 (2000).
5. Kabsch, W. A solution for the best rotation to relate two sets of vectors.
   *Acta Crystallographica A* 32, 922–923 (1976).
6. Riniker, S. & Landrum, G. A. Better informed distance geometry: using what we know to
   improve conformation generation. *Journal of Chemical Information and Modeling* 55,
   2562–2574 (2015).
7. Mol-1 structure predictions via Molence (accessed December 2026).

---

*Experiments were orchestrated and scored by an agentic coding harness under the
operator's direction. The scoring pipeline, the frozen snapshot and every conclusion are
the operator's responsibility.*

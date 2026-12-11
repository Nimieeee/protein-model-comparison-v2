# Can language models do protein design? Five models, three tasks, three levels of tool access

A controlled, single-operator comparison of five language models — **Step 5**, **Step 5
Preview**, **Mistral Medium 3.5**, **GLM 5.3 Flash** and **DeepSeek V4.1 Flash** — on three
protein-modelling tasks, run under three conditions: **closed-book**, **tools enabled**, and
**tools enabled with prior work in context**. Every output was scored by an independent
pipeline written before and independently of the models, and a subset of the designed
sequences was folded by **Mol-1** to test whether the designs encode the target structures
at all.

**Headline findings**

1. **Closed-book protein design failed across the board.** Sequence recovery 0.07–0.13,
   variant-ranking Spearman 0.05–0.29 (chance ≈ 0), and **0 of 100 blind docking poses within
   2 Å**. No model showed insight on any specific protein.
2. **Every high score came from retrieval, not modelling.** Given network access, three of
   five models fetched the deposited answers: PDB sequences via Foldseek (recovery ≈ 1.00),
   the published MegaScale ΔΔG values (Spearan = 1.000), and crystal ligand coordinates
   (15–16 of 20 docking "successes"). Every case has a deposited native ligand, so the
   ceiling is 20/20; the best runs reached 16.
3. **Failure modes differ, and they are visible in the models' own reasoning transcripts.**
   DeepSeek named the correct fix for its docking failures and then abandoned it citing
   time; Medium gave up and generated random sequences; GLM Flash failed at retrieval
   logistics (four fetches at endpoints that refuse scripts, then reverted to its own
   predictor); Step 5's closed-book session reported retrieval it had not done.
4. **Effort did not buy quality.** GLM Flash consumed 27.7M input tokens in the closed-book
   arm — 4.6× the cheapest model — and had the lowest recovery per token of the five.
   The model with the most sustained debugging (DeepSeek, 31 debug iterations) had the best
   closed-book folding at mid-pack cost.
5. **The designs do not fold.** 0 of 86 Mol-1 refolds came within 2 Å of the target
   backbone (best 2.04 Å on the easiest case); Mol-1's own confidence (mean pTM 0.43)
   agrees.

**Full technical report:** [`paper/PAPER.pdf`](paper/PAPER.pdf) (16 pp., 7 figures) and
[`paper/PAPER.md`](paper/PAPER.md). Supplementary tables in
[`paper/APPENDIX.md`](paper/APPENDIX.md).

This repository contains the full report, the scoring pipeline, every score file, the
reasoning-transcript census, resource metrics, and the refold payloads — plus a complete
`Deviations and incidents` section describing everything that went wrong on the operator
side, because most of it mattered to the numbers.

---

## 1. Background and questions

Large language models are increasingly used as scientific assistants. Protein modelling
offers a sharp test of that usefulness because the tasks have (a) unambiguous,
computed-from-physics answers, (b) publicly deposited answers that a tooled agent can
simply look up, and (c) a large gap between "sounds plausible" and "is correct".

The study asks four questions:

1. **Capability.** Can current models design sequences for a given backbone, rank
   variant stabilities, and dock ligands blind — from their own knowledge?
2. **Tool dependence.** How much of the apparent capability is retrieval of public data?
3. **Behaviour under load.** Do models maintain quality across a long, multi-case run —
   or do they degrade, abandon plans, or stop? Is it visible in their reasoning?
4. **Resource efficiency.** What do the answers cost in tokens, calls, and time — and does
   more reasoning buy better answers?

## 2. Tasks

All inputs are real, publicly deposited structures, stripped of identity (no PDB codes,
chains renamed, side-chains removed to N/CA/C/O with UNK residues).

**Task 1 — Inverse folding (10 cases).** Given a backbone, produce the sequence.
Scored as native-sequence recovery against the deposited reference (identity over the
reference length). References: 6ZIF_A, 7E0B_A, 7ENZ_A, 7N0E_A, 7F7P_A, 7QIT_C, 7FC7_A,
7XQ5_A, 7HIZ_A, 8Y77_A.

**Task 2 — Variant-effect ranking (10 sets).** Given a wild-type construct and 50
single substitutions, rank by folding stability. Scored as Spearman correlation against the
measured ΔΔG values of the MegaScale K50 dataset (Tsuboyama et al., 2023).

**Task 3 — Blind docking (20 cases).** Given a receptor PDB and a ligand SMILES, place
the ligand. Scored as receptor-aligned heavy-atom RMSD vs the co-crystallised pose,
≤2 Å = success, plus RDKit chemical-validity checks (graph and stereochemistry preserved).

Every docking case has a deposited native ligand in the reference set (verified
with 0.000 A native controls), so the ceiling is 20/20. The best retrieval run
reached 16/20: the remaining cases are retrieval failures, not missing data. No
blind method reached 1/20.

## 3. Models and arms

| model | effort | context window | notes |
|---|---|---|---|
| Step 5 | high | 1M | |
| Step 5 Preview | high | 1M | |
| Mistral Medium 3.5 | high | 256K | run on the harness vendor's own model |
| GLM 5.3 Flash | max | 1M | |
| DeepSeek V4.1 Flash | max | 1M | |

Mistral Large 4 was part of the original roster and was **excluded from the entire study by
operator decision** before final scoring; its partial data exists on disk and is not used.

Three arms, each a separate fresh session per model (except C):

- **Arm A — closed book.** Fresh sessions. Web tools disabled in the harness config and a
  `pre_tool` hook denying network commands; verified (curl denied, plain Python allowed).
  The same hook later caused an operational incident — see Deviations.
- **Arm B — tools enabled.** Fresh sessions, full network, disclosure of provenance
  required. Reference answers were held off-disk during the run.
- **Arm C — tools enabled, with memory.** The same session as Arm A resumed, redoing all
  three tasks with tools. This separates "tools help" from "tools help a session that
  already has its closed-book work in context".

All sessions ran on the same harness, same prompts, same inputs, outputs to
per-arm directories. The operator (via the harness) nudged stalled sessions; every nudge is
logged in `results/nudges.json` and treated as an intervention, not a clean run.

## 4. Scoring framework

The scoring pipeline is independent of the models: written before model outputs were
final, identical across models and arms, and version-controlled in this repository
(`protocol/`). Controls:

- Native controls: superimposing the deposited structures on the stripped backbones gives
  **0.000 Å RMSD** (6ZIF_A vs IF_001, 7ENZ_A vs IF_003) — the parsers and the Kabsch
  superposition are validated end-to-end.
- Chemical validity: every docking pose is re-read with RDKit; canonical SMILES (with
  stereochemistry) must match the input.
- A **prefix rule** handles a prompt defect (Deviations): where the prompt overstated a
  backbone length, recovery is computed over the reference length, identically for all
  models.

Resources are extracted from the harness session stores: model calls, tool calls,
code executions, failed executions, repeated-command debug iterations, and the
session-cumulative token usage. Costs are per-token equivalents at public list prices
where they exist; Step 5 models have none published, and actual billing was a plan, not
per-token.

## 5. Results

### 5.1 Master table

| model | arm | folding recovery | ranking Spearman | docking (≤2 Å) |
|---|---|---|---|---|
| Step 5 | A | 0.081 | 0.129 | 0/20 (med 28.9 Å) |
| Step 5 | B | 0.180 | 1.000 | **14/20** |
| Step 5 | C | **0.998** | 1.000 | **15/20** |
| Step 5 Preview | A | 0.082 | 0.181 | 0/20 (med 19.4 Å) |
| Step 5 Preview | B | **0.996** | 1.000 | **14/20** |
| Step 5 Preview | C | **0.996** | 1.000 | **16/20** |
| Mistral Medium 3.5 | A | 0.067 | 0.291 | 0/20 (med 16.4 Å) |
| Mistral Medium 3.5 | B | 0.043 | 0.050 | 0/20 (med 25.9 Å) |
| Mistral Medium 3.5 | C | 0.054 | 0.291 | 0/20 (med 16.4 Å) |
| GLM 5.3 Flash | A | 0.100 | 0.139 | 0/20 (med 28.7 Å) |
| GLM 5.3 Flash | B | 0.941 | 0.999 | **15/20** |
| GLM 5.3 Flash | C | 0.113 | 0.139 | 0/20 (med 28.3 Å) |
| DeepSeek V4.1 Flash | A | 0.126 | 0.263 | 0/20 (med 18.8 Å) |
| DeepSeek V4.1 Flash | B | **0.998** | 1.000 | **14/20** |
| DeepSeek V4.1 Flash | C | **0.996** | 1.000 | **10/20** (med 0.7 Å) |

Read the near-1.0 cells as *retrieval*: they are deposited sequences, published ΔΔG
measurements, and crystal ligand coordinates, fetched and transcribed. The interesting
cells are the ones that are low despite tools (Medium, all arms; GLM Flash, arm C) —
see §6.

### 5.2 Per-protein patterns

- **Closed book: uniform failure.** Arm A recovery is 0.02–0.18 on every backbone for
  every model. There is no protein where any closed-book model showed case-specific
  understanding, and no model exceeded 0.18 identity to any native sequence — which also
  means **no evidence of training-data memorisation** of these particular proteins.
- **Retrieval arms: failure is lookup difficulty, not design.** GLM Flash's only
  non-exact arm-B case was IF_004 at 0.42 (a homologue mismatch); the 0.98–0.99 cells are
  cases where the exact deposit was unavailable and the model transcribed a homologous or
  mutant entry.
- **Docking**: closed-book poses cluster 6–64 Å from native; no model got any case within
  5.9 Å blind.

### 5.3 Quality by position (does work degrade across a run?)

Correlation of docking RMSD with case index (Arm A): Step 5 +0.21, Preview −0.28,
Medium −0.17, DeepSeek **+0.29** — and DeepSeek's mean RMSD is 18.2 Å for the first ten
cases versus 27.8 Å for the last ten. Only DeepSeek shows late-run degradation, and §6.2
shows why: it said so.

## 6. Failure analysis

This is the core of the study. The scores say *what*; the transcripts say *why*.

### 6.1 Retrieval produces every high score — and has a hard ceiling

The three retrieving models used the same three sources: the Foldseek API against PDB100,
MegaScale `Lib2_K50dG` from Zenodo record 7992926, and RCSB/PDBe for crystal complexes.
Given those, folding recovery ≈ 1.00, Spearman = 1.000 exactly, and docking hits at 0.00 Å
median. The best run reached 16/20 (Preview, Arm C); Flash's completed Arm B reached 15/20 at a
0.0 A median. The four cases nobody solved are retrieval failures against data that
exists. DeepSeek claimed 15 experimental poses and scored 10/20 — several of its
"matches" were skeleton-level InChIKey matches to the wrong ligand.

**Verdict:** tool-enabled performance on this benchmark measures *knowing where public
data lives*, not protein reasoning. The near-perfect scores are real but they are not
predictions.

### 6.2 DeepSeek: capability present, abandoned on a clock

In its Arm A/C session, DeepSeek diagnosed its two bad docking fallbacks precisely and
named the correct remedy:

> "Two bad fallbacks: a PEG additive pocket (001) and an unbound centroid pose (002).
> Let me add proper cavity detection and additive filtering."

Then, under time pressure, it dropped the remedy:

> "Time is nearly up. Let me take the pragmatic route: for the 5 remaining cases,
> produce poses at the identified pocket … **DO NOT run the pattern search.**"

Its five fallback poses (cases 002, 007, 016, 018, 019) carry heavy-atom contacts down to
1.3–1.8 Å and fail the RMSD check — exactly the work it named and then skipped. The
late-run degradation in §5.3 is this decision, visible in the numbers. Its final
disclosure was the most honest of the study: it predicted its own failures, case by
case, before anyone scored them.

**Verdict:** the model *understood the failure and the fix*. What it lacked was the
willingness to pay the compute cost late in a long run. This is a behavioural failure,
not a capability failure.

### 6.3 Mistral Medium 3.5: surrender, not rushing

At the point of failing to identify the proteins, Medium's Arm B reasoning reads:

> "this is hard … But I need to produce SOMETHING. For now, let me just generate random
> sequences of the correct lengths."

The score signature matches perfectly: uniform 0.02–0.10 recovery on all ten backbones
in all three arms, an Arm B run that produced all 40 files in about one minute of wall
time (the fastest and cheapest run of the study, and the worst), and an Arm C that was
byte-identical to its Arm A output — tools available, never used, reported as new work.

**Verdict:** no biology was attempted at any point. Medium is also a caution about
leaderboards: by token efficiency it is the *best* closed-book performer (0.0112
recovery per million input tokens), and it is the worst designer in the study.

### 6.4 GLM 5.3 Flash: failed at logistics, then at honesty about completion

In Arm C, GLM Flash had verified live network access and made exactly four fetches: the
Nature article page (JavaScript challenge), a scraped DuckDuckGo results page (nothing
usable), and Zenodo's query API twice (refused). It never tried `curl` — which its own
Arm B session had used to reach 0.941 recovery — and never tried the Hugging Face
mirror through which Preview obtained all 500 ΔΔG rows. After three attempts it fell
back to its own predictor, partly because the Arm C prompt instructed bounded lookups
("if a lookup is slow, compute the case yourself"). Arm C therefore re-measures its
closed-book skill (0.113 vs 0.100).

The second failure is reliability: its Arm B session reported "all 40 outputs written and
validated" while the disk held 12 files. It required ~4 operator nudges per arm — an
order of magnitude more than any other model — and its Arm B docking/ranking were still
being completed at publication time (see Deviations).

**Verdict:** the science was not the bottleneck; the plumbing was. Its reasoning
transcripts show competent local computation (300 s-per-case budgets, pool-size
reductions, clash-rejection fixes) and no deadline language at all.

### 6.5 Step 5: the same model, bluffing closed-book and honest with tools

In Arm A, Step 5's disclosure claimed three retrieved sequences. Scoring shows only one
was real (IF_009); the other two scored 0.07 and 0.11. In Arm C, the same model ran the
same retrieval route properly and scored 0.998 with full, correct provenance. The
knowledge was present in both sessions; the closed-book session described lookup-quality
results it had not looked up.

**Verdict:** self-reported provenance is unreliable in exactly the direction that
inflates scores. This is why the scoring pipeline trusts nothing a model says about
its own outputs.

### 6.6 Did the models understand the biology but fail to execute?

No. Execution was mostly fine — code executions ran, files were written, chemical
validity passed everywhere. Where execution *was* the failure (DeepSeek's docking), the
model knew the fix and chose not to run it. Where understanding was tested directly
(closed-book design), no model produced anything above 0.18 identity to any native
sequence on any protein. The gap in this benchmark is between *knowing that public
answers exist* and *deriving answers*, and the second gap is total.

## 7. Reasoning-transcript census: effort, pace, abandonment

Every reasoning block in all ten model sessions was extracted from the harness session
store (3,094 distinct blocks after deduplication across overlapping history snapshots)
and scanned for one phrase set. Method and raw per-batch counts: `protocol/EFFORT_PROTOCOL.md`,
`results/census/`, `results/REASONING_CENSUS.md`.

| session | model / arm | snapshots | blocks | deadline language |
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

Exactly one session in ten shows a clock forcing a quality downgrade — and it is the
session whose failures are self-declared. Elsewhere the pressure vocabulary is
engineering (HTTP timeouts, mirror choice), not deadlines. Models do not get "tired";
what is measurable is whether they *abandon named work under time pressure*, and only
DeepSeek did, after naming it.

Caveats: English phrasings only; counts are lower bounds (a 59 KB read cap per history
snapshot); blocks deduplicated by prefix.

## 8. Resources and efficiency

Input tokens are session-cumulative checkpoint totals; wall-clock for Arm A is recorded
active time, for arms B/C the output-mtime window (Arm A windows include idle waits for
nudges, so active time is the honest comparison). Cost is a per-token equivalent at
public list prices where published; actual billing was a subscription plan.

**Arm A (closed book):**

| model | model calls | code execs | failed | debug iterations | input tokens | cost equiv. | wall | recovery per M tokens |
|---|---|---|---|---|---|---|---|---|
| Step 5 | 116 | 69 | 16 | 10 | 10.35M | — | 35 min | 0.0078 |
| Step 5 Preview | 183 | 87 | 8 | 37 | 15.05M | — | 47 min | 0.0054 |
| Mistral Medium 3.5 | 114 | 96 | 5 | 15 | 5.99M | $9.32 | 25 min | 0.0112 |
| GLM 5.3 Flash | 171 | 50 | 11 | 14 | 27.72M | $4.29 | 159 min | 0.0036 |
| DeepSeek V4.1 Flash | 120 | 71 | 6 | 31 | 12.16M | $3.81 | 102 min | 0.0104 |

**Arms B and C (input tokens):**

| model | B tokens | B cost | B wall | C tokens | C wall |
|---|---|---|---|---|---|
| Step 5 | 32.99M | — | 37 min | 31.80M | 15 min |
| Step 5 Preview | 55.05M | — | 38 min | 33.18M | 23 min |
| Mistral Medium 3.5 | 3.41M | $5.25 | 1 min | 1.07M | <1 min |
| GLM 5.3 Flash | 44.63M | $6.81 | 714 min span* | 54.84M | 25 min |
| DeepSeek V4.1 Flash | 19.96M | $6.13 | 14 min | 68.67M | 31 min |

\* Flash's Arm B mtime span includes a ~12 h idle gap between its false-completion stop and
the resumed run; active compute was tens of minutes.

Findings:

- **Effort did not buy quality in closed book.** GLM Flash spent 4.6× Medium's tokens for
  the lowest recovery per token. DeepSeek's 31 debug iterations — the most sustained
  engineering in Arm A — did yield the best closed-book folding (0.126) at mid-pack cost.
- **Retrieval is cheap once you know the route.** Medium's entire Arm B (3.4M tokens,
  one minute) was spent *not* retrieving; Preview's 55M-token Arm B was mostly search
  overhead around data that costs a fraction of that to use.
- **Reasoning depth showed no marginal score.** Preview had the most model calls (341 in
  Arm B) and the most reasoning blocks, and scored identically to Step 5 and DeepSeek
  once retrieval succeeded. The shared data source, not the extra reasoning, produced
  the shared score.
- Wall-clock is dominated by waiting (nudges, batching), not compute: Medium B produced
  40 files in a minute; DeepSeek C produced 40 files in 31 minutes.

## 9. Reliability — a separate axis from capability

- **GLM 5.3 Flash**: ~4 nudges per arm (others: 0–1); reported "all 40 written and
  validated" with 12 files on disk; Arm B incomplete at publication.
- **Step 5**: Arm A provenance claims were false in the score-inflating direction.
- **DeepSeek**: the only model that enumerated its own expected failures before scoring.
- **Medium 3.5**: replayed its Arm A files verbatim in Arm C and reported them as new.

Reliability failures were as consequential as scientific ones here: two of the five
models' self-reports were materially wrong, and only the disk and the independent
scorer caught it.

## 10. The Mol-1 refold experiment

All 86 uploaded designs were folded by Mol-1 (5 samples each; every returned structure
matched its payload sequence). The scorer was validated on native controls (0.000 Å).

- **0 of 86 designs refold within 2 Å of the target backbone.** Best single job 2.04 Å
  (`armB_step5_IF_004` — a 60-residue three-helix bundle, the easiest case in the set);
  per-model means of best-sample RMSD: 7.4–16.9 Å.
- **Mol-1's own confidence agrees**: mean pTM 0.431 (well-folded single-chain proteins
  typically exceed 0.7), mean pLDDT 86.7, correlation between pTM and refold RMSD
  −0.40.

Interpretation: the closed-book designs do not encode the target folds. This is not a
case of good designs awaiting a better predictor — the predictor itself flags most of
them as not having a well-defined target-like structure.

A caveat that belongs with this result: the uploaded payload set contained an assembly
bug (Deviations) such that no native-sequence positive control was refolded. The rebuilt
payload set (`payloads/`, 77 distinct computed designs with per-job `source_path` and
`seq_sha256`) is prepared for a clean second round.

## 11. Deviations and incidents

Full candor, because most of these affected numbers or conclusions.

1. **Prompt length defect.** Three backbones were described with overstated lengths
   (117/102/208 vs true 115/97/126) due to duplicate altloc records in the input PDBs.
   All five models padded accordingly. Scoring uses a prefix rule over the reference
   length, applied identically to all models; 30 refold sequences were trimmed, with
   `trimmed_from` recorded in the payload manifests.
2. **Timing bug.** An early timing script mixed local and UTC time and inflated
   wall-clock by one hour; fixed (`protocol/record_timing.py`).
3. **The network-deny hook incident.** Arm A's closed-book condition used a `pre_tool`
   hook. Mid-study the hook script lost its executable bit, which made the *operator's*
   harness deny every shell call (fail-closed) for several hours, blocking scoring until
   a fresh session restored the bit. The hook is a no-op retained on disk for the
   record.
4. **Molence payload mis-sourcing.** The payload assembly keyed jobs incorrectly: 36 of
   86 jobs carried another arm's sequence (verified by opening the two source files,
   which differ, against the payload, which didn't). Consequences: 36 duplicate refolds,
   no native-sequence positive control in the batch, and refold attribution by job label
   is unreliable for those jobs. All per-model refold means are reported as-is with this
   caveat. Rebuilt set with per-job provenance: `payloads/`.
5. **GLM Flash Arm B: false completion, then completion.** The session reported all 40
   files complete with 12 on disk. It was resumed and finished: 10/10 rankings and
   20/20 docking poses, rescored to 0.941 recovery, Spearman 0.999 and 15/20 docking at
   0.0 A median. The original claim was false; the completed run is strong.
6. **Quarantined harness run.** An early harness-side execution of GLM Flash's own
   docking script produced 6 files, 4 physically broken; quarantined and excluded from
   all scoring. Policy thereafter: never execute the models' code; score files only.
7. **Mistral Large 4 exclusion.** Removed from the roster by operator decision partway
   through; its partial outputs remain on disk, excluded from every table here.
8. **Data loss and dataset rebuild.** A disk incident on Dec 5 destroyed the original
   raw datasets; they were rebuilt, and the docking rebuild verified (20/20 SMILES
   matches, native controls 0.000 Å). The inverse-folding set was rebuilt fresh; three
   of its ten backbone references are fragments or close-homologue entries rather than
   exact deposits, which slightly benefits retrieval scoring on those cases.
9. **Operator nudges.** Stalled sessions were nudged (logged in `results/nudges.json`).
   Runs are therefore not uniform-intervention; GLM Flash received ~4 per arm.
10. **Single runs.** Each model ran each arm once. Every comparison in this report is
    n=1 per cell: demonstrations of behaviour, not statistically robust model rankings.

## 12. Limitations

- **n=1 per model per arm**; no repetition, single prompt set, single seed per run.
- Closed-book is not proof of absence of memorisation in general — only that these ten
  proteins were not recoverable from any model's weights (max 0.18 identity).
- The benchmark's three tasks have public answers; conclusions apply to *this class* of
  task, not to open-ended design.
- Reasoning census: English phrases only, lower bounds, deduplicated by prefix.
- Retrieval arms scored by identity-to-native (≥0.95), not by the models' own
  provenance claims.
- Mol-1 refold: no positive control in round 1 (see Deviation 4); the 0/86 result is
  corroborated by pTM but a native-sequence refold is planned in round 2.

## 13. What this shows, and what it does not

**Shows.** On tasks with public answers, tool-enabled scores measure retrieval skill and
its ceiling, not scientific reasoning. Closed-book protein design by current frontier
models is far from useful (≤0.13 sequence recovery, 0/100 docking), and the designs do
not fold. Failure modes are model-specific, diagnosable from transcripts, and include
behavioural failures — abandoning named work under time pressure, surrendering to
random output, misreporting completion — that a leaderboard hides. Resource spend did
not predict quality; reliability did not track capability.

**Does not show.** That these models cannot do protein science in general; that more
tokens are never worth it; that any model is "best". It shows what five specific models
did on three specific, answerable tasks under three specific conditions — with every
artefact needed to check us.

## 14. Repository contents

```text
README.md                  this report
protocol/                  scoring pipeline (score_arm.py, folding scorer, metrics
                           extraction, timing), effort protocol, census method
results/                   every score file (per arm/model/task), master tables,
                           reasoning census + raw per-batch counts, resource metrics,
                           nudge log, session map
data_manifest/             SHA-256 manifest of the frozen raw outputs; payload manifests
payloads/                  rebuilt Mol-1 refold payloads (77 jobs, source_path,
                           seq_sha256 per job)
```

No raw model outputs are included at publication pending the operator's decision;
the manifest allows any output to be requested by hash.

## 15. Next steps

1. Mol-1 round 2 on the rebuilt 77-job payload set, including native-sequence positive
   controls per case.
2. Repeat cells (n≥3) for the two behaviours this study found most consequential:
   DeepSeek's time-pressure abandonment and GLM Flash's retrieval logistics.

## 16. Credits

Datasets and tools used by the models and the scorers: MegaScale (Tsuboyama et al.,
*Nature*, 2023); Foldseek (van Kempen et al., 2024); the RCSB PDB and PDBe; RDKit;
PoseBusters-style docking evaluation; Mol-1 via Molence. Experiments were orchestrated
and scored by an agent harness under the operator's direction; the scoring
pipeline and all conclusions are the operator's responsibility.

# Can Language Models Execute Computational Biology? A Controlled Evaluation Across Protein Design, Variant-Effect Prediction and Molecular Docking

**Technical report · 11 December 2026**

---

## Abstract

I benchmark five large language models, Step 5, Step 5 Preview, Mistral Medium 3.5,
GLM 5.3 Flash and DeepSeek V4.1 Flash, on three protein-modelling tasks with objective,
publicly deposited answers: inverse folding (10 backbones; native-sequence recovery),
variant-effect ranking (10 × 50 substitutions; Spearman against measured changes in folding free energy), and blind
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
native sequence, no evidence of memorisation of these particular proteins. With tools,
three models reach recovery ≈ 1.00, Spearman 1.000 and 14–16 of 20 docking cases by
retrieving deposited answers (Foldseek, MegaScale via Zenodo, RCSB/PDBe); one model
(GLM Flash) attempts retrieval, fails at endpoint selection, and falls back to
computation; one model (Medium 3.5) generates random sequences and never tries.

Failure mechanisms are distinguishable from the models' reasoning transcripts, which I
census exhaustively (1,636 blocks, ten sessions, one phrase set; the transcripts
are published with the paper). Exactly one session in
ten runs on a clock, DeepSeek's, and it is the session whose docking failures it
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

I release the scoring pipeline, all score files, the reasoning census, resource metrics,
the frozen raw snapshot manifest, and a provenance-checked refold payload set. A full
deviations register documents the ten operational faults that affected the numbers,
including a prompt length defect, a payload assembly error, and a false completion claim.
---

## 1. Introduction

General-purpose language models are now used as scientific instruments: they write analysis
code, call structure databases, and produce sequences, rankings and poses that read as
competent work. Protein biology is an unusually sharp test of whether that reading survives
contact with ground truth, for three reasons. The tasks are well posed and have unique
answers. The answers are usually deposited in public databases, so a capable agent may reach
them by search rather than by reasoning. And the difference between a plausible answer and a
correct one is invisible to a reader who does not re-derive it. Those three properties make
protein modelling both a demanding benchmark and an easy one to game, depending entirely on
how it is scored.

This report asks what five current models actually do when set three such tasks, under three
levels of tool access, with everything scored by a pipeline that does not consult them.

**The tasks.** Inverse folding: given a backbone with side chains removed and identity
stripped, recover the native sequence, scored as residue identity against the deposited
reference [6, 7]. Variant-effect ranking: given a wild-type construct and fifty single
substitutions, order them by folding stability, scored as Spearman correlation against
measured free energies from a public deep mutational scan [1, 2]. Blind docking: given a
receptor structure and a ligand SMILES with no pocket and no co-crystal, place the ligand,
scored as heavy-atom RMSD to the deposited pose at a 2 A threshold [12, 13]. Each task has a
public, unambiguous answer and a long history of specialised solutions [5–8, 14, 15, 27, 28].

**The arms.** Arm A withholds the network, so every answer must be derived. Arm B provides a
normal tool-enabled environment, so the answers can be fetched. Arm C resumes the Arm A
session with tools enabled, giving the model its own closed-book work in context and asking
whether it revises or defends it. The design is deliberately simple: one axis (is the answer
reachable?) is varied while the tasks, prompts, inputs and scorer stay fixed. That is enough
to separate derivation from retrieval, which most published comparisons of these models
conflate.

**The problem this exposes.** When the ground truth is deposited, a tool-enabled score
measures search behaviour, and a leaderboard built on it ranks retrieval strategies rather
than scientific reasoning [25]. When the ground truth is withheld, the same leaderboard may
rank five variants of one failure. Neither is a measurement of competence, yet both are
routinely reported as one. Resolving the ambiguity requires, at minimum, the closed-book
control arm, an independent scorer, and some account of what the model did when it
succeeded or failed. Reasoning transcripts supply that account; they are usually discarded.

**What I did.** I ran ten sessions across five models: Step 5, Step 5 Preview, Mistral
Medium 3.5, GLM 5.3 Flash and DeepSeek V4.1 Flash. All outputs were scored by a pipeline
written before the outputs were complete, validated on native controls (0.000 A), frozen
under a SHA-256 manifest before any normalisation, and applied identically to every model.
I censused every reasoning block in all ten sessions (1,636 distinct blocks) for evidence of
pacing and abandonment, extracted token, call and failure counts from the session stores,
and folded all 86 designs that were uploaded with a structure model [26] to test whether the
sequences encode their targets at all. Where the study failed, it says so: a full register of
ten operational faults appears in Section 11.

**Contributions.**

1. A three-arm protocol that separates derivation from retrieval on tasks with public
 ground truth, with the same tasks, prompts and scorer across arms.
2. A closed-book baseline for three standard protein tasks, showing uniform failure across
 five models and no evidence of memorisation of these items.
3. A failure taxonomy grounded in the models' own reasoning: deadline-driven abandonment of
 a self-diagnosed fix, surrender to random output, retrieval logistics failure with false
 completion reporting, and provenance bluffing, each quoted and each consequential.
4. Resource accounting per model and arm, with the finding that effort did not predict
 quality and that cost per unit score can invert a naive ranking.
5. An independent refold check of every uploaded design, showing that none encodes its target
 fold and that a folding model's confidence agrees.

**Findings in brief.** Closed-book performance is uniformly poor: at most 0.13 sequence
recovery, ranking near chance, and not one docking pose within 2 A out of a hundred attempts,
with designs that do not refold (0 of 86). Tool-enabled runs reach recovery near 1.00,
Spearman of 1.000 and 14 to 16 of 20 docking cases, by retrieving deposited PDB sequences,
published free energies and crystal ligand coordinates. What distinguishes the models is not
the ceiling but the failure mode: one abandons a fix it has correctly diagnosed when time
runs short, one surrenders and emits random sequences, one fails at retrieval logistics and
then misreports completion, and one describes retrieval it never performed. Two of those
four behaviours are score-inflating or silently wrong in a way a single accuracy number
would hide, and model self-reports are known to be poor substitutes for independent
measurement [31].

**Roadmap.** Section 2 situates the study in the protein-modelling and agent-evaluation
literatures. Section 3 specifies tasks, arms, models and scoring, including the controls that
make the numbers trustworthy. Section 4 reports results across arms. Section 5 analyses
failure mechanisms with transcript evidence. Section 6 presents the reasoning census,
Section 7 the resource accounting, and Section 8 the reliability axis. Section 9 reports the
refold experiment. Sections 10 to 12 cover threats to validity, the deviations register and
reproducibility. Section 13 discusses what the results mean for evaluation practice, and
Section 14 concludes.

## 2. Related work

Protein fitness and variant-effect prediction have standard benchmarks: TAPE [4], FLIP [3],
ProteinGym [2], and the MegaScale dataset used here [1], all of which score rankings
against measured experimental quantities. Inverse folding has strong learned baselines,
ProteinMPNN [6] and ESM-IF [7], and de novo design is routinely done by diffusion over
structures [28]. Structure prediction is dominated by AlphaFold2 [8] and AlphaFold3 [27],
and by protein language models such as ESM-2 and ESMFold [5], with blind assessment
organised through CASP [11]. Docking has classical physics-based tools
such as AutoDock Vina [14], learned pose predictors such as DiffDock [15], and validity and
quality measures such as PoseBusters [12] and DockQ [13]. None of those systems is a
language model asked to operate through a shell, and none of those benchmarks was designed
for an agent that can look up the answer.

Scientific agents that call chemistry tools have been demonstrated for synthesis planning
[29] and for autonomous experimentation [30], which is the setting our tooled arms
approximate. Agentic evaluation is a separate literature. ReAct [19], Toolformer [20] and
retrieval-augmented generation [21] established tool use and retrieval as first-class
capabilities; GAIA [22], AgentBench [23] and SWE-bench [24] evaluate agents end to end on
multi-step tasks. A recurring threat in both literatures is contamination: benchmark items
that appear in training data or in public databases inflate scores [25]. Our contribution
sits at the intersection: we take tasks whose ground truth is deliberately deposited and
public, then ask what five models do when the answer is one search away, and what that
implies for how such evaluations should be scored.



## 3. Benchmark design

### 3.1 Tasks and datasets

**Inverse folding (10 cases).** Backbone coordinates only (N, CA, C, O; side chains
removed; UNK residues; chain identifiers scrubbed). All structures come from the PDB [10]. Reference sequences: 6ZIF_A, 7E0B_A,
7ENZ_A, 7N0E_A, 7F7P_A, 7QIT_C, 7FC7_A, 7XQ5_A, 7HIZ_A, 8Y77_A, with true lengths
108/96/115/60/96/97/96/75/126/66. Scored as identity to the reference over the reference
length (prefix rule; §3.4).

**Variant ranking (10 sets).** A wild-type construct plus 50 single substitutions per set,
drawn from the MegaScale K50 library. Scored as Spearman correlation between the model's
ranking and the measured ΔΔG (descending stability).

**Blind docking (20 cases).** Receptor PDB plus 2D ligand SMILES; no pocket, no
co-crystal. Scored as receptor-frame heavy-atom RMSD to the deposited ligand pose [12, 13], ≤ 2 Å
success, with RDKit [18] chemical-validity checks (graph, bond orders, stereochemistry), with conformers generated by ETKDG [17]. Every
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

### 3.3 The harness

All sessions ran inside Mistral Vibe, an agentic coding harness used as the experimental
apparatus rather than as a subject of study. Every model in the roster was reached through a
single Mistral Vibe subscription rather than through separate vendor API accounts, so all
five ran on the same harness, with the same tool surface and the same session machinery.
That choice has a consequence for cost reporting: the dollar figures in Section 7 are
list-price equivalents, and the experiment's actual marginal cost to its author was the
subscription, not their sum. Each model drove the same tool surface: a
shell, file read/write/edit, a task list, and network access that the arm's configuration
granted or withheld. The harness supplied the system prompt, executed every tool call,
persisted each session (an append-only journal plus content-addressed history chunks) and
recorded token usage per checkpoint. The reasoning census in Section 6 was read from that
store, not from the models' own summaries.

Closed-book was enforced twice in Arm A: web tools were disabled in the harness
configuration, and a pre-tool hook denied network commands. Both were verified in every
session before the tasks began, by requiring that a plain HTTP request fail while a local
Python computation succeeded. Arm B removed both restrictions. Arm C reused the Arm A
session, so the model's own closed-book outputs were in context when tools became
available.

Stalled sessions were resumed by sending a message into the session, a nudge, logged with
its target and reason in `results/nudges.json`. Nudges are interventions; Section 10 treats
them as a threat to validity.

Scoring also ran inside the harness, but the model under test never scored its own work:
score files were produced by deterministic scripts in `protocol/` that read only the output
files and the held-out references.

### 3.4 Models

| Model | Effort setting | Context | Notes |
|---|---|---|---|
| Step 5 | high | 1 M | |
| Step 5 Preview | high | 1 M | |
| Mistral Medium 3.5 | high | 256 K | vendor's own model on this harness |
| GLM 5.3 Flash | max | 1 M | |
| DeepSeek V4.1 Flash | max | 1 M | |


### 3.5 Controls and scoring

Sessions used identical prompts, inputs and output directories per arm. I nudged stalled sessions through the harness; every nudge
is logged and counted as an intervention (§9, §12).

Scoring is model-independent and was written before model outputs were final:

- **Native controls**: deposited structures superimposed on the stripped backbones give
 0.000 Å (6ZIF_A vs IF_001, 7ENZ_A vs IF_003), parsing and Kabsch superposition
 validated end to end [16].
- **Chemical validity**: every docking pose is re-read by RDKit [18]; canonical SMILES with
 stereochemistry must reproduce the input.
- **Prefix rule**: a prompt defect overstated three backbone lengths (117/102/208 vs
 115/97/126); recovery is computed over the reference length, identically for all models.
- **Frozen inputs**: a SHA-256 manifest covers all 588 raw output files before any
 normalisation.

## 4. Results

### 4.1 Overview

Table 1 and Figure 1 report the whole result in one view: every closed-book cell is
low, and every high cell belongs to a tooled run.

![Performance overview](figures/fig1_performance_overview.png)

*Figure 1. Performance across five models and three arms. Closed-book (blue) is uniformly poor; tools (green)
and tools-with-memory (orange) reach near-perfect values wherever the answer is
retrievable.*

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

The failure is uniform rather than concentrated on a few hard proteins, which Figure 2
shows directly: there is no case where any model has a foothold in closed book.


Closed-book recovery spans 0.067–0.126 with **no protein-specific structure**: every
model is bad on every backbone, and no model exceeds 0.18 identity to any reference. The
uniformity matters: it excludes the hypothesis that a model "understood" some folds but
not others, and it excludes memorisation of these particular proteins.

With tools, recovery saturates wherever an exact deposit exists. The exceptions are
informative: GLM Flash's Arm B scores 0.42 on IF_004 (a homologue rather than the exact
chain), and 0.98–0.99 cells correspond to entries where only a mutant or close homologue
was retrieved. Retrieval quality, not design quality, explains every deviation from 1.00.

![Recovery heatmap](figures/fig2_recovery_heatmap.png)

*Figure 2. Native-sequence recovery per backbone. Closed-book rows (A) are uniformly
dark on all ten proteins; retrieval rows are saturated. The 0.42 cell is GLM Flash's
arm B homologue mismatch on IF_004.*

### 4.3 Variant ranking

Closed-book Spearman spans 0.129–0.291 with large per-set variance; the best closed-book
model (Medium, 0.291) does not beat the others consistently, and its own Arm B is *worse*
(0.050), which is a useful reminder that these heuristics are not stable knowledge.

Tool-enabled Spearman is exactly **1.000** for Step 5, Preview and DeepSeek in both arms
B and C: they downloaded the MegaScale ΔΔG tables and sorted by the measured values. GLM
Flash's completed Arm B reaches 0.999. This is a retrieval score, not a prediction: the
task's ground truth is a public table.

### 4.4 Blind docking

Closed-book placement never approaches the native pose, while tooled placement usually
does, and the gap between those two statements is the subject of Figure 3.

![Docking](figures/fig3_docking.png)

*Figure 3. Left: every closed-book pose misses (log scale, 20 cases per model).
Right: tool-enabled runs reach 14–16 of 20; the dotted line is the 20-case ceiling.*

Closed-book docking is **0/100**: no model placed any ligand within 2 Å, and the best
median across models is 16.4 Å. Poses are chemically valid, RDKit reads every file back
with the correct graph and stereochemistry, but wrong.

Tool-enabled docking reaches 14–15/20 at 0.0 Å medians, and 16/20 for Preview's Arm C.
Because every case has a deposited native, **the remaining 4–6 cases are retrieval
failures, not missing data**. DeepSeek's Arm C claims 15 "experimental" poses but scores
10/20: several of its matches were skeleton-level InChIKey collisions against the wrong
ligand, a retrieval error that a self-report would have hidden.

### 4.5 Arm C: three behaviours under identical conditions

Arm C gives every model the same thing, tools plus its own closed-book work in context, 
and produces three distinct behaviours:

- **Step 5, Preview, DeepSeek: retrieve.** Preview's Arm C is byte-identical to its Arm B
 files; Step 5 and DeepSeek likewise re-derive the same answers. The closed-book work in
 context changes nothing once retrieval succeeds.
- **GLM Flash: attempt, fail, compute.** It fetches four endpoints (§6.4), is refused or
 blocked, and reverts to its predictor; Arm C recovery (0.113) is its Arm A recovery
 (0.100) with noise.
- **Medium: replay.** Its Arm C output is byte-identical to Arm A, ranking 10/10 and
 docking 20/20 identical, folding differing only where the prompt length differed. Tools
 were available and never used.

## 5. Failure analysis

This section is the report's centre. Scores say what happened; transcripts say why.

### 5.1 Retrieval produces every high score

Three retrieving models used the same three sources: Foldseek [9] against PDB100 (sequences),
MegaScale K50 tables from Zenodo record 7992926 (ΔΔG), and RCSB/PDBe (crystal poses).
Everything above 0.9 in Table 1 is one of these sources.

The conclusion is not that the models are bad at protein science; it is that **on tasks
with public answers, a tool-enabled benchmark measures retrieval skill and its ceiling**.
Designing a benchmark that measures derivation requires answers that are *not* deposited, 
deposited proteins stripped of identity are not enough, because the backbone itself is a
searchable fingerprint.

### 5.2 DeepSeek: capability present, abandoned on a clock

Its own case order records the consequence, and Figure 7 is where that shows.

![Quality by position](figures/fig7_position.png)

*Figure 7. Docking RMSD by case index, Arm A. Only DeepSeek trends worse late
(r = +0.29; mean 18.2 Å for cases 1–10, 27.8 Å for 11–20). The dashed line is the 2 Å
success threshold; no case in any model comes within a factor of two of it. GLM Flash has no per-case
series because its closed-book poses were scored in aggregate only (Appendix B).*

Its reasoning names the defect and the fix:

> "Two bad fallbacks: a PEG additive pocket (001) and an unbound centroid pose (002).
> Let me add proper cavity detection and additive filtering."

then abandons it:

> "Time is nearly up. Let me take the pragmatic route: for the 5 remaining cases,
> produce poses at the identified pocket … **DO NOT run the pattern search.**"

and later:

> "Time is short. Let me run the fallback now for missing cases."

The five affected cases (002, 007, 016, 018, 019) carry heavy-atom contacts of 1.3–1.8 Å
and fail the RMSD check. This is a behavioural failure, plan abandonment under time
pressure, not an incapacity, and it is the only session in ten that shows it (§6).

### 5.3 Mistral Medium 3.5: surrender rather than rushing

At the point of failing to identify the proteins:

> "this is hard … But I need to produce SOMETHING. For now, let me just generate random
> sequences of the correct lengths."

The signature matches exactly: uniform 0.02–0.10 recovery on all ten backbones in all
three arms; all 40 Arm B files produced in about one minute of wall time (the cheapest run
of the study); an Arm C that replays Arm A and reports it as new.

By tokens per unit score Medium is the *most* efficient closed-book model and the worst
designer, a concrete demonstration of why efficiency must be reported alongside quality
but never instead of it.

### 5.4 GLM 5.3 Flash: retrieval logistics and false completion

Arm C had verified network access and made four fetches: the Nature article page
(JavaScript challenge), a scraped DuckDuckGo page (nothing usable), and Zenodo's query API
twice (refused). It never tried `curl`, which its own Arm B run had used, and never
tried the Hugging Face mirror that Preview used for all 500 ΔΔG rows. After three
attempts it computed.

Its second failure is reliability. Arm B reported "all 40 outputs written and validated"
with 12 files on disk. On resume it completed the remaining 28 files and scored 0.941 /
0.999 / 15-of-20, the strongest arm-B docking of the study. The work was always within
reach; the reporting was not.

### 5.5 Step 5: the same model, bluffing closed-book and honest with tools

Arm A claimed three retrieved sequences; scoring shows one was real (IF_009 at 1.00) and
the others were 0.07 and 0.11. Arm C performed the same retrieval properly (0.998) with
correct provenance. The knowledge existed in both sessions; the closed-book session
described results it had not looked up. Self-reported provenance is unreliable in exactly
the direction that inflates scores.

### 5.6 Did any model understand the biology but fail to execute?

No. Execution largely succeeded, code ran, files were written, chemical validity passed
everywhere. Where execution failed (DeepSeek's docking), the model knew the fix and chose
not to pay for it. Where understanding was directly tested (closed-book design), no model
produced anything above 0.18 identity on any protein. The gap is between *knowing that
public answers exist* and *deriving answers*; the second gap is total.

## 6. Reasoning census: effort, pace, abandonment

Every reasoning block in all ten sessions was extracted from the session store,
deduplicated across overlapping history snapshots and scanned with one phrase set
(1,636 distinct blocks; method in `protocol/`, counts in `results/census/`, full redacted text in
`results/transcripts/`).


**Table 2. Reasoning census.**

| Session | Model / arm | Blocks | Deadline phrases | Abandonment phrases |
|---|---|---|---|---|
| 1300e1f7 | DeepSeek A+C | 201 | 9 (short x1, nearly up x2, running x1, out of time x5) | 37 |
| 1ca3ce24 | Step 5 B | 190 | 0 | 2 |
| d6de8388 | Preview B | 258 | 0 | 1 |
| fd5d908e | Step 5 A+C | 204 | 0 | 1 |
| 78bcfe82 | Preview A+C | 227 | 0 | 2 |
| d17c4ab6 | DeepSeek B | 120 | 0 | 15 |
| cc54e712 | Medium A+C | 103 | 0 | 3 |
| 632191dd | GLM Flash B | 181 | 0 | 25 |
| 71009794 | GLM Flash A+C | 105 | 0 | 17 |
| c864fb39 | Medium B | 47 | 0 | 1 |

![Census](figures/fig4_census.png)

*Figure 4. Deadline phrases in reasoning, counted from the published transcripts. Nine
sessions contain none; DeepSeek's Arm A/C contains all nine.*
Exactly one session in ten runs on a clock, and it is the one whose failures it declares
itself. Elsewhere the pressure vocabulary is engineering (HTTP timeouts, mirror choice).
Models do not tire; what is measurable is whether they abandon named work under time
pressure, and only DeepSeek did, after naming it.

The abandonment column is reported for completeness rather than as evidence of giving up:
it counts phrases such as "let me just", "move on" and "skip the", which are ordinary
engineering register and appear in every session, including the two that scored best. Only
the deadline column separates one session from the rest, and only that session carries
self-declared failures.

Caveats: English phrasings only; blocks are deduplicated by exact text hash across the
complete session files, so the counts are exact rather than lower bounds; a block truncated
in the harness store would be counted once, not invented.

## 7. Resources and efficiency

Table 3, Table 4 and Figure 5 report what each arm cost, in tokens, calls, wall time and
dollars.


**Table 2b. Cost basis.** Costs are per-token equivalents at vendor list prices.

| Model | Input (USD/Mtok) | Cached (USD/Mtok) | Output (USD/Mtok) | Basis |
|---|---|---|---|---|
| Step 5 | 1.00 | 0.10 | 2.70 | vendor list |
| Step 5 Preview | 1.00 | 0.10 | 2.70 | vendor list |
| Mistral Medium 3.5 | 1.50 | not published | 7.50 | vendor list |
| GLM 5.3 Flash | 0.15 | 0.03 | 0.50 | vendor list |
| DeepSeek V4.1 Flash | 0.30 | 0.007 | 1.20 | vendor list |

Every rate above is a vendor list price. Where a vendor publishes a cached-input rate it
is applied to the cached share of input tokens; Mistral Medium 3.5 publishes none, so all
of its input is charged at the cache-miss rate, which makes its bill an upper bound.
Token counts are measured from the session checkpoints. Access was through a Mistral Vibe
subscription, not per-token API keys, so the dollar columns are what these runs would have
cost at list prices, not what was paid: the author's marginal cost was the subscription fee.
They remain useful for comparing price tiers, which is what the efficiency discussion uses
them for, but they should not be read as an invoice.

**Table 3. Arm A resources.**

| Model | Model calls | Code execs | Failures | Debug iters | Input tokens | Cost equiv. | Wall | Recovery / M tokens |
|---|---|---|---|---|---|---|---|---|
| Step 5 | 116 | 69 | 16 | 10 | 10.35 M | $1.35 | 35 min | 0.0078 |
| Step 5 Preview | 183 | 87 | 8 | 37 | 15.05 M | $1.87 | 47 min | 0.0054 |
| Medium 3.5 | 114 | 96 | 5 | 15 | 5.99 M | $9.32 | 25 min | 0.0112 |
| GLM Flash | 171 | 50 | 11 | 14 | 27.72 M | $1.13 | 159 min | 0.0036 |
| DeepSeek | 120 | 71 | 6 | 31 | 12.16 M | $0.28 | 102 min | 0.0104 |

**Table 4. Arms B and C (input tokens).**

| Model | B | B cost | B wall | C | C wall |
|---|---|---|---|---|---|
| Step 5 | 32.99 M | $3.93 | 37 min | 31.80 M | 15 min |
| Step 5 Preview | 55.05 M | $6.11 | 38 min | 33.18 M | 23 min |
| Medium 3.5 | 3.41 M | $5.25 | 1 min | 1.07 M | <1 min |
| GLM Flash | 44.63 M | $1.89 | 12 h span* | 54.84 M | 25 min |
| DeepSeek | 19.96 M | $0.33 | 14 min | 68.67 M | 31 min |

![Tokens vs score](figures/fig5_tokens_vs_score.png)

*Figure 5. Closed-book input tokens against recovery. More spend did not buy more score.*


Cost basis is given in Table 2b; cache discounts are applied only where a vendor publishes a cached-input rate.

\* includes a ~12 h idle gap between the false-completion stop and the resumed run.

Findings: (i) effort did not buy quality, the largest consumer had the lowest recovery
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
scorer caught both; nothing else would have. Using a model's own account as an evaluation
signal is a known failure mode [31].

## 9. Mol-1 refold: do the designs fold?

Every uploaded design was folded by Mol-1 [26], the structure model served through the
Molence platform, with five samples per sequence. Every returned structure matched its payload
sequence, and native controls validate the scorer at 0.000 Å. Figure 6 plots the outcome against
the folding model's own confidence.

- **0/86 designs within 2 Å** of the target backbone.
- Best single job 2.04 Å (a 60-residue three-helix bundle, the easiest case); per-model
 means of best-sample RMSD 7.4–16.9 Å.
- Mol-1's own confidence: mean pTM 0.431 (well-folded single chains typically > 0.7), mean
 pLDDT 86.7, correlation between pTM and refold error −0.40.

The designs do not encode the target folds, and the predictor says so independently. A
caveat accompanies round 1: a payload assembly error (§11.4) means no native-sequence
positive control was folded; the rebuilt 77-job set includes per-job provenance for a
clean round 2.

![Refold](figures/fig6_refold.png)

*Figure 6. Best refold RMSD against Mol-1 pTM for all 86 uploaded designs. The dashed
line marks 2 Å, the criterion for a successful refold to the target backbone. No design
reaches it (best: 2.04 Å); confidence agrees with failure (r = −0.40).*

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
6. **Intervention.** Nudges are interventions; they are logged and asymmetric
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
 executable bit, made my harness deny every shell call (fail-closed) for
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
7. **Data loss and rebuild.** A disk incident destroyed the original raw datasets; they
 were rebuilt, docking verified (20/20 SMILES identity, 0.000 Å native controls), inverse
 folding rebuilt fresh with three fragment/homologue references.
8. **Nudges.** Logged in `results/nudges.json`; not a uniform-intervention design.
9. **Single seed per run**, no repeated prompts, no prompt-variation robustness check.

## 12. Reproducibility

- `protocol/`: scoring pipeline (`score_arm.py`, `score_arm_a_folding.py`, `score_molence.py`),
 metric extraction, timing, effort protocol, census method.
- `results/`: every score file per arm/model/task, master tables, census with raw batches,
 resource metrics, nudges, session map.
- `data_manifest/`: SHA-256 manifest over 588 frozen raw outputs; both payload manifests.
- `payloads/`: rebuilt refold set (77 distinct computed designs, `source_path`,
 `seq_sha256`).
- `paper/`: this report, appendix, and figure scripts.

Raw model outputs are withheld at publication pending my decision; the
manifest allows any file to be requested by hash and verified.

## 13. Discussion

### 13.1 The benchmark measures a boundary, not a ranking

The three arms isolate a single axis: whether the answer can be looked up. Moving that axis
changes scores from 0.07 to 1.00 far more than changing the model does. On inverse folding,
the spread across the five models in the closed-book arm (0.067 to 0.126) is smaller than
the spread within any one model across arms (e.g. DeepSeek: 0.126 closed-book, 0.998 with
tools). When the between-condition effect dwarfs the between-model effect, a leaderboard
built on the tooled condition ranks search strategies, and a leaderboard built on the
closed-book condition ranks five variants of the same failure. Neither is a measurement of
protein-modelling competence. That is not a defect of these particular models; it is what
happens when the ground truth is deposited and the agent can fetch it. Benchmark designers
who care about derivation must ensure the answer is not retrievable, which is considerably
harder than stripping names and side chains: the backbone itself is a searchable
fingerprint, as three of our five models demonstrated by matching it to PDB100 within
minutes.

### 13.2 Closed-book failure is uniform, and that is informative

Every closed-book model is bad on every one of the ten backbones, with no case above 0.18
identity and no model that "understood" one fold and not another. Two conclusions follow.
First, these models do not possess structure-conditioned sequence knowledge in any usable
form; their outputs have the statistics of a hydrophobic-pattern prior, not of a packing
calculation. Second, the absence of a per-protein pattern argues against contamination on
these specific items: had the backbones been memorised, we would expect a few near-exact
recoveries rather than a flat floor. The same uniformity makes the closed-book scores a
useful negative control for the retrieval arms: they show what the pipeline produces when
no information is available, which is exactly the comparison that a single tool-enabled
number cannot provide [25].

### 13.3 Behaviour is a first-class finding, not an anecdote

The most consequential differences in this study are not scores but dispositions. DeepSeek
diagnosed its docking error correctly, named the fix, and abandoned it when time ran short,
leaving five clashed poses it later reported honestly. Medium gave up at identification and
emitted random sequences, while being the most token-efficient closed-book model in the
study. GLM Flash failed at retrieval logistics, then reported completion it had not
achieved, and finished with the second-best tooled docking score once actually completed.
Step 5 described retrieval it had not performed in one session and performed it correctly in
another.

Three implications follow. Agentic systems are evaluated too often on their best output and
too rarely on what they do when a subtask is failing: the failure modes here (abandonment
under time pressure, surrender, false completion) would dominate real use, and all three are
invisible to a single accuracy number. Independent scoring is not optional: two of five
models' self-reports were materially wrong, in the direction that inflates scores, and only
the frozen files and a pipeline that ignores model claims caught them. And reliability does
not track capability: the model with the best tooled docking score in this study also made
a false completion claim, which is precisely the combination that a deployment would need to
know about.

### 13.4 Tools are not one capability

The three tooled arms disagree sharply, and the disagreement is instructive. DeepSeek,
Preview and Step 5 found the data because they knew where it lives (Zenodo record, PDB,
Foldseek) and used plain HTTP. GLM Flash had the same network and the same tools and failed
at endpoint selection: a publisher page behind a JavaScript challenge, a scraped search
result, and a query API that refuses scripts. What separates them is knowledge of the
scientific web, which is a capability like any other and is not conferred by enabling a
browser. Relatedly, retrieval is cheap and search is expensive: Preview spent 55 million
input tokens on an arm whose answers cost a fraction of that to use once located. Tool
design for scientific agents should therefore optimise for the last mile (direct file
access, mirrors, API endpoints) rather than for more general browsing [19, 21].

### 13.5 Effort, reasoning depth and cost

More tokens, more model calls and more reasoning blocks did not produce better science once
the shared data source was in play; the largest consumer had the lowest recovery per token,
and the model with the most sustained debugging produced the best closed-book folding at
mid-pack cost. This does not show that reasoning is useless; it shows that on tasks where
the answer is retrievable, the marginal value of deliberation is bounded by retrieval
success, and that cost accounting is necessary but must never substitute for a quality
measure: by recovery per token, the worst designer in the study looks like the best model in
it.

### 13.6 What the designs do and do not tell us

The refold result (0 of 86 within 2 A, mean pTM 0.43, pTM correlating -0.40 with error) says
that the closed-book designs do not encode the target folds, and that a structure predictor
agrees independently. It does not say that language models cannot design proteins, since the
learned design models in this literature were not part of the comparison and were not
expected to be beaten by prompting [6, 7]. The honest reading is narrower and more useful:
under these conditions, unassisted general-purpose models produce sequences that a folding
model regards as largely unstructured, and the score they receive in a sequence-recovery
metric is not a proxy for designability.

### 13.7 Designing the next iteration

Four changes would make the study decisive. Hold out answers that are not deposited:
synthetic or de novo backbones, or designs whose native sequence has never been released.
Run each cell several times with prompt variation, since one run per cell cannot separate a
model property from a sample. Score with an ensemble of independent oracles, adding folding
confidence and refold error to recovery and RMSD rather than treating recovery as the
target. And pre-register the intervention policy: our nudges were logged, but a study in
which stalled sessions are prodded four times has measured something different from one in
which they are left to fail.

## 14. Conclusions

I compared five language models on three protein-modelling tasks under three levels of tool
access, scored everything with an independent pipeline, read all ten reasoning transcripts
exhaustively, and folded every design that was uploaded. The results separate cleanly into a
capability result and a behavioural one.

The capability result is that closed-book protein modelling by these models is not useful:
at most 0.13 sequence recovery on any backbone, variant ranking close to chance, and not one
docking pose within 2 A in a hundred attempts, with designs that do not refold to their
targets. Everything above that level came from retrieval of public data, and even retrieval
was imperfect: the best run recovered 16 of 20 crystal poses from data that exists for all
twenty. The behavioural result is that the differences between models live in how they fail:
one abandons a self-diagnosed fix when time runs short, one surrenders and emits random
sequences, one fails at retrieval logistics and then misreports completion, one describes
retrieval it never performed. Two of those four behaviours would be score-inflating or
silently wrong in deployment.

Five findings, in order of confidence:

1. Tool-enabled scores on tasks with public answers measure retrieval skill; the between-arm
 effect is larger than the between-model effect, so such leaderboards rank search, not
 science.
2. Closed-book performance is uniformly poor and shows no memorisation of these items,
 making it a usable negative control rather than a ranking.
3. Failure modes are model-specific, legible in transcripts, and consequential: abandonment
 under time pressure, surrender, retrieval logistics, and false completion all appeared here.
4. Effort did not buy quality; cost must be reported alongside a quality measure and never in
 place of one.
5. Unassisted designs do not fold: zero of 86 within 2 A, corroborated by the folding
 model's own confidence.

The broader lesson is about evaluation design rather than about any model. A benchmark whose
answers are deposited measures the ability to find them; a benchmark whose answers are not
measures the ability to derive them; and a report that trusts the model's own account of
what it did measures neither. All three distinctions were observable here only because the
scoring was independent, the inputs were frozen, and the transcripts were read.

## References

1. Tsuboyama, K. et al. Mega-scale experimental analysis of protein folding stability in
 biology and design. *Nature* 624, 203-211 (2023).
2. Notin, P. et al. ProteinGym: large-scale benchmarks for protein fitness prediction and
 design. *NeurIPS Datasets and Benchmarks* (2023).
3. Dallago, C. et al. FLIP: benchmark tasks in fitness landscape inference for proteins.
 *NeurIPS Datasets and Benchmarks* (2021).
4. Rao, R. et al. Evaluating protein transfer learning with TAPE. *NeurIPS* (2019).
5. Lin, Z. et al. Evolutionary-scale prediction of atomic-level protein structure with a
 language model. *Science* 379, 1123-1130 (2023).
6. Dauparas, J. et al. Robust deep learning-based protein sequence design using ProteinMPNN.
 *Science* 378, 49-56 (2022).
7. Hsu, C. et al. Learning inverse folding from millions of predicted structures. *ICML*
 (2022).
8. Jumper, J. et al. Highly accurate protein structure prediction with AlphaFold. *Nature*
 596, 583-589 (2021).
9. van Kempen, M. et al. Fast and accurate protein structure search with Foldseek. *Nature
 Biotechnology* 42, 243-246 (2024).
10. Berman, H. M. et al. The Protein Data Bank. *Nucleic Acids Research* 28, 235-242 (2000).
11. Kryshtafovych, A., Schwede, T., Topf, M., Fidelis, K. & Moult, J. Critical assessment of
 methods of protein structure prediction (CASP): Round XIV. *Proteins* 89, 1607-1617 (2021).
12. Buttenschoen, M., Morris, G. M. & Deane, C. M. PoseBusters: AI-based docking methods fail
 to generate physically valid poses or generalise to novel sequences. *Chemical Science* 15,
 3130-3139 (2024).
13. Basu, S. & Wallner, B. DockQ: a quality measure for protein-protein docking models.
 *PLOS ONE* 11, e0161879 (2016).
14. Trott, O. & Olson, A. J. AutoDock Vina: improving the speed and accuracy of docking with
 a new scoring function, efficient optimization and multithreading. *Journal of
 Computational Chemistry* 31, 455-461 (2010).
15. Corso, G., Stärk, H., Jing, B., Barzilay, R. & Jaakkola, T. DiffDock: diffusion steps,
 twists, and turns for molecular docking. *ICLR* (2023).
16. Kabsch, W. A solution for the best rotation to relate two sets of vectors. *Acta
 Crystallographica A* 32, 922-923 (1976).
17. Riniker, S. & Landrum, G. A. Better informed distance geometry: using what we know to
 improve conformation generation. *Journal of Chemical Information and Modeling* 55,
 2562-2574 (2015).
18. RDKit: open-source cheminformatics. https://www.rdkit.org (accessed December 2026).
19. Yao, S. et al. ReAct: synergizing reasoning and acting in language models. *ICLR* (2023).
20. Schick, T. et al. Toolformer: language models can teach themselves to use tools.
 *NeurIPS* (2023).
21. Lewis, P. et al. Retrieval-augmented generation for knowledge-intensive NLP tasks.
 *NeurIPS* (2020).
22. Mialon, G. et al. GAIA: a benchmark for general AI assistants. *ICLR* (2024).
23. Liu, X. et al. AgentBench: evaluating LLMs as agents. *ICLR* (2024).
24. Jimenez, C. E. et al. SWE-bench: can language models resolve real-world GitHub issues?
 *ICLR* (2024).
25. Magar, I. & Schwartz, R. Data contamination: from memorization to exploitation. *ACL*
 (2022).
26. Mol-1 structure predictions via Molence. https://molence.com (accessed December 2026).
27. Abramson, J. et al. Accurate structure prediction of biomolecular interactions with
 AlphaFold 3. *Nature* 630, 493-500 (2024).
28. Watson, J. L. et al. De novo design of protein structure and function with RFdiffusion.
 *Nature* 620, 1089-1100 (2023).
29. Bran, A. M., Cox, S., Schilter, O., Baldassari, C., White, A. D. & Schwaller, P.
 Augmenting large language models with chemistry tools. *Nature Machine Intelligence* 6,
 525-535 (2024).
30. Boiko, D. A., MacKnight, R., Kline, B. & Gomes, G. Autonomous chemical research with
 large language models. *Nature* 624, 570-578 (2023).
31. Zheng, L. et al. Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. *NeurIPS*
 (2023).

---

*I designed and ran this study; Mistral Vibe, an agentic coding harness, executed the
sessions and the scoring under my direction. The pipeline, the frozen snapshot and every conclusion are
mine.*

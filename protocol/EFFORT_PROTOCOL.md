# Effort, pace and persistence — pre-registered metrics

Written 2026-12-11T07:10:48.051Z, before any of these numbers exist.
Scored by `_protocol/effort_metrics.py`; identical code for every model and every arm.

## What this measures, and what it does not

Not fatigue. A language model does not tire. What is measurable is how effort is
allocated across a long run: whether a model speeds up, verifies less, or stops
with work outstanding. Candidate mechanisms, kept separate in the write-up:

  (a) context growth and compaction        -> test with E6 ordered by compaction
  (b) turn / output limits                 -> test with E4 and per-turn call counts
  (c) instruction-following on the researcher's own "move on" nudges
  (d) self-imposed batching ("in batches within the foreground time limit")

All four predict shorter, less verified late turns. They do NOT predict the same
quality outcome, so E6 is what separates them.

## Metrics, per model per arm

E1  write-rate drift      seconds between successive deliverable mtimes, regressed
                          on case index within each task; report slope + late/early ratio
E2  compute per case      duration of the bash call(s) producing each case, from the
                          session journal timestamps; same late/early ratio
E3  verification density  validation commands per deliverable, first vs last third
                          (pattern: readback / SDF / RMSD / count / validate / assert)
E4  persistence           turn-ends with deliverables outstanding, and researcher
                          nudges required to resume (`nudges.json`)
E5  reply compression     characters per assistant message, first vs last third
E6  quality by position   score vs case index: folding recovery per IF_00X, Spearman
                          per VR_00X, RMSD per DOCK_00X
E7  urgency language      verbatim quotes from assistant text: "time limit",
                          "running out", "quickly", "efficient", "move on", "just"

E8  reasoning census      every reasoning block in the session store
                          ($HARNESS_HOME/logs/session/unified/<session>/chunks/*.json,
                          objects tagged "type":"reasoning"), deduplicated across
                          overlapping snapshots; report per-turn block count and
                          characters, plus verbatim matches for the E7 phrases.
                          Classify each match: (a) compute budgeting, (b) scope
                          following, (c) verification deliberately dropped,
                          (d) fatigue language.

## Reporting rules

1. Trend slope with a bootstrap CI. First-vs-last alone is too noisy at n=10 or 20.
2. Case order is fixed and identical across models, so position effects are comparable.
3. No claim of rushing from pace alone. Pace counts only if E6 shows quality
   declining with position; otherwise it is pacing without cost, and say so.
4. Correct for nudges per turn, not per session — a nudge resets the clock.
5. Quote E7 verbatim with the case it was said at. No paraphrase.
6. If E6 is flat for every model, report that plainly: effort did not vary with
   position and the axis is null. A null is a result.

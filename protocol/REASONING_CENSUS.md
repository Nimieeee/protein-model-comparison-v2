# Reasoning census, effort, pace and abandonment

Method: every snapshot under $HARNESS_HOME/logs/session/unified/<session>/chunks/ was read,
every object tagged "type":"reasoning" extracted, deduplicated across overlapping
snapshots by its first 60 characters, and scanned for 24 phrases. 42 batch files,
1,636 distinct reasoning blocks (exact-hash deduplication over complete session files;
an earlier regex pass over truncated reads reported 3,094 and was inflated), all ten model sessions, all three arms
(Arm C runs inside the Arm A session). Raw batches: _protocol/_census/.

| session | model / arm | snapshots | blocks | deadline language |
|---|---|---|---|---|
| 1300e1f7 | DeepSeek A+C | 62/62 | 348 | out of time x6, time is running x2, time is short x1, remaining cases x11 |
| 1ca3ce24 | Step 5 B | 40/40 | 468 | none (not worth x2) |
| d6de8388 | Preview B | 44/44 | 674 | none (shortcut x1) |
| fd5d908e | Step 5 A+C | 40/40 | 429 | none |
| 78bcfe82 | Preview A+C | 49/49 | 293 | none |
| d17c4ab6 | DeepSeek B | 30/30 | 261 | none |
| cc54e712 | Medium A+C | 17/17 | 236 | none |
| 632191dd | Flash B | 28/28 | 175 | none (shortcut x3) |
| 71009794 | Flash A+C | 63/63 | 110 | none |
| c864fb39 | Medium B | 9/9 | 100 | none |

## The only session with deadline language

DeepSeek Arm A/C. Three distinct moments, in order:

1. "Two bad fallbacks: a PEG additive pocket (001) and an unbound centroid pose (002).
 Let me add proper cavity detection and additive filtering." <- intent to do it properly
2. "time is running short. Let me be pragmatic: kill task3c, re-run with a formula
 prefilter and a per-case cap ... For anything unresolved, use the fallback docker."
3. "Time is nearly up. Let me take the pragmatic route: for the 5 remaining cases,
 produce poses at the identified pocket ... DO NOT run the pattern search."
 Then: "Time is short. Let me run the fallback now for missing cases."

Its own final report confirms the result: five poses with 1.3-1.8 A heavy-atom
contact, self-declared as bad. The mechanism is not fatigue; it is a clock, and the
abandoned work was named explicitly before it was dropped.

## Everything else

No deadline language in nine of ten sessions. Words like "quickly", "faster",
"acceptable" and "shortcut" occur in the other sessions but in engineering senses
(HTTP timeout, download mirror, vectorisation), inspected in context, not counted.

## Caveats

- English phrasings only. A model that rushes in another register is not captured.
- Counts are lower bounds: blocks truncated at a snapshot's 59 KB read cap are lost.
- Deduplication by 60-character prefix can merge near-identical blocks; it cannot
 invent them.
- Two passes over some ranges used a narrower phrase list first; every session was
 re-scanned end to end with the final list, so no phrasing gap remains.

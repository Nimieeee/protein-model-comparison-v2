# Reasoning transcripts

Every reasoning block produced by the ten model sessions, one JSONL per session. This is the
raw material behind Table 2 of the paper and the failure analysis in Section 5.

Fields per line:

```json
{"session": "1300e1f7", "model": "DeepSeek", "arm": "A+C", "turn": 12,
 "sha256_16": "3f2a...", "chars": 412, "text": "..."}
```

- `session`: internal harness session identifier, matching the paper's tables.
- `turn`: turn index where the block first appeared, when the store recorded one.
- `sha256_16`: first 16 hex characters of the SHA-256 of the block text. Identical blocks
  appear once; the hash lets a reader check that deduplication was faithful.
- `text`: the reasoning text. Absolute paths are replaced with `<home>`, the account name
  with `<user>`, and any email or API token with `<email>` / `<token>`.

`index.json` gives per-session block counts and total characters.

Method: each session store is an append-only journal plus content-addressed history chunks,
so the same block appears in many snapshots. Blocks were parsed from complete files, keyed by
exact-text hash, and counted once. No block is edited beyond the redactions above.

These are model outputs, not the author's views. They are published so that the census
counts and every quotation in the paper can be checked against the source.

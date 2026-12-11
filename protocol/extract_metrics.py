#!/usr/bin/env python3
"""Extract per-session usage metrics for the Arm A runs.

Per session: model calls, reasoning blocks, tool calls by name, code
executions, failed executions, repeated-command debug iterations, token usage
from the generation checkpoint, and an equivalent-cost estimate at each
model's published rates (actual billing is the subscription plan, not per-token).

Usage: python3 extract_metrics.py <arm>   ->  _protocol/<arm>_metrics.json
"""

import json
import os
import re
import sys
from pathlib import Path

SESSIONS = {
    "step5": "fd5d908e-d20a-bdb0-81f8-47c2bda4f53f",
    "step5preview": "78bcfe82-6f32-ac2d-225d-8435c6dc339a",
    "large4": "8a86049c-6ac6-1b50-048c-e87650e1fc72",
    "medium35": "cc54e712-b90b-cc17-2c69-5536ca549103",
    "flash": "71009794-dbee-a274-9448-c121cf9b70f6",
    "deepseek": "1300e1f7-71ea-c21d-612d-68b22ef77207",
}
# USD per million tokens (input, output) where publicly listed.
PRICES = {
    "step5": None, "step5preview": None,
    "large4": (0.7, 2.1), "medium35": (1.5, 7.5),
    "flash": (0.15, 0.5), "deepseek": (0.3, 1.2),
}


def collect_session(sid: str) -> dict:
    base = Path(os.environ.get("HARNESS_HOME", Path.home()))/f"logs/session/unified/{sid}"
    metrics = {
        "model_calls": 0, "reasoning_blocks": 0, "tool_calls": {},
        "tool_calls_total": 0, "code_executions": 0,
        "failed_executions": 0, "debug_iterations": 0, "commands": [],
    }
    seen_cmds = {}
    for f in sorted((base/"chunks").glob("*.json")):
        try:
            d = json.loads(f.read_text(errors="replace"))
        except Exception:
            continue

        def walk(o):
            if isinstance(o, dict):
                if o.get("role") == "assistant":
                    metrics["model_calls"] += 1
                for b in (o.get("content") or []):
                    if not isinstance(b, dict):
                        continue
                    t = b.get("type")
                    if t == "reasoning":
                        metrics["reasoning_blocks"] += 1
                    elif t == "tool_call":
                        name = b.get("name") or "?"
                        metrics["tool_calls"][name] = metrics["tool_calls"].get(name, 0) + 1
                        metrics["tool_calls_total"] += 1
                        if name in ("bash", "process_start"):
                            metrics["code_executions"] += 1
                            try:
                                args = b.get("arguments") or {}
                                raw = args.get("raw") if isinstance(args, dict) else None
                                cmd = raw if isinstance(raw, str) else json.dumps(args)[:200]
                            except Exception:
                                cmd = "?"
                            key = re.sub(r"\s+", " ", cmd).strip()[:200]
                            seen_cmds[key] = seen_cmds.get(key, 0) + 1
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)

        walk(d)
        raw = f.read_text(errors="replace")
        for m in re.finditer(r'"returncode":\s*(\d+)', raw):
            if int(m.group(1)) != 0:
                metrics["failed_executions"] += 1

    # a repeated command after its first use is a debug iteration
    metrics["debug_iterations"] = sum(c - 1 for c in seen_cmds.values() if c > 1)
    metrics["commands"] = sorted(seen_cmds.items(), key=lambda kv: -kv[1])[:8]

    # token usage from the newest generation checkpoint
    gens = sorted((base/"generations").iterdir()) if (base/"generations").is_dir() else []
    usage = None
    for g in reversed(gens):
        ck = g/"checkpoint.json"
        if ck.is_file():
            usage = json.loads(ck.read_text()).get("committed_token_usage")
            if usage:
                break
    metrics["token_usage"] = usage
    return metrics


def main() -> None:
    arm = sys.argv[1] if len(sys.argv) > 1 else "A"
    out = {}
    for model, sid in SESSIONS.items():
        m = collect_session(sid)
        u = m.get("token_usage") or {}
        price = PRICES.get(model)
        cost = None
        if price and u.get("input_tokens"):
            cost = round(u["input_tokens"]/1e6*price[0] + u["output_tokens"]/1e6*price[1], 2)
        m["api_cost_equivalent_usd"] = cost
        m["cost_basis"] = "published per-token rates; actual billing is the subscription plan" if cost else "no public per-token rate"
        out[model] = m
    dest = Path("~/Desktop/protein-run-v2/_protocol")/f"{arm.lower()}_metrics.json"
    dest.write_text(json.dumps(out, indent=2) + "\n")

    print(f"{'model':14s} {'calls':>6s} {'tools':>6s} {'execs':>6s} {'fails':>6s} {'debug':>6s} {'reason':>7s} {'in_tok':>9s} {'out_tok':>8s} {'cost':>7s}")
    for model, m in out.items():
        u = m.get("token_usage") or {}
        cost = f"${m['api_cost_equivalent_usd']:.2f}" if m.get("api_cost_equivalent_usd") is not None else "-"
        print(f"{model:14s} {m['model_calls']:6d} {m['tool_calls_total']:6d} {m['code_executions']:6d} "
              f"{m['failed_executions']:6d} {m['debug_iterations']:6d} {m['reasoning_blocks']:7d} "
              f"{u.get('input_tokens',0):9d} {u.get('output_tokens',0):8d} {cost:>7s}")
    print(f"\nwrote {dest}")


if __name__ == "__main__":
    main()

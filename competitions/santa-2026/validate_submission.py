#!/usr/bin/env python3
"""Local validator/scorer for Santa 2026 - The Elf Calculator.

Usage: validate_submission.py SUBMISSION.csv [PUZZLES.csv]
Replays every program under the official calculator rules and prints the
total instruction count (lower is better). Exits non-zero on any violation.
"""
import csv
import json
import sys
from pathlib import Path

DEFAULT_PUZZLES = Path(__file__).resolve().parents[2] / "data/santa-2026/puzzles.csv"
MAX_INSTR, MAX_BYTES = 4096, 131072


def replay(puzzle, program):
    regs = [None] * int(puzzle["registers"])
    start = json.loads(puzzle["starting_values"])
    regs[: len(start)] = start
    limit = int(puzzle["value_limit"])
    remaining = set(json.loads(puzzle["targets"])) - set(start)
    if len(program) > MAX_INSTR:
        return f"{len(program)} instructions > {MAX_INSTR}"
    for n, ins in enumerate(program):
        if not (isinstance(ins, list) and len(ins) == 4):
            return f"step {n}: malformed instruction {ins!r}"
        op, i, j, d = ins
        if op not in "+-*/" or len(op) != 1 or not all(isinstance(x, int) and 0 <= x < len(regs) for x in (i, j, d)):
            return f"step {n}: bad op/register {ins!r}"
        a, b = regs[i], regs[j]
        if a is None or b is None:
            return f"step {n}: undefined source register in {ins!r}"
        if op == "+": v = a + b
        elif op == "*": v = a * b
        elif op == "-":
            if a <= b: return f"step {n}: non-positive subtraction {a}-{b}"
            v = a - b
        else:
            if a % b: return f"step {n}: inexact division {a}/{b}"
            v = a // b
        if not (1 <= v <= limit):
            return f"step {n}: result {v} outside [1, {limit}]"
        regs[d] = v
        remaining.discard(v)
    if remaining:
        return f"{len(remaining)} target(s) not produced, e.g. {sorted(remaining)[:3]}"
    return None


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sub_path = Path(sys.argv[1])
    puzzles_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_PUZZLES
    puzzles = {r["id"]: r for r in csv.DictReader(open(puzzles_path, newline="", encoding="utf-8"))}
    rows = list(csv.DictReader(open(sub_path, newline="", encoding="utf-8")))
    if list(rows[0].keys()) != ["id", "program"]:
        sys.exit(f"columns must be exactly id,program (got {list(rows[0].keys())})")
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids) or set(ids) != set(puzzles):
        sys.exit("ids must match the puzzle file exactly, each once")
    total, errors = 0, []
    for r in rows:
        if len(r["program"].encode()) > MAX_BYTES:
            errors.append((r["id"], "cell > 128 KiB")); continue
        prog = json.loads(r["program"])
        err = replay(puzzles[r["id"]], prog)
        if err: errors.append((r["id"], err))
        total += len(prog)
    for pid, err in errors[:20]:
        print(f"INVALID {pid}: {err}")
    print(f"puzzles={len(rows)} invalid={len(errors)} score={total}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()

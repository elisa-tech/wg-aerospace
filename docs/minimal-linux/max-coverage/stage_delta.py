#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
# pylint: disable=too-many-locals
"""Attribute the kernel lines that one stage adds over an earlier stage.

Run from the kernel tree root after reconstruct_stage.py has produced both
stage directories:

    stage_delta.py EARLIER LATER [--top N] [--csv FILE]

The table lists, per source file, the lines executed in LATER but not in
EARLIER. Use it to answer "which kernel code does this workload phase reach
that the previous phase did not", for example the cFS startup stage against
the harness-only boot stage. Lines executed in EARLIER but absent from LATER
are reported separately: for stages taken from one run they must be zero
(counters are cumulative), and for the same stage taken from two runs they
measure run-to-run variation.
"""

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

from diff_gcov import load_stage_lines


def main() -> int:
    """Print the per-file delta between two stage inventories."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("earlier", type=Path)
    parser.add_argument("later", type=Path)
    parser.add_argument("--top", type=int, default=25)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()

    before, before_all = load_stage_lines(args.earlier)
    after, after_all = load_stage_lines(args.later)
    if before_all != after_all:
        raise ValueError("executable inventory differs between the two stages")

    gained = after - before
    lost = before - after
    per_file: dict[str, int] = defaultdict(int)
    for path, _line in gained:
        per_file[path] += 1
    executable: dict[str, int] = defaultdict(int)
    for path, _line in after_all:
        executable[path] += 1

    ranked = sorted(per_file.items(), key=lambda item: (-item[1], item[0]))
    print(f"{args.later.name} over {args.earlier.name}:")
    print(f"| {'Source file':<46} | {'New lines':>9} | {'Exec lines':>10} |")
    print(f"| :{'-' * 45} | {'-' * 8}: | {'-' * 9}: |")
    for path, count in ranked[: args.top]:
        print(f"| {path:<46} | {count:>9} | {executable[path]:>10} |")
    print(
        f"{len(gained)} new lines in {len(per_file)} files "
        f"(showing {min(args.top, len(ranked))}); "
        f"{len(lost)} lines executed earlier but not later"
    )

    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["file", "new_lines", "executable_lines"])
            for path, count in ranked:
                writer.writerow([path, count, executable[path]])
    return 0


if __name__ == "__main__":
    sys.exit(main())

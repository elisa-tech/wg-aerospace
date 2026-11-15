#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Partition cumulative per-stage GCOV coverage by top-level source directory.

Run from the kernel tree root after reconstruct_stage.py has produced the
stage directories. Rows are keyed by the first component of the normalized
source path; scripts/ and tools/ are merged into one row and any path outside
the tree is reported as "other". Every row is a partition of the whole-image
numbers, so the rows sum to the totals printed by diff_gcov.py.
"""

import sys
from collections import defaultdict
from pathlib import Path

from diff_gcov import load_stage_lines, stage_names


def bucket(path: str) -> str:
    """Return the table row for a normalized source path."""
    first = path.split("/", 1)[0]
    if first.startswith(".."):
        return "other"
    if first in ("scripts", "tools"):
        return "scripts/ and tools/"
    return first + "/" if "/" in path else "other"


def main(stages: tuple[str, ...]) -> int:
    """Print one markdown row per subsystem with executed lines per stage."""
    executable_by_row: dict[str, int] = defaultdict(int)
    executed_by_row: dict[str, list[int]] = defaultdict(lambda: [0] * len(stages))
    totals = [0] * len(stages)
    denominator = 0
    for index, stage in enumerate(stages):
        executed, executable = load_stage_lines(stage)
        if index == 0:
            for path, _line in executable:
                executable_by_row[bucket(path)] += 1
            denominator = len(executable)
        elif len(executable) != denominator:
            raise ValueError(f"executable inventory changed at {stage}")
        for path, _line in executed:
            executed_by_row[bucket(path)][index] += 1
        totals[index] = len(executed)

    print("| Subsystem | Total Exec SLOC | " + " | ".join(stages) + " |")
    print("| :-- | --: |" + " --: |" * len(stages))
    print(
        f"| **Overall** | {denominator} | "
        + " | ".join(str(count) for count in totals)
        + " |"
    )
    for row in sorted(executable_by_row, key=lambda r: -executable_by_row[r]):
        counts = executed_by_row[row]
        print(
            f"| {row} | {executable_by_row[row]} | "
            + " | ".join(map(str, counts))
            + " |"
        )

    for index, stage in enumerate(stages):
        if (
            sum(executed_by_row[row][index] for row in executable_by_row)
            != totals[index]
        ):
            raise ValueError(f"partition rows do not sum at {stage}")
    if sum(executable_by_row.values()) != denominator:
        raise ValueError("partition rows do not sum to the denominator")
    return 0


if __name__ == "__main__":
    STAGES = stage_names()
    for name in STAGES:
        if not Path(name).is_dir():
            sys.exit(f"missing stage directory {name}; run from the kernel tree")
    sys.exit(main(STAGES))

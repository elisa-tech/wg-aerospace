#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-SA-4.0
# pylint: disable=duplicate-code
"""Compute differential coverage across sequential GCOV checkpoints."""

import gzip
import json
import os
from pathlib import Path

DEFAULT_STAGES = (
    "stage0_boot",
    "stage1_procsys",
    "stage2_stressng",
    "stage3_syzkaller",
)


def stage_names() -> tuple[str, ...]:
    """Return the ordered stage directories to analyze.

    MAXCOV_STAGES (space- or comma-separated, in execution order) selects the
    stages for another workload. Unset, the four Section 4 stages are used and
    a missing directory is skipped, as before. When set, every named
    directory must exist.
    """
    configured = os.environ.get("MAXCOV_STAGES", "").replace(",", " ").split()
    if not configured:
        return DEFAULT_STAGES
    missing = [name for name in configured if not Path(name).is_dir()]
    if missing:
        raise ValueError(f"MAXCOV_STAGES names missing directories: {missing}")
    return tuple(configured)


def load_stage_lines(
    stage_dir: str | Path,
) -> tuple[set[tuple[str, int]], set[tuple[str, int]]]:
    """Load executed and executable lines from GCOV JSON archives."""
    executed: set[tuple[str, int]] = set()
    executable: set[tuple[str, int]] = set()
    reports = sorted(Path(stage_dir).rglob("*.gcov.json.gz"))
    if not reports:
        raise ValueError(f"no gcov inventories in {stage_dir}")
    for report in reports:
        with gzip.open(report, "rt", encoding="utf-8") as stream:
            unit = json.load(stream)
        for source in unit["files"]:
            path = os.path.relpath(os.path.realpath(source["file"]))
            for line in source["lines"]:
                key = (path, line["line_number"])
                executable.add(key)
                if line["count"] > 0:
                    executed.add(key)
    if not executable:
        raise ValueError(f"zero executable denominator in {stage_dir}")
    return executed, executable


def main() -> None:
    """Evaluate cumulative coverage and stage progression."""
    previous: set[tuple[str, int]] = set()
    denominator = None
    inventory = None
    for stage in stage_names():
        if not Path(stage).is_dir():
            continue
        units = {
            report.relative_to(stage) for report in Path(stage).rglob("*.gcov.json.gz")
        }
        if inventory is not None and units != inventory:
            raise ValueError(f"runtime unit inventory changed at {stage}")
        executed, executable = load_stage_lines(stage)
        if denominator is not None and executable != denominator:
            raise ValueError(f"executable inventory changed at {stage}")
        if not previous <= executed:
            raise ValueError(f"executed lines disappeared at {stage}")
        print(
            f"{stage}: {len(executed)} / {len(executable)} "
            f"({100 * len(executed) / len(executable):.2f}%), "
            f"+{len(executed - previous)} new lines"
        )
        previous = executed
        denominator = executable
        inventory = units


if __name__ == "__main__":
    main()

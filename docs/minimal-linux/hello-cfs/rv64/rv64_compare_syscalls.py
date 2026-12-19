#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare the observed RV64 cFS syscall sets for musl, uClibc, and glibc."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LIBCS = ("musl", "uclibc", "glibc")


def read_syscalls(path: Path) -> dict[int, tuple[str, int]]:
    """Read syscall number, name, and count records from one result file."""
    records: dict[int, tuple[str, int]] = {}

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 3:
            raise ValueError(
                f"{path}:{line_number}: expected 'number name count', got {line!r}"
            )
        try:
            number = int(fields[0], 10)
            count = int(fields[2], 10)
        except ValueError as exc:
            raise ValueError(
                f"{path}:{line_number}: syscall number and count must be integers"
            ) from exc
        name = fields[1]
        if number in records:
            raise ValueError(f"{path}:{line_number}: duplicate syscall number {number}")
        records[number] = (name, count)

    if not records:
        raise ValueError(f"{path}: no syscall records found")
    return records


def format_group(
    label: str,
    syscall_numbers: set[int],
    names: dict[int, str],
) -> list[str]:
    """Format one exact syscall-set membership group for the report."""
    details = ", ".join(
        f"{number} {names[number]}" for number in sorted(syscall_numbers)
    )
    return [f"{label}: {len(syscall_numbers)}", f"  {details or 'None'}"]


def read_results(results_dir: Path) -> dict[str, dict[int, tuple[str, int]]]:
    """Load the syscall records for all three C library variants."""
    return {
        libc: read_syscalls(results_dir / libc / "cfs-syscalls-used.txt")
        for libc in LIBCS
    }


def build_name_map(
    records: dict[str, dict[int, tuple[str, int]]],
) -> dict[int, str]:
    """Build one syscall-number-to-name map and reject inconsistent names."""
    names: dict[int, str] = {}
    for libc in LIBCS:
        for number, (name, _count) in records[libc].items():
            previous = names.setdefault(number, name)
            if previous != name:
                raise ValueError(
                    f"syscall {number} has conflicting names: {previous!r} and {name!r}"
                )
    return names


def build_syscall_sets(
    records: dict[str, dict[int, tuple[str, int]]],
) -> tuple[dict[str, set[int]], set[int], set[int]]:
    """Return per-libc syscall sets, their union, and their intersection."""
    syscall_sets = {libc: set(records[libc]) for libc in LIBCS}
    union = set.union(*(syscall_sets[libc] for libc in LIBCS))
    intersection = set.intersection(*(syscall_sets[libc] for libc in LIBCS))
    return syscall_sets, union, intersection


def format_membership_groups(
    syscall_sets: dict[str, set[int]],
    union: set[int],
    intersection: set[int],
    names: dict[int, str],
) -> list[str]:
    """Format the disjoint partition of observed syscalls by libc membership."""
    memberships = (
        ("Present in musl, uClibc, and glibc", LIBCS),
        ("musl and uClibc only", ("musl", "uclibc")),
        ("musl and glibc only", ("musl", "glibc")),
        ("uClibc and glibc only", ("uclibc", "glibc")),
        ("musl only", ("musl",)),
        ("uClibc only", ("uclibc",)),
        ("glibc only", ("glibc",)),
    )
    lines: list[str] = []
    partition_total = 0

    for label, members in memberships:
        group = (
            intersection
            if members == LIBCS
            else {
                number
                for number in union
                if tuple(libc for libc in LIBCS if number in syscall_sets[libc])
                == members
            }
        )
        partition_total += len(group)
        lines.extend(format_group(label, group, names))
        lines.append("")

    if partition_total != len(union):
        raise ValueError(
            f"membership partition totals {partition_total}, but union has {len(union)}"
        )
    return lines


def build_report(results_dir: Path) -> str:
    """Build the complete cross-library syscall membership report."""
    records = read_results(results_dir)
    names = build_name_map(records)
    syscall_sets, union, intersection = build_syscall_sets(records)
    lines = [
        "RV64 cFS syscall-set comparison",
        "Source: results/<libc>/cfs-syscalls-used.txt",
        "",
        f"Observed syscall union: {len(union)}",
        f"Observed syscall intersection: {len(intersection)}",
        "",
    ]
    lines.extend(format_membership_groups(syscall_sets, union, intersection, names))
    lines.append(f"Partition total: {len(union)}")
    return "\n".join(lines) + "\n"


def main() -> int:
    """Parse arguments and write or print the cross-library comparison."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=Path("results/rv64"),
        help="directory containing musl/, uclibc/, and glibc/ results",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="write the report to this path instead of stdout",
    )
    args = parser.parse_args()

    try:
        report = build_report(args.results_dir)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(report, encoding="utf-8")
        else:
            sys.stdout.write(report)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

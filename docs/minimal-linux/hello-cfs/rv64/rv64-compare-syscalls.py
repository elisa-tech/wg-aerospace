#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare the observed RV64 cFS syscall sets for musl, uClibc, and glibc."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LIBCS = ("musl", "uclibc", "glibc")


def read_syscalls(path: Path) -> dict[int, tuple[str, int]]:
    """Read 'number name count' records from cfs-syscalls-used.txt."""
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
    details = ", ".join(
        f"{number} {names[number]}" for number in sorted(syscall_numbers)
    )
    return [f"{label}: {len(syscall_numbers)}", f"  {details or 'None'}"]


def build_report(results_dir: Path) -> str:
    records = {
        libc: read_syscalls(results_dir / libc / "cfs-syscalls-used.txt")
        for libc in LIBCS
    }

    names: dict[int, str] = {}
    for libc in LIBCS:
        for number, (name, _count) in records[libc].items():
            previous = names.setdefault(number, name)
            if previous != name:
                raise ValueError(
                    f"syscall {number} has conflicting names: {previous!r} and {name!r}"
                )

    sets = {libc: set(records[libc]) for libc in LIBCS}
    union = set.union(*(sets[libc] for libc in LIBCS))
    intersection = set.intersection(*(sets[libc] for libc in LIBCS))

    memberships = (
        ("Present in musl, uClibc, and glibc", ("musl", "uclibc", "glibc")),
        ("musl and uClibc only", ("musl", "uclibc")),
        ("musl and glibc only", ("musl", "glibc")),
        ("uClibc and glibc only", ("uclibc", "glibc")),
        ("musl only", ("musl",)),
        ("uClibc only", ("uclibc",)),
        ("glibc only", ("glibc",)),
    )

    lines = [
        "RV64 cFS syscall-set comparison",
        "Source: results/<libc>/cfs-syscalls-used.txt",
        "",
        f"Observed syscall union: {len(union)}",
        f"Observed syscall intersection: {len(intersection)}",
        "",
    ]

    partition_total = 0
    for label, members in memberships:
        if len(members) == 3:
            group = intersection
        else:
            group = {
                number
                for number in union
                if tuple(libc for libc in LIBCS if number in sets[libc]) == members
            }
        partition_total += len(group)
        lines.extend(format_group(label, group, names))
        lines.append("")

    if partition_total != len(union):
        raise ValueError(
            f"membership partition totals {partition_total}, but union has {len(union)}"
        )

    lines.append(f"Partition total: {partition_total}")
    return "\n".join(lines) + "\n"


def main() -> int:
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

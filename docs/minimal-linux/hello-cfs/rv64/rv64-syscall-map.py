#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Resolve an RV64 cFS ftrace inventory against the built kernel ABI table."""

from __future__ import annotations

import argparse
import collections
import re
from pathlib import Path


def active_rv64_abis(kernel_root: Path) -> set[str]:
    makefile = kernel_root / "arch/riscv/kernel/Makefile.syscalls"
    if not makefile.is_file():
        raise SystemExit(f"Missing RV64 syscall ABI declaration: {makefile}")

    # The RISC-V 64-bit syscall ABI starts with common and 64-bit entries.
    # The architecture Makefile adds ABI classes used by the generated table.
    abis = {"common", "64"}
    for line in makefile.read_text().splitlines():
        match = re.match(r"^\s*syscall_abis_64\s*\+=\s*(.*?)\s*$", line)
        if match:
            abis.update(match.group(1).split())

    return abis


def read_rv64_syscall_table(kernel_root: Path, abis: set[str]):
    table = kernel_root / "scripts/syscall.tbl"
    if not table.is_file():
        raise SystemExit(f"Missing kernel syscall table: {table}")

    mapping: dict[int, tuple[str, str, str]] = {}
    for line_number, line in enumerate(table.read_text().splitlines(), 1):
        fields = line.split()
        if len(fields) < 4 or not fields[0].isdigit():
            continue

        number, abi, name, entry = fields[:4]
        if abi not in abis or name in {"syscalls", "unused"}:
            continue

        nr = int(number)
        value = (abi, name, entry)
        previous = mapping.get(nr)
        if previous is not None and previous != value:
            raise SystemExit(
                f"Duplicate active RV64 syscall number {nr} at {table}:{line_number}: "
                f"{previous} vs {value}"
            )
        mapping[nr] = value

    if not mapping:
        raise SystemExit("No active RV64 syscall entries found in scripts/syscall.tbl")
    return mapping


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kernel-root", required=True, type=Path)
    parser.add_argument("--trace", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--libc", required=True, choices=("musl", "uclibc", "glibc"))
    args = parser.parse_args()

    kernel_root = args.kernel_root.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    abis = active_rv64_abis(kernel_root)
    kernel_map = read_rv64_syscall_table(kernel_root, abis)

    # ftrace prints: "sys_enter: NR <number> (<name>)". The number is the
    # primary key; the printed name is retained as observation metadata only.
    event_re = re.compile(r"sys_enter: NR\s+(\d+)(?:\s+\(([^)]+)\))?")
    counts: collections.Counter[int] = collections.Counter()
    observed_names: dict[int, set[str]] = collections.defaultdict(set)

    if not args.trace.is_file():
        raise SystemExit(f"Missing syscall trace: {args.trace}")

    for line in args.trace.read_text(errors="replace").splitlines():
        match = event_re.search(line)
        if not match:
            continue
        nr = int(match.group(1))
        counts[nr] += 1
        if match.group(2):
            observed_names[nr].add(match.group(2).strip())

    if not counts:
        raise SystemExit("No raw_syscalls:sys_enter records found in the trace")

    unresolved = sorted(set(counts) - set(kernel_map))
    if unresolved:
        raise SystemExit(
            "Observed syscall numbers missing from the active RV64 kernel ABI table: "
            + ", ".join(map(str, unresolved))
        )

    syscall_names = output_dir / "syscall-names.txt"
    syscall_counts = output_dir / "syscall-counts.txt"
    used_txt = output_dir / "cfs-syscalls-used.txt"
    used_names = output_dir / "cfs-syscalls-used.names"
    observed_tsv = output_dir / "rv64-observed-kernel-syscalls.tsv"

    syscall_names.write_text("".join(
        f"{nr} {kernel_map[nr][1]}\n" for nr in sorted(kernel_map)
    ))
    syscall_counts.write_text("".join(
        f"{nr} {counts[nr]}\n" for nr in sorted(counts)
    ))
    used_txt.write_text("".join(
        f"{nr:<4} {kernel_map[nr][1]:<24} {counts[nr]}\n"
        for nr in sorted(counts, key=lambda item: (-counts[item], item))
    ))
    used_names.write_text("".join(
        f"{name}\n" for name in sorted({kernel_map[nr][1] for nr in counts})
    ))

    with observed_tsv.open("w") as output:
        output.write(
            "NR\tABI\tKERNEL_NAME\tENTRY_POINT\tLIBC\tOBSERVED_NAMES\tCOUNT\n"
        )
        for nr in sorted(counts):
            abi, name, entry = kernel_map[nr]
            raw_names = ",".join(sorted(observed_names.get(nr, set())))
            output.write(
                f"{nr}\t{abi}\t{name}\t{entry}\t{args.libc}\t"
                f"{raw_names}\t{counts[nr]}\n"
            )

    print(f"Active RV64 ABIs: {', '.join(sorted(abis))}")
    print(f"Syscall entries in active RV64 ABI table: {len(kernel_map)}")
    print(f"Observed syscall numbers: {len(counts)}")
    print(f"Resolved against kernel table: {len(counts)}")
    print("Unresolved syscall numbers: 0")
    print(f"C library: {args.libc}")
    print(f"Saved: {used_txt}")
    print(f"Saved: {observed_tsv}")


if __name__ == "__main__":
    main()

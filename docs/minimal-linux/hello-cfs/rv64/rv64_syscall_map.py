#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Resolve an RV64 cFS ftrace inventory against the built kernel ABI table."""

from __future__ import annotations

import argparse
import collections
import re
from pathlib import Path


def active_rv64_abis(kernel_root: Path) -> set[str]:
    """Read the active 64-bit syscall ABI classes from the RISC-V kernel tree."""
    makefile = kernel_root / "arch/riscv/kernel/Makefile.syscalls"
    if not makefile.is_file():
        raise SystemExit(f"Missing RV64 syscall ABI declaration: {makefile}")

    # The RISC-V 64-bit syscall ABI starts with common and 64-bit entries.
    # The architecture Makefile adds ABI classes used by the generated table.
    abis = {"common", "64"}
    for line in makefile.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\s*syscall_abis_64\s*\+=\s*(.*?)\s*$", line)
        if match:
            abis.update(match.group(1).split())
    return abis


def read_rv64_syscall_table(
    kernel_root: Path, abis: set[str]
) -> dict[int, tuple[str, str, str]]:
    """Read active syscall number, ABI, name, and entry-point records."""
    table = kernel_root / "scripts/syscall.tbl"
    if not table.is_file():
        raise SystemExit(f"Missing kernel syscall table: {table}")

    mapping: dict[int, tuple[str, str, str]] = {}
    for line_number, line in enumerate(
        table.read_text(encoding="utf-8").splitlines(), 1
    ):
        fields = line.split()
        if len(fields) < 4 or not fields[0].isdigit():
            continue

        number, abi, name, entry = fields[:4]
        if abi not in abis or name in {"syscalls", "unused"}:
            continue

        syscall_number = int(number)
        value = (abi, name, entry)
        previous = mapping.get(syscall_number)
        if previous is not None and previous != value:
            raise SystemExit(
                f"Duplicate active RV64 syscall number {syscall_number} "
                f"at {table}:{line_number}: {previous} vs {value}"
            )
        mapping[syscall_number] = value

    if not mapping:
        raise SystemExit("No active RV64 syscall entries found in scripts/syscall.tbl")
    return mapping


def parse_args() -> argparse.Namespace:
    """Parse required kernel, trace, output-directory, and libc arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel-root", required=True, type=Path)
    parser.add_argument("--trace", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--libc", required=True, choices=("musl", "uclibc", "glibc"))
    return parser.parse_args()


def read_trace(
    trace_path: Path,
) -> tuple[collections.Counter[int], dict[int, set[str]]]:
    """Count syscall-entry events and retain names reported by the trace."""
    if not trace_path.is_file():
        raise SystemExit(f"Missing syscall trace: {trace_path}")

    event_re = re.compile(r"sys_enter: NR\s+(\d+)(?:\s+\(([^)]+)\))?")
    counts: collections.Counter[int] = collections.Counter()
    observed_names: collections.defaultdict[int, set[str]] = collections.defaultdict(
        set
    )

    for line in trace_path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = event_re.search(line)
        if not match:
            continue
        number = int(match.group(1))
        counts[number] += 1
        if match.group(2):
            observed_names[number].add(match.group(2).strip())

    if not counts:
        raise SystemExit("No raw_syscalls:sys_enter records found in the trace")
    return counts, dict(observed_names)


def validate_observed_syscalls(
    counts: collections.Counter[int], kernel_map: dict[int, tuple[str, str, str]]
) -> None:
    """Reject trace syscall numbers absent from the active kernel ABI table."""
    unresolved = sorted(set(counts) - set(kernel_map))
    if unresolved:
        numbers = ", ".join(map(str, unresolved))
        raise SystemExit(
            "Observed syscall numbers missing from the active RV64 kernel ABI table: "
            + numbers
        )


def write_observed_kernel_syscalls(
    path: Path,
    kernel_map: dict[int, tuple[str, str, str]],
    counts: collections.Counter[int],
    observed_names: dict[int, set[str]],
    libc: str,
) -> None:
    """Write observed syscall metadata and counts as a TSV inventory."""
    with path.open("w", encoding="utf-8") as output:
        output.write("NR\tABI\tKERNEL_NAME\tENTRY_POINT\tLIBC\tOBSERVED_NAMES\tCOUNT\n")
        for number in sorted(counts):
            abi, name, entry = kernel_map[number]
            raw_names = ",".join(sorted(observed_names.get(number, set())))
            output.write(
                f"{number}\t{abi}\t{name}\t{entry}\t{libc}\t"
                f"{raw_names}\t{counts[number]}\n"
            )


def write_output_files(
    output_dir: Path,
    kernel_map: dict[int, tuple[str, str, str]],
    counts: collections.Counter[int],
    observed_names: dict[int, set[str]],
    libc: str,
) -> tuple[Path, Path]:
    """Write syscall names, counts, used sets, and kernel mapping artifacts."""
    syscall_names = output_dir / "syscall-names.txt"
    syscall_counts = output_dir / "syscall-counts.txt"
    used_txt = output_dir / "cfs-syscalls-used.txt"
    used_names = output_dir / "cfs-syscalls-used.names"
    observed_tsv = output_dir / "rv64-observed-kernel-syscalls.tsv"

    syscall_names.write_text(
        "".join(f"{number} {kernel_map[number][1]}\n" for number in sorted(kernel_map)),
        encoding="utf-8",
    )
    syscall_counts.write_text(
        "".join(f"{number} {counts[number]}\n" for number in sorted(counts)),
        encoding="utf-8",
    )
    used_txt.write_text(
        "".join(
            f"{number:<4} {kernel_map[number][1]:<24} {counts[number]}\n"
            for number in sorted(counts, key=lambda item: (-counts[item], item))
        ),
        encoding="utf-8",
    )
    used_names.write_text(
        "".join(
            f"{name}\n" for name in sorted({kernel_map[number][1] for number in counts})
        ),
        encoding="utf-8",
    )

    write_observed_kernel_syscalls(
        observed_tsv, kernel_map, counts, observed_names, libc
    )
    return used_txt, observed_tsv


def print_summary(
    abis: set[str],
    kernel_map: dict[int, tuple[str, str, str]],
    counts: collections.Counter[int],
    libc: str,
    output_dir: Path,
) -> None:
    """Print inventory totals and the locations of the generated reports."""
    print(f"Active RV64 ABIs: {', '.join(sorted(abis))}")
    print(f"Syscall entries in active RV64 ABI table: {len(kernel_map)}")
    print(f"Observed syscall numbers: {len(counts)}")
    print(f"Resolved against kernel table: {len(counts)}")
    print("Unresolved syscall numbers: 0")
    print(f"C library: {libc}")
    print(f"Saved: {output_dir / 'cfs-syscalls-used.txt'}")
    print(f"Saved: {output_dir / 'rv64-observed-kernel-syscalls.tsv'}")


def main() -> None:
    """Resolve the observed trace and write the RV64 syscall inventory files."""
    args = parse_args()
    kernel_root = args.kernel_root.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    abis = active_rv64_abis(kernel_root)
    kernel_map = read_rv64_syscall_table(kernel_root, abis)
    counts, observed_names = read_trace(args.trace)
    validate_observed_syscalls(counts, kernel_map)
    write_output_files(output_dir, kernel_map, counts, observed_names, args.libc)
    print_summary(abis, kernel_map, counts, args.libc, output_dir)


if __name__ == "__main__":
    main()

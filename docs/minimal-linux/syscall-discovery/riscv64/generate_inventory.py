#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build and validate a native RV64 Linux syscall inventory."""

from __future__ import annotations

import argparse
import ast
import csv
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
METADATA = Path(os.environ.get("KERNEL_METADATA", str(BASE / "metadata")))
OUTPUT = Path(os.environ.get("OUTPUT_DIR", "/output"))
KERNEL = Path(os.environ.get("KERNEL_IMAGE", str(BASE / "Image")))
INITRAMFS = Path(os.environ.get("INITRAMFS_IMAGE", str(BASE / "initramfs.cpio.gz")))
QEMU = os.environ.get("QEMU_BIN", "qemu-system-riscv64")
BEGIN = "SYSCALL_KALLSYMS_BEGIN"
END = "SYSCALL_KALLSYMS_END"
SYSCALL_SYMBOL = re.compile(r"^__riscv_(?:compat_)?sys_[A-Za-z0-9_]+$")
DISPATCH = re.compile(
    r"\b__SYSCALL(?:_WITH_COMPAT|_COMPAT)?\s*\(\s*(\d+)\s*,\s*([A-Za-z_][A-Za-z0-9_]*)"
)
KALLSYMS = re.compile(r"^\s*([0-9a-fA-F]{8,16})\s+([A-Za-z?])\s+(\S+)")
SYSTEM_MAP = re.compile(r"^\s*([0-9a-fA-F]+)\s+([A-Za-z?])\s+(\S+)")


class InventoryError(RuntimeError):
    """Report invalid or unavailable syscall inventory inputs."""


def read_text(path: Path) -> str:
    """Read a UTF-8 text file and report filesystem errors consistently."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise InventoryError(f"Cannot read {path}: {exc}") from exc


def read_key_values(path: Path) -> dict[str, str]:
    """Read non-comment key/value pairs from a build metadata file."""
    values: dict[str, str] = {}
    for line in read_text(path).splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def config_value(config: str, name: str) -> str | None:
    """Return a Kconfig value, including an explicit ``n`` setting."""
    match = re.search(rf"^{re.escape(name)}=(.*)$", config, re.M)
    if match:
        return match.group(1).strip()
    if re.search(rf"^#\s+{re.escape(name)}\s+is not set$", config, re.M):
        return "n"
    return None


def validate_kernel_config(config: str) -> dict[str, str | None]:
    """Validate the configuration required for native RV64 inventory."""
    names = (
        "CONFIG_RISCV",
        "CONFIG_64BIT",
        "CONFIG_ARCH_RV64I",
        "CONFIG_ARCH_VIRT",
        "CONFIG_PROC_FS",
        "CONFIG_KALLSYMS",
        "CONFIG_KALLSYMS_ALL",
        "CONFIG_PRINTK",
        "CONFIG_TTY",
        "CONFIG_SERIAL_8250",
        "CONFIG_SERIAL_8250_CONSOLE",
        "CONFIG_BINFMT_ELF",
        "CONFIG_BINFMT_SCRIPT",
        "CONFIG_BLK_DEV_INITRD",
        "CONFIG_COMPAT",
        "CONFIG_RSEQ",
    )
    values = {name: config_value(config, name) for name in names}
    required = (
        "CONFIG_RISCV",
        "CONFIG_64BIT",
        "CONFIG_ARCH_RV64I",
        "CONFIG_ARCH_VIRT",
        "CONFIG_PROC_FS",
        "CONFIG_KALLSYMS",
        "CONFIG_PRINTK",
        "CONFIG_TTY",
        "CONFIG_SERIAL_8250",
        "CONFIG_SERIAL_8250_CONSOLE",
        "CONFIG_BINFMT_ELF",
        "CONFIG_BINFMT_SCRIPT",
        "CONFIG_BLK_DEV_INITRD",
    )
    missing = [name for name in required if values[name] != "y"]
    if missing:
        raise InventoryError(
            "Kernel config is missing required settings: " + ", ".join(missing)
        )
    if values["CONFIG_COMPAT"] != "n":
        raise InventoryError(
            "CONFIG_COMPAT must be explicitly disabled for native RV64 inventory"
        )
    return values


def eval_integer(node: ast.AST, macros: dict[str, str], stack: set[str]) -> int:
    """Evaluate the supported integer-expression subset used by UAPI macros."""
    if isinstance(node, ast.Expression):
        return eval_integer(node.body, macros, stack)
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return node.value
    if isinstance(node, ast.Name):
        return eval_macro(node.id, macros, stack)
    if isinstance(node, ast.UnaryOp) and isinstance(
        node.op, (ast.UAdd, ast.USub, ast.Invert)
    ):
        value = eval_integer(node.operand, macros, stack)
        if isinstance(node.op, ast.UAdd):
            return value
        return -value if isinstance(node.op, ast.USub) else ~value
    if isinstance(node, ast.BinOp):
        left = eval_integer(node.left, macros, stack)
        right = eval_integer(node.right, macros, stack)
        operations = {
            ast.Add: lambda: left + right,
            ast.Sub: lambda: left - right,
            ast.Mult: lambda: left * right,
            ast.FloorDiv: lambda: left // right,
            ast.Div: lambda: left // right,
            ast.LShift: lambda: left << right,
            ast.RShift: lambda: left >> right,
            ast.BitOr: lambda: left | right,
            ast.BitAnd: lambda: left & right,
            ast.BitXor: lambda: left ^ right,
        }
        for operator, operation in operations.items():
            if isinstance(node.op, operator):
                return operation()
    raise ValueError("unsupported syscall-number expression")


def eval_macro(
    name: str, macros: dict[str, str], stack: set[str] | None = None
) -> int:
    """Resolve a UAPI macro, detecting unknown and recursive definitions."""
    stack = set() if stack is None else stack
    if name not in macros:
        raise ValueError(f"unknown macro {name}")
    if name in stack:
        raise ValueError(f"recursive macro {name}")
    expression = re.sub(r"/\*.*?\*/|//.*$", "", macros[name]).strip()
    expression = re.sub(
        r"\b(0[xX][0-9A-Fa-f]+|[0-9]+)[uUlL]+\b", r"\1", expression
    )
    expression = re.sub(r"(?<!/)/(?!/)", "//", expression)
    stack.add(name)
    try:
        return eval_integer(ast.parse(expression, mode="eval"), macros, stack)
    finally:
        stack.remove(name)


def parse_uapi_syscalls(text: str) -> dict[int, list[str]]:
    """Parse native syscall numbers and names from the generated UAPI header."""
    macros: dict[str, str] = {}
    define = re.compile(r"^\s*#\s*define\s+(__NR[A-Za-z0-9_]*)\s+(.+?)\s*$")
    for line in text.splitlines():
        match = define.match(line)
        if match:
            macros[match.group(1)] = match.group(2)

    by_number: dict[int, list[str]] = defaultdict(list)
    excluded = {"__NR_arch_specific_syscall", "__NR_syscalls"}
    for macro in sorted(macros):
        if not macro.startswith("__NR_") or macro in excluded:
            continue
        name = macro[len("__NR_") :]
        if not name or name.startswith("3264_"):
            continue
        try:
            number = eval_macro(macro, macros)
        except (SyntaxError, ValueError, ZeroDivisionError) as exc:
            raise InventoryError(f"Cannot resolve {macro}: {exc}") from exc
        if number < 0:
            raise InventoryError(
                f"UAPI macro {macro} resolved to a negative syscall number"
            )
        by_number[number].append(name)

    result = {number: sorted(set(names)) for number, names in by_number.items()}
    if not result:
        raise InventoryError("No syscall numbers were parsed from unistd_64.h")
    return result


def parse_dispatch_table(text: str) -> dict[int, str]:
    """Parse syscall numbers and handlers from the generated dispatch header."""
    entries: dict[int, str] = {}
    for number_text, handler in DISPATCH.findall(text):
        number = int(number_text)
        previous = entries.get(number)
        if previous is not None:
            raise InventoryError(
                f"Duplicate dispatch entry for syscall {number}: "
                f"{previous} and {handler}"
            )
        entries[number] = handler
    if not entries:
        raise InventoryError("No native __SYSCALL entries were parsed")
    return entries


def wrapper_symbol(handler: str) -> str:
    """Convert a dispatch handler name to its native RISC-V wrapper symbol."""
    if handler.startswith("__riscv_"):
        return handler
    if handler.startswith("compat_sys_"):
        return "__riscv_compat_sys_" + handler[len("compat_sys_") :]
    if handler.startswith("sys_"):
        return "__riscv_" + handler
    return "__riscv_sys_" + handler


def handler_is_ni(handler: str | None) -> bool:
    """Return whether a dispatch handler is the not-implemented syscall stub."""
    return handler in {"sys_ni_syscall", "ni_syscall", "__riscv_sys_ni_syscall"}


def parse_symbol_map(text: str, pattern: re.Pattern[str]) -> dict[str, str]:
    """Parse symbol names and types from kallsyms or System.map text."""
    symbols: dict[str, str] = {}
    for line in text.splitlines():
        match = pattern.match(line)
        if match:
            _, symbol_type, name = match.groups()
            symbols.setdefault(name, symbol_type)
    return symbols


def extract_kallsyms(log: bytes, require_markers: bool = True) -> str:
    """Extract the marked kallsyms capture from a QEMU log or raw symbol file."""
    text = log.decode("utf-8", errors="replace").replace("\x00", "")
    start = text.find(BEGIN)
    if start >= 0:
        line_end = text.find("\n", start)
        end = text.find(END, line_end + 1) if line_end >= 0 else -1
        if line_end < 0 or end < 0:
            raise InventoryError("QEMU log contains an incomplete kallsyms capture")
        text = text[line_end + 1 : end]
    elif require_markers:
        raise InventoryError(f"QEMU log does not contain {BEGIN} and {END}")
    lines = [
        line.strip()
        for line in text.replace("\r", "").splitlines()
        if line.strip()
    ]
    if not lines:
        raise InventoryError("The kallsyms capture is empty")
    return "\n".join(lines) + "\n"


def parse_kallsyms(text: str) -> tuple[dict[str, str], int, int]:
    """Return RV64 syscall wrappers, record count, and unique symbol count."""
    runtime_symbols: dict[str, str] = {}
    all_symbols: set[str] = set()
    record_count = 0
    for line in text.splitlines():
        match = KALLSYMS.match(line)
        if not match:
            continue
        _, symbol_type, name = match.groups()
        record_count += 1
        all_symbols.add(name)
        if SYSCALL_SYMBOL.fullmatch(name):
            runtime_symbols.setdefault(name, symbol_type)
    return runtime_symbols, record_count, len(all_symbols)


def parse_cond_syscall_names(text: str) -> set[str]:
    """Extract syscall names appearing in conditional fallback declarations."""
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)
    names = re.findall(
        r"\bCOND_SYSCALL(?:_COMPAT)?\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        text,
    )
    result = set()
    for name in names:
        if name in {"name", "syscall", "nr"}:
            continue
        if name.startswith("compat_sys_"):
            name = name[len("compat_sys_") :]
        elif name.startswith("sys_"):
            name = name[len("sys_") :]
        result.add(name)
    return result


def fallback_name_candidates(handler: str) -> set[str]:
    """Return normalized names used to match a handler to COND_SYSCALL."""
    name = handler
    for prefix in ("__riscv_compat_sys_", "__riscv_sys_", "compat_sys_", "sys_"):
        if name.startswith(prefix):
            name = name[len(prefix) :]
            break
    candidates = {name}
    if name.endswith("64"):
        candidates.add(name[:-2])
    return candidates


def classify_dispatch_slot(
    number: int,
    handler: str | None,
    names: list[str],
    runtime_symbols: dict[str, str],
    cond_syscalls: set[str],
) -> tuple[dict[str, Any], dict[str, Any] | None, str | None, dict[str, Any] | None]:
    """Classify one dispatch slot and return its related evidence records."""
    symbol = wrapper_symbol(handler) if handler else ""
    symbol_type = runtime_symbols.get(symbol, "") if symbol else ""
    fallback_source = ""
    weak_entry = None
    expected_symbol = symbol if names and handler else None
    unnamed_entry = None

    if not names:
        status = "RESERVED"
        syscall_name = "reserved"
        if handler and not handler_is_ni(handler):
            unnamed_entry = {"nr": number, "handler": handler}
    else:
        syscall_name = names[0]
        if not handler:
            status = "UNRESOLVED"
        elif handler_is_ni(handler):
            status = "DEFAULT_FALLBACK"
            fallback_source = "sys_ni_syscall"
        elif symbol_type in {"W", "w"}:
            matched = sorted(fallback_name_candidates(handler) & cond_syscalls)
            status = "WEAK_FALLBACK"
            fallback_source = (
                "kernel/sys_ni.c:COND_SYSCALL" if matched else "weak-symbol"
            )
            weak_entry = {
                "nr": number,
                "syscall": syscall_name,
                "handler": handler,
                "kernel_symbol": symbol,
                "cond_syscall_match": matched[0] if matched else None,
            }
        elif symbol_type in {"T", "t"}:
            status = "IMPLEMENTED"
        else:
            status = "UNRESOLVED"

    row = {
        "nr": number,
        "syscall": syscall_name,
        "uapi_names": ",".join(names),
        "dispatch_handler": handler or "",
        "kernel_symbol": symbol,
        "symbol_type": symbol_type,
        "status": status,
        "fallback_source": fallback_source,
    }
    return row, weak_entry, expected_symbol, unnamed_entry


def build_inventory_details(
    dispatch: dict[int, str],
    uapi: dict[int, list[str]],
    state: dict[str, Any],
) -> dict[str, Any]:
    """Build inventory counts and reconciliation details."""
    counts = state["counts"]
    weak_entries = state["weak_entries"]
    weak_unmatched = [
        entry for entry in weak_entries if entry["cond_syscall_match"] is None
    ]

    return {
        "status_counts": dict(counts),
        "expected_dispatch_symbols": sorted(state["expected_symbols"]),
        "weak_fallbacks": {
            "count": len(weak_entries),
            "cond_syscall_matches": len(weak_entries) - len(weak_unmatched),
            "unmatched": weak_unmatched,
        },
        "named_unimplemented_syscalls": (
            counts["WEAK_FALLBACK"] + counts["DEFAULT_FALLBACK"]
        ),
        "unnamed_non_ni_dispatch_entries": state["unnamed_non_ni"],
        "dispatch_entry_count": len(dispatch),
        "dispatch_slot_count": max(dispatch) + 1,
        "uapi_number_count": len(uapi),
    }


def parse_inventory_rows(
    dispatch: dict[int, str],
    uapi: dict[int, list[str]],
    runtime_symbols: dict[str, str],
    cond_syscalls: set[str],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Correlate dispatch, UAPI, runtime and fallback data for every slot."""
    last_number = max([*dispatch.keys(), *uapi.keys()])
    rows: list[dict[str, Any]] = []
    state: dict[str, Any] = {
        "counts": Counter(),
        "weak_entries": [],
        "expected_symbols": set(),
        "unnamed_non_ni": [],
    }

    for number in range(last_number + 1):
        row, weak_entry, expected_symbol, unnamed_entry = classify_dispatch_slot(
            number,
            dispatch.get(number),
            uapi.get(number, []),
            runtime_symbols,
            cond_syscalls,
        )
        state["counts"][row["status"]] += 1
        rows.append(row)
        if weak_entry is not None:
            state["weak_entries"].append(weak_entry)
        if expected_symbol is not None:
            state["expected_symbols"].add(expected_symbol)
        if unnamed_entry is not None:
            state["unnamed_non_ni"].append(unnamed_entry)

    details = build_inventory_details(dispatch, uapi, state)
    return rows, details


def write_tsv(path: Path, rows: list[dict[str, Any]]) -> None:
    """Write the per-slot syscall inventory as a tab-separated file."""
    fields = (
        "nr",
        "syscall",
        "uapi_names",
        "dispatch_handler",
        "kernel_symbol",
        "symbol_type",
        "status",
        "fallback_source",
    )
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=fields, delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        for row in rows:
            output_row = dict(row)
            if not output_row["fallback_source"]:
                output_row["fallback_source"] = "-"
            writer.writerow(output_row)


def write_enabled_syscalls(path: Path, rows: list[dict[str, Any]]) -> list[str]:
    """Write unique syscall names classified as implemented with strong wrappers."""
    names = [row["syscall"] for row in rows if row["status"] == "IMPLEMENTED"]
    if any(not name or name == "reserved" for name in names):
        raise InventoryError("An implemented syscall is missing its UAPI name")
    if len(names) != len(set(names)):
        raise InventoryError("The enabled syscall list contains duplicate names")
    path.write_text("".join(f"{name}\n" for name in names), encoding="utf-8")
    return names


def metadata_file(metadata_dir: Path, name: str) -> Path:
    """Return a required metadata path or report that it is missing."""
    source = metadata_dir / name
    if not source.is_file():
        raise InventoryError(f"Required kernel metadata is missing: {source}")
    return source


def qemu_version(qemu_bin: str) -> str:
    """Return the first version line reported by the configured QEMU binary."""
    try:
        result = subprocess.run(
            [qemu_bin, "--version"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=10,
        )
        return result.stdout.splitlines()[0].strip() if result.stdout else "unknown"
    except (OSError, subprocess.SubprocessError) as exc:
        return f"unavailable: {exc}"


def run_qemu(qemu_bin: str, timeout: int, output_dir: Path) -> bytes:
    """Boot the diagnostic kernel and return its combined QEMU output."""
    if not KERNEL.is_file():
        raise InventoryError(f"Kernel Image not found: {KERNEL}")
    if not INITRAMFS.is_file():
        raise InventoryError(f"Initramfs image not found: {INITRAMFS}")

    command = [
        qemu_bin,
        "-machine",
        "virt",
        "-cpu",
        "rv64",
        "-m",
        "512M",
        "-smp",
        "1",
        "-nographic",
        "-monitor",
        "none",
        "-bios",
        "default",
        "-kernel",
        str(KERNEL),
        "-initrd",
        str(INITRAMFS),
        "-append",
        "console=ttyS0 earlycon=sbi rdinit=/init",
        "-no-reboot",
    ]
    try:
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        partial = exc.stdout or b""
        if isinstance(partial, str):
            partial = partial.encode("utf-8", errors="replace")
        (output_dir / "qemu-boot.log").write_bytes(partial)
        raise InventoryError(
            f"QEMU did not shut down within {timeout} seconds; see qemu-boot.log"
        ) from exc
    except OSError as exc:
        raise InventoryError(f"Cannot start {qemu_bin}: {exc}") from exc

    if result.returncode != 0:
        (output_dir / "qemu-boot.log").write_bytes(result.stdout)
        tail = result.stdout.decode("utf-8", errors="replace")[-2500:]
        raise InventoryError(f"QEMU exited with status {result.returncode}:\n{tail}")
    return result.stdout


def update_build_environment(path: Path, additions: dict[str, str]) -> None:
    """Merge runtime details into the build-environment key/value file."""
    values = read_key_values(path)
    values.update(additions)
    path.write_text(
        "".join(f"{key}={values[key]}\n" for key in sorted(values)),
        encoding="utf-8",
    )


def load_kernel_metadata(metadata_dir: Path) -> dict[str, Any]:
    """Load required build metadata and validate the effective kernel config."""
    names = (
        "System.map",
        "syscall_table_64.h",
        "unistd_64.h",
        "kernel_sys_ni.c",
        "kernel.config",
        "build-environment.txt",
    )
    files = {name: metadata_file(metadata_dir, name) for name in names}
    config_values = validate_kernel_config(read_text(files["kernel.config"]))
    build = read_key_values(files["build-environment.txt"])
    commit = build.get("kernel_commit", "")
    if not build.get("kernel_tag") or not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
        raise InventoryError(
            "build-environment.txt must contain the kernel tag and "
            "a 40-character commit"
        )
    return {"files": files, "config_values": config_values, "build": build}


def get_runtime_data(
    args: argparse.Namespace, build: dict[str, str]
) -> tuple[str, str]:
    """Return QEMU version and kallsyms text from QEMU or a supplied capture."""
    if args.kallsyms_file:
        raw_log = args.kallsyms_file.read_bytes()
        version_text = build.get("qemu_version", "not run")
        kallsyms_text = extract_kallsyms(raw_log, require_markers=False)
    else:
        version_text = qemu_version(QEMU)
        raw_log = run_qemu(QEMU, args.timeout, args.output)
        kallsyms_text = extract_kallsyms(raw_log)
    return version_text, kallsyms_text


def collect_kernel_inventory(
    kernel_metadata: dict[str, Any], kallsyms_text: str
) -> dict[str, Any]:
    """Parse kernel metadata and correlate dispatch entries with runtime symbols."""
    files = kernel_metadata["files"]
    dispatch = parse_dispatch_table(read_text(files["syscall_table_64.h"]))
    uapi = parse_uapi_syscalls(read_text(files["unistd_64.h"]))
    runtime_symbols, runtime_lines, runtime_unique = parse_kallsyms(kallsyms_text)
    if not runtime_symbols:
        raise InventoryError(
            "No native RV64 syscall wrapper symbols were found in kallsyms"
        )
    system_map = parse_symbol_map(read_text(files["System.map"]), SYSTEM_MAP)
    cond_syscalls = parse_cond_syscall_names(read_text(files["kernel_sys_ni.c"]))
    rows, details = parse_inventory_rows(
        dispatch, uapi, runtime_symbols, cond_syscalls
    )
    counts = Counter(row["status"] for row in rows)
    return {
        "rows": rows,
        "details": details,
        "counts": counts,
        "runtime_symbols": runtime_symbols,
        "runtime_lines": runtime_lines,
        "runtime_unique": runtime_unique,
        "system_map": system_map,
    }


def reconcile_symbols(inventory: dict[str, Any]) -> dict[str, Any]:
    """Compare dispatch wrapper symbols with runtime kallsyms and System.map."""
    expected_symbols = set(inventory["details"]["expected_dispatch_symbols"])
    runtime_symbols = inventory["runtime_symbols"]
    runtime_names = set(runtime_symbols)
    system_map = inventory["system_map"]
    system_map_names = set(system_map)
    matching_names = runtime_names & system_map_names
    mismatches = [
        {
            "symbol": name,
            "kallsyms_type": runtime_symbols[name],
            "system_map_type": system_map[name],
        }
        for name in sorted(matching_names)
        if runtime_symbols[name] != system_map[name]
    ]
    return {
        "expected_symbols": expected_symbols,
        "runtime_names": runtime_names,
        "runtime_only": sorted(runtime_names - expected_symbols),
        "missing_runtime": sorted(expected_symbols - runtime_names),
        "system_map_missing": sorted(runtime_names - system_map_names),
        "system_map_mismatches": mismatches,
        "system_map_compared": len(matching_names),
    }


def build_validation_checks(
    kernel_metadata: dict[str, Any],
    inventory: dict[str, Any],
    reconciliation: dict[str, Any],
    enabled_names: list[str],
) -> dict[str, bool]:
    """Evaluate architecture, inventory completeness, and symbol cross-checks."""
    config_values = kernel_metadata["config_values"]
    build = kernel_metadata["build"]
    details = inventory["details"]
    counts = inventory["counts"]
    weak_info = details["weak_fallbacks"]
    unnamed_non_ni = details["unnamed_non_ni_dispatch_entries"]
    dispatch_gaps = details["dispatch_slot_count"] - details["dispatch_entry_count"]
    native_rv64_config = all(
        (
            config_values["CONFIG_RISCV"] == "y",
            config_values["CONFIG_64BIT"] == "y",
            config_values["CONFIG_ARCH_RV64I"] == "y",
            config_values["CONFIG_ARCH_VIRT"] == "y",
            config_values["CONFIG_COMPAT"] == "n",
        )
    )
    enabled_list_valid = (
        len(enabled_names) == counts["IMPLEMENTED"]
        and all(enabled_names)
        and len(enabled_names) == len(set(enabled_names))
    )
    return {
        "native_rv64_config": native_rv64_config,
        "enabled_syscall_list_matches_inventory": enabled_list_valid,
        "kernel_commit_recorded": bool(
            re.fullmatch(r"[0-9a-fA-F]{40}", build["kernel_commit"])
        ),
        "dispatch_table_parsed": details["dispatch_entry_count"] > 0,
        "uapi_table_parsed": details["uapi_number_count"] > 0,
        "runtime_syscall_symbols_found": len(inventory["runtime_symbols"]) > 0,
        "no_unresolved_named_syscalls": counts["UNRESOLVED"] == 0,
        "all_dispatch_slots_explicit": dispatch_gaps == 0,
        "all_weak_wrappers_match_cond_syscall": not weak_info["unmatched"],
        "runtime_handlers_present": not reconciliation["missing_runtime"],
        "system_map_matches_kallsyms": (
            not reconciliation["system_map_missing"]
            and not reconciliation["system_map_mismatches"]
        ),
        "no_unnamed_non_ni_dispatch_entries": not unnamed_non_ni,
    }


def build_summary(
    kernel_metadata: dict[str, Any],
    inventory: dict[str, Any],
    report_fields: dict[str, Any],
    qemu_version_text: str,
) -> dict[str, Any]:
    """Create the JSON summary containing provenance and validation evidence."""
    build = kernel_metadata["build"]
    config_values = kernel_metadata["config_values"]
    details = inventory["details"]
    counts = inventory["counts"]
    reconciliation = report_fields["reconciliation"]
    enabled_names = report_fields["enabled_names"]
    weak_info = details["weak_fallbacks"]
    validation_checks = report_fields["validation_checks"]
    return {
        "architecture": "riscv64",
        "abi_scope": "native RV64 LP64D; CONFIG_COMPAT is disabled",
        "kernel": {
            "repository": build.get("kernel_repository", ""),
            "tag": build["kernel_tag"],
            "commit": build["kernel_commit"],
            "commit_date": build.get("kernel_commit_date", ""),
            "describe": build.get("kernel_describe", ""),
        },
        "kernel_sloc": build.get("kernel_sloc", ""),
        "config": config_values,
        "runtime": {
            "runtime_kallsyms_lines": inventory["runtime_lines"],
            "runtime_unique_symbols": inventory["runtime_unique"],
            "runtime_riscv_syscall_symbols": len(inventory["runtime_symbols"]),
            "qemu_version": qemu_version_text,
        },
        "enabled_syscalls": {
            "count": len(enabled_names),
            "file": "enabled-syscalls.txt",
            "definition": "IMPLEMENTED rows with strong runtime syscall wrappers",
        },
        "counts": {
            "parsed_dispatch_entries": details["dispatch_entry_count"],
            "dispatch_slots": details["dispatch_slot_count"],
            "uapi_syscall_numbers": details["uapi_number_count"],
            "IMPLEMENTED": counts.get("IMPLEMENTED", 0),
            "WEAK_FALLBACK": counts.get("WEAK_FALLBACK", 0),
            "DEFAULT_FALLBACK": counts.get("DEFAULT_FALLBACK", 0),
            "RESERVED": counts.get("RESERVED", 0),
            "UNRESOLVED": counts.get("UNRESOLVED", 0),
            "named_unimplemented_syscalls": details[
                "named_unimplemented_syscalls"
            ],
        },
        "weak_fallback_validation": weak_info,
        "dispatch_reconciliation": {
            "unique_kernel_symbols_in_native_dispatch": len(
                reconciliation["expected_symbols"]
            ),
            "runtime_only_wrapper_symbols": reconciliation["runtime_only"],
            "missing_runtime_handlers": reconciliation["missing_runtime"],
            "unnamed_non_ni_dispatch_entries": details[
                "unnamed_non_ni_dispatch_entries"
            ],
        },
        "system_map_cross_check": {
            "compared": reconciliation["system_map_compared"],
            "missing_from_system_map": reconciliation["system_map_missing"],
            "type_mismatches": reconciliation["system_map_mismatches"],
        },
        "validation": {
            "status": report_fields["validation_status"],
            "checks": validation_checks,
        },
    }


def build_report(
    kernel_metadata: dict[str, Any],
    inventory: dict[str, Any],
    qemu_version_text: str,
) -> dict[str, Any]:
    """Build validation results and the final machine-readable report."""
    rows = inventory["rows"]
    enabled_names = [
        row["syscall"] for row in rows if row["status"] == "IMPLEMENTED"
    ]
    reconciliation = reconcile_symbols(inventory)
    validation_checks = build_validation_checks(
        kernel_metadata, inventory, reconciliation, enabled_names
    )
    validation_status = "PASS" if all(validation_checks.values()) else "FAIL"
    report_fields = {
        "reconciliation": reconciliation,
        "enabled_names": enabled_names,
        "validation_checks": validation_checks,
        "validation_status": validation_status,
    }
    report_fields["summary"] = build_summary(
        kernel_metadata, inventory, report_fields, qemu_version_text
    )
    report_fields["qemu_version"] = qemu_version_text
    return report_fields


def write_results(
    output_dir: Path,
    kernel_metadata: dict[str, Any],
    inventory: dict[str, Any],
    report: dict[str, Any],
) -> None:
    """Write inventory, enabled names, summary, and reproducibility metadata."""
    metadata_files = kernel_metadata["files"]
    write_tsv(output_dir / "syscall-inventory.tsv", inventory["rows"])
    write_enabled_syscalls(output_dir / "enabled-syscalls.txt", inventory["rows"])
    (output_dir / "summary.json").write_text(
        json.dumps(report["summary"], indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (output_dir / "kernel.config").write_bytes(
        metadata_files["kernel.config"].read_bytes()
    )
    environment_output = output_dir / "build-environment.txt"
    environment_output.write_bytes(
        metadata_files["build-environment.txt"].read_bytes()
    )
    update_build_environment(
        environment_output,
        {
            "qemu_version": report["qemu_version"],
            "runtime_kallsyms_lines": str(inventory["runtime_lines"]),
            "runtime_riscv_syscall_symbols": str(
                len(inventory["runtime_symbols"])
            ),
        },
    )


def print_report(
    output_dir: Path,
    kernel_metadata: dict[str, Any],
    inventory: dict[str, Any],
    report: dict[str, Any],
) -> None:
    """Print the inventory counts and validation result for the run."""
    build = kernel_metadata["build"]
    details = inventory["details"]
    counts = inventory["counts"]
    print("\nRV64 syscall inventory")
    print(
        f"Kernel: {build.get('kernel_describe', build['kernel_tag'])} "
        f"({build['kernel_commit']})"
    )
    print(
        f"Dispatch slots: {details['dispatch_slot_count']}; "
        f"UAPI syscall numbers: {details['uapi_number_count']}"
    )
    for status in (
        "IMPLEMENTED",
        "WEAK_FALLBACK",
        "DEFAULT_FALLBACK",
        "RESERVED",
        "UNRESOLVED",
    ):
        print(f"{status:<20} {counts.get(status, 0)}")
    print(f"Results: {output_dir}")
    print(f"Validation: {report['validation_status']}")


def parse_arguments() -> argparse.Namespace:
    """Parse command-line options for the inventory generator."""
    parser = argparse.ArgumentParser(
        description="Build a native-RV64 syscall inventory"
    )
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--metadata", type=Path, default=METADATA)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--kallsyms-file", type=Path)
    return parser.parse_args()


def prepare_output_directory(output_dir: Path) -> None:
    """Create the output directory and reject pre-existing contents."""
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.iterdir()):
        raise InventoryError(
            f"Output directory is not empty; use a fresh directory: {output_dir}"
        )


def main() -> int:
    """Run syscall discovery, write results, and return a process exit status."""
    args = parse_arguments()
    try:
        if args.timeout <= 0:
            raise InventoryError("--timeout must be greater than zero")
        prepare_output_directory(args.output)
        kernel_metadata = load_kernel_metadata(args.metadata)
        qemu_version_text, kallsyms_text = get_runtime_data(
            args, kernel_metadata["build"]
        )
        (args.output / "runtime-kallsyms.txt").write_text(
            kallsyms_text, encoding="utf-8"
        )
        inventory = collect_kernel_inventory(kernel_metadata, kallsyms_text)
        report = build_report(kernel_metadata, inventory, qemu_version_text)
        write_results(args.output, kernel_metadata, inventory, report)
        print_report(args.output, kernel_metadata, inventory, report)
        if report["validation_status"] != "PASS":
            failed = [
                name
                for name, passed in report["validation_checks"].items()
                if not passed
            ]
            raise InventoryError("Validation failed: " + ", ".join(failed))
        return 0
    except (InventoryError, OSError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

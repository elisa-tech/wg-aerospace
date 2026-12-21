<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
# Native RV64 Linux syscall inventory

This experiment builds a diagnostic Linux kernel for native RV64, boots it under QEMU, captures the running kernel's syscall-related symbols, and correlates them with the native RISC-V syscall dispatch table and UAPI syscall numbers.

It inventories the syscall handlers present in one kernel build. It does **not** measure which syscalls a particular application or workload invokes.

## Scope and reference build

| Item | Value |
|---|---|
| Architecture | RISC-V 64-bit (`riscv64`) |
| ABI | Native RV64 LP64D |
| Compatibility ABI | Disabled (`CONFIG_COMPAT=n`) |
| Linux repository | `torvalds/linux` |
| Linux tag | `v7.3-rc5` |
| Linux commit | `72d3fcf802c45d00b300f25b848a93c3a2bd7c7e` |
| Commit date | `2026-09-27T13:55:01-07:00` |
| Build base | Ubuntu 24.04 |
| BusyBox | 1.38.0, statically linked for RV64 |
| QEMU | 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.20`) |
| Kernel SLOC | 566,375, reported by the pinned `kernel-sloc` helper |

The Dockerfile pins the kernel tag and verifies its resolved commit. The SLOC helper and BusyBox archive are pinned and checksum-verified.

## Kernel source trail

The inventory follows the kernel's syscall-table generation and dispatch path. The links below refer to the exact kernel commit used by the reference build.

| Linux source | Role in the syscall path |
|---|---|
| [`scripts/syscall.tbl`](https://github.com/torvalds/linux/blob/72d3fcf802c45d00b300f25b848a93c3a2bd7c7e/scripts/syscall.tbl) | Shared syscall definitions: number, ABI, name, native entry point and optional compatibility entry point. |
| [`arch/riscv/kernel/Makefile.syscalls`](https://github.com/torvalds/linux/blob/72d3fcf802c45d00b300f25b848a93c3a2bd7c7e/arch/riscv/kernel/Makefile.syscalls) | Selects the syscall ABI sets used for RISC-V 32-bit and 64-bit builds. |
| [`scripts/syscalltbl.sh`](https://github.com/torvalds/linux/blob/72d3fcf802c45d00b300f25b848a93c3a2bd7c7e/scripts/syscalltbl.sh) | Generates a syscall-table header and emits `sys_ni_syscall` entries for gaps in the selected table. |
| [`arch/riscv/kernel/syscall_table.c`](https://github.com/torvalds/linux/blob/72d3fcf802c45d00b300f25b848a93c3a2bd7c7e/arch/riscv/kernel/syscall_table.c) | Builds the RISC-V `sys_call_table`; initializes entries to the not-implemented handler before including the generated table. |
| [`kernel/sys_ni.c`](https://github.com/torvalds/linux/blob/72d3fcf802c45d00b300f25b848a93c3a2bd7c7e/kernel/sys_ni.c) | Defines `sys_ni_syscall` and conditional weak fallback wrappers such as `COND_SYSCALL`. |

For the native 64-bit build, `arch/riscv/kernel/Makefile.syscalls` selects the `riscv`, `rlimit` and `memfd_secret` ABI sets. The common table is filtered through these ABI selections when the kernel generates its headers.

The generated headers consumed by this experiment are:

- `arch/riscv/include/generated/asm/syscall_table_64.h`: native dispatch entries.
- `arch/riscv/include/generated/uapi/asm/unistd_64.h`: UAPI syscall-number definitions.

The Python inventory parses these generated headers rather than independently reimplementing the kernel's syscall-table generation rules. It also reads `kernel/sys_ni.c`, the link-time `System.map`, and the runtime symbol capture. The source links explain where the generated data comes from and provide reviewers with a path to audit it.

## Configuration

`kernel.config.baseline` is the checked-in starting configuration. It is **not** a syscall-number list and does not directly define the inventory. It establishes the initial Kconfig feature selection used to build the diagnostic kernel.

The Dockerfile copies it to the kernel tree as `.config`, applies the experiment-specific settings, and runs `make olddefconfig` to resolve Kconfig dependencies and defaults. The resulting `kernel.config` in the output directory is the effective configuration used for the build.

The build enables procfs, kallsyms, the serial console, ELF and script execution, and initramfs support. It disables `CONFIG_COMPAT` so the report covers the native RV64 ABI only. The effective configuration, rather than the baseline alone, is what determines which configuration-dependent syscall implementations are linked.

For example, the reference configuration has `CONFIG_RSEQ=n`. The inventory reports the corresponding weak fallback in this build. A different Kconfig selection may change that result.

Keep both files when reviewing an experiment:

- `kernel.config.baseline`: the reproducible starting profile committed with this experiment.
- `kernel.config`: the resolved configuration actually used to compile the kernel.

## Method

1. Fetch the pinned Linux source and verify the resolved commit.
2. Copy `kernel.config.baseline` to `.config`, apply the diagnostic settings, and run `make olddefconfig`.
3. Build the RV64 kernel and retain its `System.map`, generated syscall headers, effective configuration and `kernel/sys_ni.c`.
4. Build a static RV64 BusyBox and package it with `/init` in a gzip-compressed initramfs.
5. Boot the kernel on QEMU's `virt` machine (`rv64`, one RISC-V hardware thread, 512 MiB) and capture `/proc/kallsyms` from the guest.
6. Parse the generated native RV64 dispatch table and UAPI syscall-number header.
7. Correlate dispatch handlers with runtime wrapper symbols and compare the runtime symbol names/types with `System.map`.
8. Compare weak runtime wrappers with `COND_SYSCALL` declarations in `kernel/sys_ni.c`.
9. Classify every dispatch slot and write the TSV inventory and JSON summary.

The evidence has different roles. The generated headers describe the build's dispatch and UAPI mappings. `/proc/kallsyms` shows symbols in the running image, while `System.map` provides the link-time symbol map for comparison.

The `COND_SYSCALL` scan is a source-text cross-check. The runtime weak symbol is the evidence that the weak wrapper is actually linked.

The source scan does not evaluate C preprocessor conditions. It should not be treated as proof that a source branch was active by itself.
## Classification

| Status | Meaning |
|---|---|
| `IMPLEMENTED` | A named native dispatch entry resolves to a strong runtime syscall wrapper. |
| `WEAK_FALLBACK` | A named entry resolves to a weak runtime wrapper. The source scan is used to corroborate its conditional fallback definition. |
| `DEFAULT_FALLBACK` | A named entry dispatches directly to `sys_ni_syscall`. |
| `RESERVED` | An unnamed dispatch slot resolves to the not-implemented handler. |
| `UNRESOLVED` | The handler could not be established from the available dispatch and runtime information. |

In `syscall-inventory.tsv`, `-` in `fallback_source` means that no fallback source applies. This keeps the final TSV column explicit without trailing tab characters.

## Build and run

Run these commands from the repository root. Use an empty output directory for each run.

Build the image:

```sh
docker build --progress=plain \\
  -f docs/minimal-linux/syscall-discovery/riscv64/Dockerfile \\
  -t syscall-discovery-rv64 .
```

Create and check the output directory:

```sh
RESULTS="$HOME/syscall-discovery-results"
mkdir -p "$RESULTS"

test -z "$(find "$RESULTS" -mindepth 1 -maxdepth 1 -print -quit)" || {
  echo "Output directory must be empty: $RESULTS" >&2
  exit 1
}
```

Run the experiment:

```sh
docker run --rm \\
  --user "$(id -u):$(id -g)" \\
  --name syscall-discovery-rv64 \\
  -v "$RESULTS:/output" \\
  syscall-discovery-rv64
```

The container exits after QEMU has captured the guest symbols and shut down. Results are written to `/output`.

## Reference results

The recorded run with the revision and configuration above produced:

| Measurement | Result |
|---|---:|
| Native dispatch slots | 473 |
| UAPI syscall numbers | 329 |
| `IMPLEMENTED` | 241 |
| `WEAK_FALLBACK` | 86 |
| `DEFAULT_FALLBACK` | 2 |
| `RESERVED` | 144 |
| `UNRESOLVED` | 0 |
| Named unimplemented syscalls | 88 |
| Runtime RV64 syscall wrapper symbols | 330 |
| Runtime kallsyms records | 17,536 |
| Unique runtime kernel symbols | 16,247 |

The classifications account for all native dispatch slots: `241 + 86 + 2 + 144 + 0 = 473`.

### Cross-checks

- All 473 dispatch slots were parsed explicitly.
- All 86 weak wrappers matched a `COND_SYSCALL` declaration in the source scan.
- All 330 runtime syscall wrapper symbols were present in `System.map`, with no symbol-type mismatches.
- No native dispatch handler was missing from runtime kallsyms.
- No named syscall was unresolved.
- Two additional generic runtime wrappers, `__riscv_sys_getdents` and `__riscv_sys_sendfile`, were not selected by the native dispatch table and are not counted as additional native syscall entries.
- All 11 inventory validation checks passed.

## Output files

The experiment generates the following files in its output directory:

| File | Description |
|---|---|
| `enabled-syscalls.txt` | One name per line for each `IMPLEMENTED` syscall with a strong runtime wrapper; used as the Task D comparison list. |
| `syscall-inventory.tsv` | Per-dispatch-slot syscall number, names, handler, symbol type and classification. |
| `summary.json` | Counts, provenance, reconciliation results and validation status. |
| `runtime-kallsyms.txt` | Runtime symbol capture from the guest. |
| `qemu-boot.log` | Guest boot and kallsyms capture log. |
| `kernel.config` | Effective kernel configuration used for the build. |
| `System.map` | Kernel link-time symbol map. |
| `syscall_table_64.h` | Generated native RV64 syscall dispatch table. |
| `unistd_64.h` | Generated native RV64 UAPI syscall-number definitions. |
| `kernel_sys_ni.c` | Kernel conditional/default not-implemented syscall definitions used for cross-checking. |
| `build-environment.txt` | Kernel, BusyBox, SLOC helper and QEMU provenance. |

## Versioned Task D input

The only generated result committed with this experiment is:

- `results/v7.3-rc5/enabled-syscalls.txt`: the 241 syscall names classified as `IMPLEMENTED` for this native RV64 kernel configuration. It provides the kernel-side syscall list for comparison in Task D.

The detailed evidence and intermediate files are generated in the output directory during execution but are not committed. These include `syscall-inventory.tsv`, `summary.json`, `runtime-kallsyms.txt`, `kernel.config`, `build-environment.txt`, `qemu-boot.log`, `System.map` and generated syscall headers.

These files can be regenerated by running the experiment. Keeping them out of the repository avoids committing large runtime dumps and reproducible build artifacts.

## Limitations

- This is a static inventory of the selected kernel build, not a trace of syscalls invoked by cFS or another application.
- A weak fallback describes the linked weak-wrapper state for this configuration; it does not imply that the syscall is exercised by a workload.
- Results depend on the kernel revision, configuration, architecture and ABI. Different settings can change the inventory.
- Compatibility syscalls are outside the scope of this native-only build.

<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Hello cFS: architecture comparison

This document compares the recorded Step 0 cFS baselines. The standalone
[ARM64 analysis](./HelloCFS.md) and [RV64 analysis](./HelloCFS-RV64.md)
contain the build and validation procedures, measurements, and provenance.

## Baseline scope

Both baselines build Linux `v7.3-rc5` and cFS commit
`1ca3a956d05348d2dce22447fa5eda74ddd89a55`, run a statically linked
`core-cpu1` as PID 1 on QEMU `virt`, and use Bootlin musl toolchains for the
recorded cFS builds. Both report that cFS reaches the operational state.

The targets and configurations are not identical: ARM64 uses a Cortex-A57
CPU and PL011 console; RV64 uses RV64GC/LP64D, OpenSBI, and an 8250 console.
The kernel and cFS toolchains target different architectures, and kernel
configuration and cFS build presets also differ. These results characterize
the recorded builds, not the instruction sets in isolation.

## Recorded footprint

Measurements are reproduced from the two analyses. SLOC refers to source lines
as measured by the recorded `kernel-sloc` reports.

| Step 0 measurement | ARM64 | RV64 |
| ------------------ | ----: | ---: |
| cFS DWARF linked SLOC | 31,342 | 30,575 |
| cFS compiled source SLOC | 74,480 | 74,480 |
| Raw static ELF size | 2,696,256 bytes | 2,926,392 bytes |
| Stripped static ELF size | 911,232 bytes | 890,888 bytes |
| Initramfs archive size | 1,018,578 bytes | 1,085,430 bytes |
| Kernel DWARF linked SLOC | 203,682 | 162,872 |
| Kernel compiled source SLOC | 538,768 | 518,833 |
| Raw kernel Image size | 4,562,952 bytes | 2,938,368 bytes |
| Compressed kernel Image.gz size | 1,865,171 bytes | 1,456,090 bytes |

These are individual recorded builds, not performance or timing benchmarks.
Compiler choices, configuration, workload packaging, and measurement inputs
can affect footprint and SLOC. Equal SLOC counts do not establish identical
compiled code. Rebuild and record both environments before drawing conclusions
about changes over time.

## Syscall discovery

The ARM64 analysis includes Step 1 traces for musl, uClibc-ng, and glibc.
RV64 currently has a Step 0 baseline only, so no cross-architecture syscall
comparison is available. Any future comparison must identify the libc,
workload, trace window, and architecture-specific tracing method. Dynamic
traces show only exercised paths, not a complete syscall requirement.

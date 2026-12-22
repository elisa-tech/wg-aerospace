# Hello cFS Artifacts & Dockerfiles

<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->

This directory contains the user-space sources and dedicated step Dockerfiles
for evaluating NASA Core Flight System (cFS) directly as PID 1:

- `Dockerfile.step0-cfs-baseline` — ARM64 Step 0: Initial cFS flight workload baseline (POSIX timers, mqueues, UDP socket)
- `Dockerfile.step1-cfs-prune` — ARM64 Step 1: Syscall discovery for cFS via the QEMU GDB stub, run per C library (`--build-arg LIBC=musl|uclibc|glibc`)
- [rv64/](./rv64/README.md) — RV64 Step 0 baseline artifacts
- `core-cfs.c` — Minimal PID 1 cFS application loop

For build, test, and measurement instructions and recorded observations, see
the standalone [ARM64 analysis](../HelloCFS.md) and
[RV64 analysis](../HelloCFS-RV64.md). The
[architecture comparison](../HelloCFS-ArchitectureComparison.md) compares
their recorded baselines.

# Max Coverage Multi-Suite Artifacts & Utilities

<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->

This directory contains the user-space harness, test corpus, host-side analysis scripts, and step Dockerfiles for the [Maximizing Kernel Coverage with Open-Source Test Suites](../MaxCoverageMultiSuite.md) walkthrough:

- `Dockerfile.step0-gcov-baseline` — Step 0: GCOV `tinyconfig` baseline exploration (Sections 3–7), built and run end to end like the Hello Init step images
- `Dockerfile.step1-gcov-pruned` — Step 1: the same harness after the Section 8 deadweight prune
- `corpus.syz` — Pinned Syzkaller test corpus for Stage 3 targeted syscall execution
- `init-maxcoverage.c` — Multi-stage sequential execution PID 1 test harness and base64 GCOV snapshot emitter
- `reconstruct_stage.py` — Host-side utility to extract checkpoint archives and run `gcov --json-format`
- `subsystem_table.py` — Partitions the cumulative per-stage coverage by top-level source directory (the Section 6 table)
- `diff_gcov.py` — Host-side differential analysis script to compute cumulative and per-stage coverage deltas (`MAXCOV_STAGES` selects other stage names)
- `audit_unreached.py` — Static/dynamic auditing script to identify unreached functions and candidate pruning targets
- `Dockerfile.cfs-gcov` — The same method applied to the Hello cFS workload: GCOV kernel, static cFS, five phase checkpoints, gated on `cfs-expected-log.txt` (Section 11)
- `init-cfs-gcov.c` — PID 1 harness for the cFS run: process-control stage, cFS startup, steady state, UDP ground commands
- `gcov_checkpoint.h` — Shell-free checkpoint emitter (open/read/write only), for rootfs images with no shell
- `cfs-expected-log.txt` — Console strings that must appear for a cFS GCOV run to count
- `stage_delta.py` — Per-file kernel lines one stage adds over another; also compares one stage across two runs
- `run_maxcoverage.sh` — Host-side automation runner (builds from an existing `../../../linux` tree; the Dockerfiles above are the self-contained alternative)

For complete configuration, execution workflows, and differential coverage tables, see **[Maximizing Kernel Coverage with Open-Source Test Suites](../MaxCoverageMultiSuite.md)**.

<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->
<!-- markdownlint-disable MD013 -->

# Maximizing Kernel Coverage with Open-Source Test Suites

_stress-ng, Syzkaller & GCOV — a worked example of applying the
[kernel-minimization](../SoftwareMinimization.md) coverage concepts._

This is a worked example that extends the baseline practice walkthrough in
[Hello Init (Practice)](./HelloInit.md). Where that document measures the
reachability of individual syscalls, this one maximizes **whole-kernel**
structural coverage by driving complementary open-source test suites under a
GCOV-instrumented kernel and auditing what remains unreached. Read
[Hello Init (Practice)](./HelloInit.md) first for the build/boot/measure
mechanics this example relies on.

While individual probes (such as `read()` or `socket()`) measure the reachability
of isolated system calls, maximizing overall kernel coverage requires executing
complementary test suites across different execution layers and capturing
system-wide execution across boot paths, kernel daemon threads, interrupts, and
user processes.

## Workflow at a Glance

One Docker build runs the whole pipeline. The guest boots a GCOV-instrumented
kernel, a PID 1 harness runs four workload stages, and after each stage it
writes the kernel's GCOV counters to the serial console as a checkpoint. The
build then rebuilds a per-unit coverage inventory from each checkpoint on the
host and reports what each stage added and what no stage reached.

```mermaid
sequenceDiagram
    autonumber
    actor R as Reader
    participant D as Docker build
    participant G as GCOV kernel in QEMU
    participant H as PID 1 harness
    participant L as Serial log
    participant A as Host analysis scripts

    R->>D: docker build Dockerfile.step0-gcov-baseline
    D->>D: build GCOV tinyconfig kernel, record DWARF SLOC
    D->>D: stage Alpine rootfs, stress-ng, Syzkaller reproducer
    D->>G: boot one vCPU with the initramfs
    G->>H: run /init as PID 1
    loop Stages 0 to 3
        Note over H: boot self-tests, proc and sys traversal,<br/>stress-ng classes, Syzkaller reproducer
        H->>G: run the stage workload
        H->>G: read /sys/kernel/debug/gcov counters
        H->>L: base64 checkpoint between START and END markers
    end
    H->>L: All test stages complete, or HARNESS INCOMPLETE
    D->>L: poll for the final line, then stop QEMU
    D->>A: extract one archive per stage from the log
    A->>A: place each gcda beside its gcno, run gcov to JSON per unit
    A->>A: diff_gcov: cumulative executed lines and per-stage new lines
    A->>A: subsystem_table and audit_unreached against linked DWARF lines
    A-->>R: coverage-progression, subsystem-table, unreached-ranking
    Note over R,A: Section 8 turns the unreached list into Kconfig pruning,<br/>and Dockerfile.step1-gcov-pruned repeats this flow on the pruned kernel
```

Section 11 reuses the same checkpoint and analysis steps with NASA cFS as the
workload.

## Table of Contents

- [Workflow at a Glance](#workflow-at-a-glance)
- [Prerequisites and Environment](#prerequisites-and-environment)
- [1. Test Methodologies & Coverage Complementarity](#1-test-methodologies--coverage-complementarity)
- [2. Higher-Altitude Levers & Untried Coverage Extensions](#2-higher-altitude-levers--untried-coverage-extensions)
- [3. Step 0 Build: GCOV `tinyconfig` Kernel](#3-step-0-build-gcov-tinyconfig-kernel)
  - [3.1 Build](#31-build)
  - [3.2 Test](#32-test)
  - [3.3 Measure](#33-measure)
- [4. Step 0 Test: Rootfs Assembly & Multi-Stage Boot](#4-step-0-test-rootfs-assembly--multi-stage-boot)
  - [4.1 Build](#41-build)
  - [4.2 Test](#42-test)
  - [4.3 Measure](#43-measure)
- [5. Step 0 Measure: Checkpoint Extraction & Differential Analysis](#5-step-0-measure-checkpoint-extraction--differential-analysis)
  - [5.1 Build](#51-build)
  - [5.2 Test](#52-test)
  - [5.3 Measure](#53-measure)
- [6. Measured Multi-Stage Progression & Differential Table (tinyconfig)](#6-measured-multi-stage-progression--differential-table-tinyconfig)
- [7. Identifying Uncovered Built Areas & Pruning Candidates](#7-identifying-uncovered-built-areas--pruning-candidates)
  - [7.1 How `.gcda` Files and DWARF SLOC Complement Each Other](#71-how-gcda-files-and-dwarf-sloc-complement-each-other)
  - [7.2 Methods for Auditing Uncovered Code](#72-methods-for-auditing-uncovered-code)
  - [7.3 High-Impact Linked Unreached Targets (tinyconfig Audit)](#73-high-impact-linked-unreached-targets-tinyconfig-audit)
  - [7.4 Connecting Findings to Kconfig Pruning](#74-connecting-findings-to-kconfig-pruning)
  - [7.5 Can More Coverage Be Driven? (Gap → Tool Mapping)](#75-can-more-coverage-be-driven-gap--tool-mapping)
- [8. Iterative Kconfig Pruning & Post-Minimization Coverage Impact](#8-iterative-kconfig-pruning--post-minimization-coverage-impact)
  - [8.0 Step 1 Build, Test, Measure](#80-step-1-build-test-measure)
  - [8.1 Post-Pruning Multi-Stage Coverage Progression](#81-post-pruning-multi-stage-coverage-progression)
  - [8.2 Next Iteration Targets for Further Minimization](#82-next-iteration-targets-for-further-minimization)
- [9. Cross-Reference with Research Configurations & Advanced Minimization Targets](#9-cross-reference-with-research-configurations--advanced-minimization-targets)
  - [9.1 Advanced Research-Backed Pruning Recipe](#91-advanced-research-backed-pruning-recipe)
  - [9.2 Macro Minimization & Coverage Progression Across Configurations](#92-macro-minimization--coverage-progression-across-configurations)
- [10. Measurement Environment, Core Count & Timing Record](#10-measurement-environment-core-count--timing-record)
- [11. Applying the Method to a Flight Workload (cFS)](#11-applying-the-method-to-a-flight-workload-cfs)
  - [11.1 What Changed From the Alpine Walkthrough](#111-what-changed-from-the-alpine-walkthrough)
  - [11.2 Build, Test, Measure](#112-build-test-measure)
  - [11.3 Recorded Results](#113-recorded-results)
  - [11.4 Attribution Limits and Next Steps](#114-attribution-limits-and-next-steps)
- [12. References & Navigation](#12-references--navigation)

## Prerequisites and Environment

This example is Dockerfile-driven, like [Hello Init](./HelloInit.md#2-environment).
Two step Dockerfiles in [docs/minimal-linux/max-coverage/](./max-coverage/README.md)
encapsulate the whole pipeline — toolchain (`ubuntu:24.04`,
`gcc-aarch64-linux-gnu`, `qemu-system-arm`, Go for the pinned Syzkaller host
tool), kernel checkout, GCOV build, rootfs assembly (Alpine + stress-ng + real
Syzkaller reproducer), the single-core QEMU run, host-side checkpoint
reconstruction, and the differential coverage report. Run them from the
repository root:

- `docs/minimal-linux/max-coverage/Dockerfile.step0-gcov-baseline` — Sections
  3–7: the GCOV `tinyconfig` baseline exploration.
- `docs/minimal-linux/max-coverage/Dockerfile.step1-gcov-pruned` — Section 8:
  the same harness after the deadweight prune.

**Prerequisites**

- Docker with BuildKit, network access to `git.kernel.org`, `github.com`,
  `raw.githubusercontent.com`, and `dl-cdn.alpinelinux.org` during the build,
  and free space for two images of about 4.5 GB each plus the BuildKit cache.
  Check them before the first build:

  ```sh
  docker version --format 'client {{.Client.Version}}, server {{.Server.Version}}'
  docker buildx version
  df -h "$(docker info --format '{{.DockerRootDir}}')" .
  ```

- Read [Hello Init (Practice)](./HelloInit.md) first for the build, boot, and
  measure mechanics, and the
  [Measurement Denominators](./HelloInit.md#measurement-denominators-and-sloc-accounting)
  it defines.
- Budget time: on a 22-core host the guest run takes about 8–9 minutes and
  a whole step build 11–12 minutes with warm kernel layers (see
  [Section 10](#10-measurement-environment-core-count--timing-record)); a cold
  build adds the kernel build, Syzkaller, and package downloads. The guest boot
  inside the build is stopped at the final harness line, with a 20-minute
  backstop.

**Customizing build arguments.** Override defaults with `--build-arg`:

| Build Argument       | Default Value                                                                                              | Description                                                                          |
| :------------------- | :--------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------- |
| `BASE_IMAGE`         | `ubuntu:24.04`                                                                                             | Host base image providing the cross toolchain, QEMU, gcov, and Go                    |
| `KERNEL_REPO`        | `https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux-stable.git`                                  | Upstream or custom kernel Git repository                                             |
| `KERNEL_TAG`         | `v7.3-rc5`                                                                                                 | Pinned kernel release tag                                                            |
| `SLOC_HELPER_URL`    | Pinned `scripts/kernel-sloc` raw URL (see the Dockerfile)                                                  | Download location of the measurement helper                                          |
| `SLOC_HELPER_SHA256` | SHA-256 recorded in [Hello Init Section 7.1](./HelloInit.md#71-experiment-artifacts-and-provenance-anchor) | Expected helper checksum; the build fails on a mismatch                              |
| `ALPINE_VER`         | `3.20.3`                                                                                                   | Alpine minirootfs release; its published `.sha256` is verified                       |
| `ALPINE_BRANCH`      | `v3.20`                                                                                                    | Alpine branch for the `stress-ng` package and its shared-library dependencies        |
| `SYZKALLER_REPO`     | `https://github.com/google/syzkaller`                                                                      | Syzkaller repository                                                                 |
| `SYZKALLER_COMMIT`   | `432c00775d20929a96fd4987f9ef01a50e6fd277`                                                                 | Pinned Syzkaller commit; it needs Go 1.26.0 or newer (`GOTOOLCHAIN=auto` fetches it) |

Each image builds its kernel inside its own layers, so separate `docker build`
runs never share kernel state (the isolation requirement in
[Testing Steering Notes](./TestingSteeringNotes.md#1-how-to-use-these-notes)).
The build **fails** if a GCOV prerequisite is dropped, a stage checkpoint is
missing or not a valid archive, the runtime unit inventory changes between
stages, or the coverage denominator is zero. It does **not** fail on stress-ng
stressor failures: those are expected on this minimal kernel and are recorded,
not gated (see [Section 6](#6-measured-multi-stage-progression--differential-table-tinyconfig)).

The detailed mechanics each Dockerfile automates are documented in
[Section 3](#3-step-0-build-gcov-tinyconfig-kernel) (build),
[Section 4](#4-step-0-test-rootfs-assembly--multi-stage-boot) (rootfs and boot),
and [Section 5](#5-step-0-measure-checkpoint-extraction--differential-analysis)
(reconstruction and measurement). Read them to adapt the run; use the
Dockerfiles to reproduce it.

> **Interactive Debugging Console & Bind-Mounting Local Sources:**
> Each image keeps the kernel tree (`/workspace/linux`, with `.config`,
> `vmlinux`, `linked.json`, and the reconstructed `stage*` inventories), the
> staged `rootfs-alpine`, the serial log `qemu-gcov.log`, and the harness
> scripts (`/workspace/src`). To inspect them instead of printing the metrics:
>
> ```sh
> docker run --rm -it --entrypoint bash maxcov-step0
> ```
>
> To iterate on a host Linux clone, bind-mount it over `/workspace/linux`. Pass
> `--user` so files created in the mounted tree stay owned by you, and note that
> the mounted tree replaces the image's build outputs, so rebuild `Image` and
> `linked.json` before reconstructing:
>
> ```sh
> docker run --rm -it --user "$(id -u):$(id -g)" \
>     -v "$(pwd)/linux:/workspace/linux" --entrypoint bash maxcov-step0
> ```
>
> Do not point two containers at the same mounted tree at the same time; see
> [Testing Steering Notes](./TestingSteeringNotes.md#1-how-to-use-these-notes).

The host-side runner [`run_maxcoverage.sh`](./max-coverage/run_maxcoverage.sh)
is an unpinned alternative that builds from an existing `linux` tree in the
repository root with the host toolchain. It was not re-run in the 2026-11-12
validation pass and does not carry the Dockerfiles' library and checkpoint
guards; the Dockerfiles are the self-contained, recorded path.

## 1. Test Methodologies & Coverage Complementarity

Combining multiple test tools creates a unified, layered verification harness where
each tool activates distinct code paths:

- **In-Kernel Boot Self-Tests:** Internal API validation, locking primitives (mutexes,
  spinlocks, rwsems), data structures (xarray, maple tree, rhashtable), and atomic ops
  exercised automatically during kernel boot initcalls.
- **Pseudo-Filesystem (`/proc` & `/sys`) Traversal:** Recursive reads across
  all exported pseudo-files and kobject attributes, exercising thousands of `seq_file`
  show handlers and subsystem attribute callbacks.
- **stress-ng (Throughput & Concurrency):** High-load stressors exercising nominal
  execution paths, scheduling preemption, VM allocation, pipes, and memory mapping.
- **Syzkaller Corpus Playback (Combinatorial Sequences):** Replays mutated multi-syscall
  programs (`syz-execprog` or exported standalone C reproducers), exercising deep state
  transitions across interconnected kernel subsystems, including deliberate error paths
  (e.g. `execveat()` of a malformed binary).

## 2. Higher-Altitude Levers & Untried Coverage Extensions

The stages above explore coverage on the `tinyconfig` baseline. Several
techniques remain untried and are scoped for larger configurations
(`+ networking`, `+ block/ext4`, `defconfig`):

0. **LTP / Linux Test Project full syscall suite — deferred comparison:**
   - _Status in this walkthrough:_ Built earlier: 1,564 real cross-compiled
     syscall testcases, pinned LTP `20260930`, then removed from the harness.
   - _Earlier result, pending revalidation:_ LTP reportedly added 21 lines in
     `fs/exec.c`, `kernel/cred.c`, and `fs/binfmt_elf.c`. The malformed-exec
     reproducer reaches those paths, but the earlier pipeline lost coverage
     data and did not establish complete stress-ng execution. Re-measure the
     with-LTP and without-LTP runs before claiming subsumption.
   - _When to revisit:_ Larger configurations with networking or block/filesystem
     support. The earlier static LTP build adds ~2.7 GB to the initramfs and
     needs ~12 GiB guest RAM.
1. **Live Mutating Syzkaller Fuzzing (`syz-fuzzer` with `CONFIG_KCOV=y`):**
   - _Status in this walkthrough:_ Untried (only deterministic corpus replay was executed).
   - _Impact & Tradeoff:_ Live time-boxed random mutation (e.g. 10–30 minutes) discovers
     deep edge-case paths a static corpus cannot reach. In aerospace environments,
     this is best isolated into an offline exploration track so non-deterministic fuzzer
     failures do not fail deterministic verification gates.
2. **Filesystem Loop-Mount Matrix (`fsstress`, `fsx`, `xfstests`):**
   - _Status in this walkthrough:_ Untried on `tinyconfig` (requires `CONFIG_BLOCK=y`,
     `CONFIG_BLK_DEV_LOOP=y`, and filesystem drivers like `CONFIG_EXT4_FS=y` or `CONFIG_OVERLAY_FS=y`).
   - _Impact:_ Loop-mounting images and running `fsstress` exercises journaling, extent trees,
     directory caching, and truncation across filesystem implementations.
3. **Advanced Netlink, Traffic Control (`tc`), & Netfilter (`nft`):**
   - _Status in this walkthrough:_ Scoped for `+ networking` builds (requires `CONFIG_NET=y`,
     `CONFIG_NETFILTER=y`, `CONFIG_NET_SCHED=y`).
   - _Impact:_ Manipulating traffic-control qdiscs, packet classifiers, and firewall rulesets
     exercises extensive network stack control logic.
4. **`io_uring` Asynchronous Engine (`liburing` test suite):**
   - _Status in this walkthrough:_ Untried (requires `CONFIG_IO_URING=y`).
   - _Impact:_ Thoroughly exercises the kernel asynchronous submission and completion ring queues.
5. **eBPF Verifier, JIT, & Map Traversal (`bpftrace` / `libbpf`):**
   - _Status in this walkthrough:_ Untried (requires `CONFIG_BPF=y`, `CONFIG_BPF_SYSCALL=y`).
   - _Impact:_ Loading BPF programs, kprobes, and tracepoints exercises the bytecode verifier,
     in-kernel JIT compiler, and map storage engines.
6. **Performance & Tracing Subsystem (`perf` & `ftrace`):**
   - _Status in this walkthrough:_ Untried (requires `CONFIG_PERF_EVENTS=y`, `CONFIG_FTRACE=y`).
   - _Impact:_ Running `perf record` and enabling function graph tracing exercises event counters
     and PMU drivers.

## 3. Step 0 Build: GCOV `tinyconfig` Kernel

Step 0 starts from the bootable `tinyconfig` baseline from
[Hello Init Section 3](./HelloInit.md#3-step-0-minimal-tinyconfig-baseline)
(`tinyconfig` + PL011 serial, printk, initrd, ELF, `-MODULES`), then enables
whole-kernel GCOV profiling, boot self-tests, and the workload prerequisites on
ARM64. `Dockerfile.step0-gcov-baseline` applies the recipe with the pinned
`kernel-sloc` helper (SHA-256 verified), fails the build if `olddefconfig`
dropped any prerequisite, builds `Image`, and writes `linked.json` and
`sloc-dwarf.txt` from the linked `vmlinux`.

### 3.1 Build

```sh
docker build -f docs/minimal-linux/max-coverage/Dockerfile.step0-gcov-baseline \
    -t maxcov-step0 .
```

The single image build runs all of Sections 3–5 and 7. The kernel configuration
step is the `RUN make tinyconfig && ./scripts/config ... && make olddefconfig`
instruction in the Dockerfile; its inline comment explains each group of
options.

> **Required for the self-tests to survive `olddefconfig` (verified):**
>
> - `-e RUNTIME_TESTING_MENU` is **mandatory**. The `TEST_*` options and
>   `ATOMIC64_SELFTEST` live under the `menuconfig RUNTIME_TESTING_MENU` guard,
>   which is `n` in `tinyconfig`. Without it, `olddefconfig` **silently drops every
>   `TEST_*` and `ATOMIC64_SELFTEST`** request, so Stage 0 self-test coverage never
>   compiles in.
> - `-e KUNIT` is required for `TEST_SORT` and `TEST_LIST_SORT`: both now
>   `depends on KUNIT` (they are KUnit tests), so they are dropped without it.
> - The DWARF debug-info options are added so the same `vmlinux` supports the
>   linked-SLOC audit in [Section 7](#7-identifying-uncovered-built-areas--pruning-candidates).
> - `POSIX_TIMERS=y` is required for stress-ng's `alarm()` timeout. Without it,
>   `setitimer()` returns `ENOSYS` and the class sweep can hang despite
>   `--timeout 1s`. The original recipe failed to finish within 900 seconds.
> - `SHMEM=y` supplies shared-memory backing and `MEMFD_CREATE=y` enables
>   the syscall itself; `SHMEM` alone does not select it on this kernel.
>   `ADVISE_SYSCALLS=y` enables `madvise()`. Without these options, the corpus
>   exercises syscall rejection paths and its memfd-backed mapping fails.

_(Optional, out of scope for this baseline: to add the Netlink/traffic-control
sweep listed in [Section 2](#2-higher-altitude-levers--untried-coverage-extensions),
add `-e NET -e INET -e NETLINK_DIAG -e DUMMY -e VETH -e BRIDGE -e VLAN_8021Q -e NET_SCHED`
to the Dockerfile's `scripts/config` call and rebuild. This pulls the large
`net/` tree into the instrumented set and changes the denominator, so run and
report it separately from the NET-less baseline below.)_

### 3.2 Test

The Dockerfile's guard loop prints each prerequisite and fails the build unless
it is `y`. It runs during the build; to see the result without rebuilding, read
the build log or re-check the final `.config`:

```sh
docker run --rm --entrypoint sh maxcov-step0 -c '
cd /workspace/linux
for c in GCOV_KERNEL GCOV_PROFILE_ALL RUNTIME_TESTING_MENU KUNIT \
         ATOMIC64_SELFTEST TEST_MAPLE_TREE TEST_XARRAY TEST_SORT DEBUG_INFO \
         POSIX_TIMERS SHMEM MEMFD_CREATE ADVISE_SYSCALLS; do
    printf "%s=" "$c"; ./scripts/config -s "$c"
done'
```

_Pass criterion:_ all 13 symbols print `y`.

### 3.3 Measure

```sh
docker run --rm maxcov-step0 head -n 4 /workspace/metrics.txt
docker run --rm maxcov-step0 cat /workspace/linux/sloc-dwarf.txt
```

The GCOV image's linked DWARF SLOC and raw `Image` size are recorded in
[Section 6](#6-measured-multi-stage-progression--differential-table-tinyconfig)
and [Section 10](#10-measurement-environment-core-count--timing-record).

## 4. Step 0 Test: Rootfs Assembly & Multi-Stage Boot

To measure both total cumulative coverage and stage-by-stage differential gains,
the static `/init` launcher runs the workload stages sequentially as one complete
workload, emitting labeled checkpoints to the serial log between stages without
clearing in-memory GCOV counters. The active stages are **boot self-tests →
`/proc`/`/sys` traversal → stress-ng → Syzkaller**.

The class sweep includes optional APIs and networking stressors even with
`CONFIG_NET=n`. Record unsupported stressors and failures; checkpoint export
measures execution, not a suite pass. Traversal completion likewise does not
mean every pseudo-file read succeeded.

### 4.1 Build

The same `Dockerfile.step0-gcov-baseline` assembles the initramfs after the
kernel build. The pieces it stages, and the files in
[docs/minimal-linux/max-coverage/](./max-coverage/README.md) that supply them:

| Component                  | Source                                                                                        | Notes                                                                                                        |
| :------------------------- | :-------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------- |
| Alpine minirootfs `3.20.3` | `dl-cdn.alpinelinux.org`, verified with the published `.sha256`                               | Supplies musl, BusyBox, and zlib for the dynamically linked Alpine binaries                                  |
| `stress-ng` `0.17.08-r0`   | Alpine `community` `.apk`, extracted with `tar`                                               | Dynamically linked; `tar` does not resolve `.apk` dependencies, so the next row is staged explicitly         |
| Shared libraries           | `libbsd 0.12.2-r0`, `libmd 1.1.0-r0`, `liblksctp 1.0.19-r5` (`libsctp.so.1`), `judy 1.0.5-r1` | The build fails if `libbsd.so.0`, `libmd.so.0`, `libsctp.so.1`, `libJudy.so.1`, or `libz.so.1` is absent     |
| Syzkaller reproducer       | `syz-prog2c` built from the pinned commit; input [`corpus.syz`](./max-coverage/corpus.syz)    | Exported with `-os linux -arch arm64 -trace`, then cross-compiled statically into `/opt/syzkaller/syz-repro` |
| PID 1 launcher             | [`init-maxcoverage.c`](./max-coverage/init-maxcoverage.c)                                     | Mounts `/proc`, `/sys`, `/dev`, and debugfs; runs the four stages; emits one base64 checkpoint per stage     |

A missing shared library leaves stress-ng unable to load: stressors abort with
`Error relocating /usr/bin/stress-ng: <symbol> not found`, Stage 2 adds almost
nothing, and the harness still reaches the end of its launch sequence. That is
why the Dockerfile checks for each library before it builds the initramfs.

> **Tool acquisition notes:**
>
> - **(Optional networking extension only)** `tc` is **not** in
>   `iproute2-minimal`; it ships in the separate `iproute2-tc` subpackage.
>   Staging only `iproute2-minimal` leaves the optional `tc qdisc` commands
>   silently failing. This NET-less baseline stages neither.
> - **Real Syzkaller** requires Go 1.26.0 for the pinned commit. Explicit
>   `-os linux -arch arm64` selects target descriptions independently of the
>   host architecture. It validates the corpus against those descriptions —
>   the corpus is sandbox-legal (relative `./file0` path, proper result
>   threading); an absolute `/dev/null` path or dangling result refs are
>   rejected. `-trace` prints each call's errno: expect call 7
>   (`memfd_create`), call 8 (mapping), and call 9 (`madvise`) to succeed,
>   and call 15 (malformed `execveat`) to return `ENOEXEC` (8).
>   The corpus does not grow its memfd before mapping; call 10 (`mlock`)
>   can return `ENOMEM` (12). Record that as a rejection-path observation,
>   not successful locking of memfd-backed pages.
>   A zero process exit alone does not establish those syscall outcomes.

The launcher's design points (all in `init-maxcoverage.c`):

- `emit_checkpoint()` copies every `/sys/kernel/debug/gcov/**/*.gcda` into a
  tree, tars it, and prints it between `===GCOV_<STAGE>_START===` and
  `===GCOV_<STAGE>_END===` markers. It never resets the GCOV counters, so each
  checkpoint is cumulative.
- `run_cmd()` runs each stage in its own process group with a monotonic-clock
  watchdog (900 s traversal, 600 s per stress-ng class, 30 s Syzkaller) and
  kills the group on expiry. The host-side `timeout` also bounds uninterruptible
  reads.
- The traversal uses BusyBox `timeout -s KILL 1 dd` per pseudo-file, which needs
  no POSIX interval timers; a D-state read still needs the host watchdog. `/sys`
  already includes debugfs, so that subtree is visited once.
- Stage 2 checks that `setitimer()` works (`POSIX_TIMERS`) and runs the classes
  `os`, `scheduler`, `memory`, `filesystem`, and `interrupt` — no network class,
  because `CONFIG_NET=n`.
- The final line is `=== All test stages complete ===` only if every stage
  returned success; otherwise `=== HARNESS INCOMPLETE ===`.

### 4.2 Test

The Dockerfile boots QEMU during the image build and keeps the serial log in
`qemu-gcov.log`:

```sh
qemu-system-aarch64 -machine virt -cpu cortex-a57 -m 1024M -nographic \
    -kernel linux/arch/arm64/boot/Image -initrd initramfs-alpine.cpio.gz \
    -append 'console=ttyAMA0 nokaslr' > qemu-gcov.log 2>&1
```

This command passes **no `-smp`**, so the guest runs single-core with 1024 MiB
RAM. PID 1 idles in `pause()` after the last stage, so the guest never exits by
itself: the Dockerfile polls the log for `=== All test stages complete ===` or
`=== HARNESS INCOMPLETE ===`, then stops QEMU, with a 20 minute `timeout` as a
backstop if neither line appears. The wall time is recorded in
`/workspace/qemu-seconds.txt` and in the metrics report. Record timing per
[Section 10](#10-measurement-environment-core-count--timing-record).

Review the run from the stored log:

```sh
docker run --rm maxcov-step0 grep -a -E 'Linux version|SMP: Total|Run /init|^=== |CHILD |WATCHDOG|CHECKPOINT FAILED|Kernel panic' /workspace/qemu-gcov.log
docker run --rm maxcov-step0 grep -a -c -E '^===GCOV_STAGE[0-3]_[A-Z]+_(START|END)===' /workspace/qemu-gcov.log
```

Check the boot self-tests (Stage 0) in the same log:

```sh
docker run --rm maxcov-step0 sh -c "tr -d '\r' < /workspace/qemu-gcov.log | grep -a -E 'testcases failed|tests passed|test_hexdump|rhltable test returns|atomic64_test|^# Totals|^ok [0-9]'"
```

Expected on the recorded run: `test_hexdump: all 1184 tests passed`,
`IDA: 147403 of 147403 tests passed`, `test_bitmap: all 391544 tests passed`,
`XArray: 6782383 of 6782383 tests passed`,
`maple_tree: 3809321 of 3809321 tests passed`, `atomic64_test: passed`,
`Started 10 threads, 0 failed, rhltable test returns 0`, and KTAP `ok` lines for
`refcount_interrupt`, `list_sort`, and `lib_sort`.

> **The locking self-test reports failures by design.** With
> `DEBUG_LOCKING_API_SELFTESTS=y` but `PROVE_LOCKING=n` (this recipe does not
> enable lock-dependency proving), the boot log prints many `failed` cells and
> ends with `239 out of 359 testcases failed, as expected.` Those are expected
> and are not a self-test regression. Judge that test by its summary line, not by
> counting `failed` in the log.

To boot the image again interactively (for example with `-smp 2` to compare
multi-core behavior), run QEMU from a shell in the image. The console is the
serial port; leave with `Ctrl-a x`:

```sh
docker run --rm -it --entrypoint bash maxcov-step0
# inside the container:
cd /workspace && qemu-system-aarch64 -machine virt -cpu cortex-a57 -m 1024M -nographic \
    -kernel linux/arch/arm64/boot/Image -initrd initramfs-alpine.cpio.gz \
    -append 'console=ttyAMA0 nokaslr'
```

_Pass criteria for the exploration run_ (the Dockerfile enforces the first
three):

- All four `===GCOV_STAGE*_START===`/`END` pairs are present and each decodes to
  a valid gzip tar archive.
- The runtime unit inventory is identical across stages and the executable
  denominator is non-zero ([Section 5](#5-step-0-measure-checkpoint-extraction--differential-analysis)).
- The last harness line is either `=== All test stages complete ===` or
  `=== HARNESS INCOMPLETE ===`, and no `Kernel panic` appears. On this kernel
  the expected result is `HARNESS INCOMPLETE` with the five stress-ng classes
  failing (unsupported APIs and resource limits; `CHILD ...: status=512` is exit
  code 2 and `status=768` is exit code 3, the `memory` class) and the traversal
  and Syzkaller stages succeeding (`status=0 OK`).
- The Syzkaller trace shows `### call=N errno=0` for every call except
  `call=10 errno=12` (`mlock`, `ENOMEM`) and `call=15 errno=8` (`ENOEXEC`, the
  malformed `execveat`); the reproducer also prints a harmless
  `launched './bad' with NULL argv` message.

_To claim a supported test gate passes_ (not required for this exploration),
require the success marker and no watchdog, suite failure, kernel panic, or
failed boot self-test, and review stress-ng's skips and Syzkaller's per-call
errno trace. Exported coverage alone does not establish acceptance.

### 4.3 Measure

The serial log, checkpoint archives, and Syzkaller errno trace are the raw
evidence for Section 5:

```sh
docker run --rm maxcov-step0 cat /workspace/qemu-gcov.log > qemu-gcov-step0.log
docker run --rm maxcov-step0 sh -c 'cd /workspace && tar -cf - gcda-stage*.tar.gz' | tar -xf -
```

Extract the Syzkaller per-call errno lines from the log and compare them with
the expectations in the tool acquisition notes above.

## 5. Step 0 Measure: Checkpoint Extraction & Differential Analysis

Everything in this section runs inside the same `docker build`, after the guest
exits. The scripts are the files in
[docs/minimal-linux/max-coverage/](./max-coverage/README.md); the Dockerfile
invokes them in this order.

### 5.1 Build

1. **Extract checkpoint archives from the console log.** For each stage the
   Dockerfile selects the lines between its START and END markers, strips the
   markers and carriage returns, and base64-decodes them into
   `gcda-stage0-boot.tar.gz`, `gcda-stage1-procsys.tar.gz`,
   `gcda-stage2-stressng.tar.gz`, and `gcda-stage3-syzkaller.tar.gz`. The build
   fails if an archive is empty or `tar -tzf` cannot read it.

1. **Reconstruct one gcov JSON inventory per compilation unit** with
   [`reconstruct_stage.py`](./max-coverage/reconstruct_stage.py). It matches each
   runtime `.gcda` with its build-time `.gcno` and runs the compiler's matching
   `aarch64-linux-gnu-gcov --json-format` **from the kernel tree root**, because
   source paths are relative to that location. It refuses to run outside a tree
   that contains `vmlinux`, refuses a `.gcda` whose path resolves outside the
   tree or has no `.gcno`, requires a fresh output directory, and removes the
   copied counters afterwards.

   ```sh
   python3 reconstruct_stage.py gcda-stage0-boot.tar.gz stage0_boot
   ```

   Each stage must contain the same runtime unit inventory for this monolithic
   kernel. Missing units, invalid archives, gcov errors, or a zero denominator
   invalidate the comparison.

   **Do not flatten text `.gcov` outputs.** Repeated gcov invocations overwrite
   shared-header basenames before collection; `Source:` metadata cannot recover
   that discarded execution data. JSON retains all unit inventories and numeric
   counts, including partial execution shown as `1*` in text output.

1. **Union source lines and calculate cumulative coverage** with
   [`diff_gcov.py`](./max-coverage/diff_gcov.py), run from the kernel tree. For
   each stage it reports the executable denominator, the executed numerator, and
   the new lines gained, and it raises an error if the unit inventory or
   denominator changes between stages or if executed lines disappear.

1. **Rank linked DWARF SLOC with no observed execution** with
   [`audit_unreached.py`](./max-coverage/audit_unreached.py) (Section 7).

### 5.2 Test

The scripts fail the build on the conditions above, so a completed
`docker build` is the pass criterion for the pipeline. Confirm the counts and
the monotonic progression:

```sh
docker run --rm maxcov-step0 cat /workspace/coverage-progression.txt
docker run --rm --entrypoint sh maxcov-step0 -c \
    'cd /workspace/linux && for s in stage0_boot stage1_procsys stage2_stressng stage3_syzkaller; do
         printf "%s: " "$s"; find "$s" -name "*.gcov.json.gz" | wc -l; done'
```

_Pass criterion:_ four stage lines with a constant denominator and a
non-decreasing numerator, and the same unit count for every stage (609 on the
recorded run).

### 5.3 Measure

Display the consolidated metrics report, which is the image's default command:

```sh
docker run --rm maxcov-step0
docker run --rm maxcov-step0 cat /workspace/unreached-ranking.txt
```

Partition by the normalized source path's first component for subsystem
tables. Count headers under their own paths once, and include `scripts/` and
`tools/` when generated or shared sources from those roots occur in the linked
kernel. These partition rows must sum to the whole-image totals.

## 6. Measured Multi-Stage Progression & Differential Table (tinyconfig)

The Step 0 image (`Dockerfile.step0-gcov-baseline`) was rebuilt and run on
2026-11-12 with the toolchain in Hello Init Section 7.1 (base image
`ubuntu:24.04`, GCC 13.3.0, binutils 2.42, QEMU 8.2.2, Go 1.26.0 for the pinned
Syzkaller). All four checkpoints exported with 609 unit inventories per stage
and no class watchdog termination. Each stress-ng class returned failure for
unsupported APIs or resource limits (`os`, `scheduler`, `filesystem`, and
`interrupt` exit code 2; `memory` exit code 3); the launcher reported
`HARNESS INCOMPLETE`. Syzkaller's memfd, mapping, and advice calls succeeded,
`mlock` returned `ENOMEM`, and malformed `execveat()` returned `ENOEXEC`.

These figures measure **coverage exploration with suite failures**, not a
passing test gate. The denominator is the union of executable source lines
across all unit inventories, including headers and generated sources.
Regenerate the table for each configuration and payload set. The table below is
the output of `docker run --rm maxcov-step0 cat /workspace/subsystem-table.md`
(produced by [`subsystem_table.py`](./max-coverage/subsystem_table.py), which
fails the build unless the rows sum to the whole-image totals).

> **Run-to-run variation.** Static quantities reproduce exactly on the same
> toolchain: **164,992** DWARF SLOC, **7,596,040 B** raw `Image`, a **205,463**
> executable-line denominator, and **609** gcov units per stage. The executed
> numerators vary slightly because the workload is timing-dependent (stress-ng,
> interrupts). Four recorded Step 0 runs gave final cumulative numerators of
> 93,025 (2026-10-18, by hand), 93,104 (2026-10-31), 93,055 and 92,861
> (2026-11-12): a spread of about 0.3%, or under 0.15 percentage points of
> coverage. Boot, traversal, and stress-ng stage totals move by tens to a few
> hundred lines. Compare exact values only for the static quantities; treat the
> numerators as reproducible within about ±1%.

| Subsystem / Execution Stage      | Total Exec SLOC | Stage 0: Boot & Self-Tests |     Stage 1: + `/proc`/`/sys` |         Stage 2: + `stress-ng` | Stage 3: + Syzkaller (incl. bad-exec) | Primary Paths Activated                               |
| :------------------------------- | --------------: | -------------------------: | ----------------------------: | -----------------------------: | ------------------------------------: | :---------------------------------------------------- |
| **Overall Kernel (Whole-Image)** |     **205,463** |       **67,150**<br>32.68% | **74,792**<br>[+7,642] 36.40% | **92,800**<br>[+18,008] 45.17% |            **92,861**<br>[+61] 45.20% | **Cumulative whole-system execution**                 |
| `kernel/` (Core OS & Sched)      |          47,822 |                     15,972 |                        17,674 |                         23,066 |                                23,071 | Locking, signals, timers, futexes, credentials        |
| `drivers/` (Built-in Drivers)    |          45,883 |                      7,511 |                         8,508 |                          9,841 |                                 9,841 | sysfs attrs, TTY, UART, OF                            |
| `fs/` (VFS & Filesystems)        |          31,742 |                      8,267 |                        11,695 |                         17,576 |                                17,596 | seq_file show, mounts, path walk, exec, binfmt        |
| `lib/` (Core Utilities)          |          29,154 |                     13,735 |                        14,105 |                         14,474 |                                14,474 | Bitmaps, string helpers, sort, xarray/maple tree      |
| `mm/` (Memory Management)        |          29,095 |                     10,261 |                        10,951 |                         14,638 |                                14,667 | Page faults, mmap, mprotect, mincore, memfd           |
| `include/` (Inlined Headers)     |          10,566 |                      6,533 |                         6,893 |                          7,698 |                                 7,705 | Inlined helpers deduplicated across units             |
| `arch/arm64/` (Architecture)     |           8,346 |                      3,793 |                         3,867 |                          4,348 |                                 4,348 | Traps, exceptions, syscall entry/exit, context switch |
| `init/` (Boot & Initialization)  |           1,244 |                        656 |                           656 |                            656 |                                   656 | Early boot, calibrate delay, mounts, initramfs        |
| `security/` (LSM)                |             413 |                         95 |                           116 |                            176 |                                   176 | Capability & LSM hook stubs                           |
| `scripts/` and `tools/`          |           1,198 |                        327 |                           327 |                            327 |                                   327 | Generated/shared sources linked into the kernel       |

Cells are cumulative executed lines. Source-path partitions, including the
`scripts/` and `tools/` row, sum to the whole-image totals; header lines are
counted once under their own paths.

## 7. Identifying Uncovered Built Areas & Pruning Candidates

Whole-kernel GCOV profiling directly records execution counts in `.gcda` files,
while DWARF SLOC (`linked.json`) estimates source lines represented in the final
`vmlinux`. Combining both ranks linked code with no observed execution.

### 7.1 How `.gcda` Files and DWARF SLOC Complement Each Other

- **`.gcda` Files (Runtime Execution Counters):** Each `.gcda` file exported
  through `/sys/kernel/debug/gcov` directly contains the execution counts for every
  basic block in that compilation unit. Running `aarch64-linux-gnu-gcov` flags
  unreached executable lines with `#####:`. A compilation unit whose executable
  lines all have zero counts is completely unreached (0% coverage).
- **DWARF SLOC (`linked.json` Ground Truth):** In kernel builds, some object files
  are compiled into intermediate archives (e.g. `lib/lib.a`), but the linker (`ld`)
  discards unreferenced objects or sections during the final link. Furthermore,
  header inlines (e.g. `include/linux/spinlock.h`) appear duplicated across hundreds
  of `.gcda` files. `linked.json` (from `scripts/kernel-sloc --report linked.json dwarf vmlinux`)
  estimates source lines linked into `vmlinux` and deduplicates inlines.

$$\text{Unreached Linked SLOC} = \text{Linked DWARF SLOC } (\texttt{linked.json}) \setminus \text{Executed GCOV Lines}$$

### 7.2 Methods for Auditing Uncovered Code

- **Per-unit scan for zero execution:** Use the retained final-stage JSON
  inventories, so missing counters cannot be mistaken for zero execution:

  ```python
  import gzip
  import json
  from pathlib import Path

  for report in sorted(Path("stage3_syzkaller").rglob("*.gcov.json.gz")):
      with gzip.open(report, "rt", encoding="utf-8") as stream:
          unit = json.load(stream)
      counts = [line["count"] for source in unit["files"]
                for line in source["lines"]]
      if counts and not any(count > 0 for count in counts):
          print(f"No observed execution: {report}")
  ```

- **DWARF-Filtered Priority Ranking:** Cross-reference `linked.json` against
  the final-stage gcov JSON union to rank source files by unreached lines
  physically present in `vmlinux`. The step Dockerfiles run
  [`audit_unreached.py`](./max-coverage/audit_unreached.py) and store the top 15
  files in `/workspace/unreached-ranking.txt`:

  ```sh
  docker run --rm maxcov-step0 cat /workspace/unreached-ranking.txt
  ```

  To audit another stage, run it from the kernel tree in a shell in the image
  (`python3 /workspace/src/audit_unreached.py linked.json stage2_stressng`).

  Run from the matching kernel tree and use only the final checkpoint for that
  build. Unioning earlier or pre-pruning directories into the final audit can
  conceal removals or change the workload scope.

### 7.3 High-Impact Linked Unreached Targets (tinyconfig Audit)

Cross-referencing `.gcda` data with `linked.json` on the `tinyconfig` build reveals
two fundamentally distinct categories of unreached code across testing tools:

1. **Active API & Edge-Case Units (reachable by the workload tools):** Units like
   `fs/select.c`, `mm/mincore.c`, and data structures in `lib/` are unexercised under
   simple throughput load, but activate once a syscall-boundary/validation payload (a
   Syzkaller corpus) invokes the relevant syscalls.
2. **Structural & Hardware Deadweight:** Drivers for non-existent hardware
   (GICv3 ITS, ALPS mouse) and unused decompressors (ZSTD) remain unreached in
   this workload. VT executes during console initialization and is only
   partially unreached.

The `Linked SLOC` and `%unreached` columns use the corrected baseline's final
checkpoint and matching `linked.json`. They describe the exploration run with
suite failures from Section 6.

| Subsystem      | Linked Source Unit                                                                          | Linked SLOC (measured)  | Multi-Suite %unreached (measured) | Classification & Pruning Action                                                         |
| :------------- | :------------------------------------------------------------------------------------------ | :---------------------- | :-------------------------------- | :-------------------------------------------------------------------------------------- |
| **`drivers/`** | `drivers/irqchip/irq-gic-v3-its.c`<br>`drivers/tty/vt/vt.c`<br>`drivers/input/mouse/alps.c` | 1,881<br>1,966<br>1,354 | 100%<br>87.2%<br>100%             | ITS and ALPS hardware are absent; VT runs during initialization. Re-test after pruning. |
| **`lib/`**     | `lib/zstd/decompress/*`<br>`lib/maple_tree.c`<br>`lib/xarray.c`                             | 2,232<br>2,145<br>662   | 100%<br>19.3%<br>27.8%            | Gzip leaves ZSTD unused; self-tests and the workload exercise the data structures.      |
| **`fs/`**      | `fs/select.c`<br>`fs/pnode.c`<br>`fs/fsopen.c`                                              | 387<br>276<br>195       | 28.4%<br>92.0%<br>100%            | Class exploration reaches select and some namespace paths; fsopen remains unobserved.   |
| **`mm/`**      | `mm/mincore.c`<br>`mm/dmapool.c`                                                            | 85<br>146               | 56.5%<br>100%                     | mincore now executes; DMA pool helpers remain unobserved.                               |
| **`kernel/`**  | `kernel/futex/pi.c`<br>`kernel/irq/msi.c`                                                   | 309<br>538              | 100%<br>100%                      | PI contention and MSI routing remain gaps in this baseline run.                         |

GICv3 ITS and PI futex remain linked after Section 8 pruning; the pruned
exploration touches at most a line or two of `kernel/futex/pi.c` (one line in
one run, none in another). The percentages in this table moved by about one
point between runs (for example `vt.c` 86.1% in one run and 87.2% in the next).
Recompute each audit from its own final checkpoint.

### 7.4 Connecting Findings to Kconfig Pruning

> **Pruning Decision Framework:**
>
> 1. **Hardware / Device deadweight:** Drivers for peripherals absent from the target (e.g. GICv3 ITS, ALPS mouse). _Action:_ Prune (`-d`) and re-test. Check console requirements separately before pruning VT.
> 2. **Redundant codecs & format parsers:** Extra codecs when all required inputs use gzip. _Action:_ Prune (`-d`) and re-test.
> 3. **Workload-scoped POSIX APIs:** Kernel abstractions (e.g. `epoll`, `io_uring`, `sysvipc`, `timerfd`) unused by your application binary. _Action:_ Prune cautiously after validating workload syscall traces.

Once high-impact unreached linked units are identified:

1. **Map Source Files to Kconfig Symbols:** Check the Makefile in the respective
   directory (e.g. `drivers/irqchip/Makefile`, `drivers/tty/vt/Makefile`, `lib/Makefile`)
   to locate the governing `CONFIG_*` option.
2. **Prune Configuration:** Disable unneeded options using `./scripts/config -d <SYMBOL>`.
3. **Rebuild & Measure Delta:** Run `make olddefconfig`, rebuild `vmlinux`, and re-run
   `scripts/kernel-sloc --report linked.json dwarf vmlinux` to quantify the reduction
   in linked image size and SLOC.

### 7.5 Can More Coverage Be Driven? (Gap → Tool Mapping)

The corrected run adds +18,164 lines from stress-ng and +61 from Syzkaller.
Further gains depend on the enabled APIs and workload payload. Match each category of unreached code to a tool or
configuration change that can exercise it. Build the
unreached list with the [Section 7.2](#72-methods-for-auditing-uncovered-code)
scripts, then map it:

| Unreached category (from the audit)        | Example units                                           | Can a test tool reach it?     | What actually moves it                                                                                                                                                 |
| :----------------------------------------- | :------------------------------------------------------ | :---------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Workload-reachable error/edge paths        | `fs/select.c`, `mm/mincore.c`, maple tree/xarray splits | **Yes**                       | Already mostly hit by self-tests; a **live `syz-fuzzer`** (KCOV-guided mutation, not static replay) reaches the deep residue. Static corpus replay (as here) does not. |
| Deeper multi-syscall state machines        | `kernel/futex/pi.c`, io_uring rings, epoll              | **Yes, with config**          | `syz-fuzzer` **plus** the governing `CONFIG_*` enabled (e.g. `FUTEX`/`RT_MUTEXES`, `IO_URING`, `EPOLL`); then fuzz time-boxed.                                         |
| Filesystem internals (journaling, extents) | ext4/overlayfs paths                                    | **Yes, with config + driver** | `CONFIG_BLOCK` + a filesystem driver + `fsstress`/`fsx` on a loop-mounted image (Section 2 lever 2).                                                                   |
| Networking stack                           | `net/*`                                                 | **Yes, with config**          | `CONFIG_NET` + the Netlink/`tc`/`nft` sweep and socket fuzzing (Section 2 lever 3). Out of scope for this NET-less baseline.                                           |
| Hardware/console candidates                | GICv3 ITS, ALPS mouse, VT console                       | **Target-dependent**          | Absent devices remain unreached here; VT still runs during initialization. Review target requirements, prune candidates, and re-test (Section 8).                      |
| Unused codecs/format parsers               | ZSTD/LZ4/LZO decompressors                              | **No**                        | The data format never occurs at runtime (initramfs is gzip). **Prune** (Section 8).                                                                                    |

The practical loop: (1) generate the unreached list; (2) split it into
_tool-reachable_ vs _structural deadweight_; (3) for tool-reachable gaps, add the
enabling `CONFIG_*` and the matching tool (foremost a **live `syz-fuzzer`** run,
Section 2 lever 1) in a separate, clearly labeled measurement; (4) for deadweight,
prune it (Section 8) so it stops diluting the denominator. On this minimal NET-less
kernel the largest single lever is live fuzzing; the second is pruning deadweight.

## 8. Iterative Kconfig Pruning & Post-Minimization Coverage Impact

By acting on the findings from the DWARF audit, we disable the unneeded terminal,
input, and decompression options. This is Step 1, built from
`Dockerfile.step1-gcov-pruned`. It is identical to Step 0 except that, after the
GCOV `tinyconfig` recipe, it runs a second `scripts/config` call before
`olddefconfig`:

```text
-d VT -d VT_CONSOLE -d UNIX98_PTYS -d LEGACY_PTYS
-d INPUT_MOUSEDEV -d INPUT_KEYBOARD -d INPUT_MOUSE -d SERIO
-d HID -d HID_SUPPORT
-d RD_BZIP2 -d RD_LZMA -d RD_XZ -d RD_LZO -d RD_LZ4 -d RD_ZSTD
-d POWER_SUPPLY
```

It then re-checks the same GCOV prerequisites, prints the pruned symbols, and
runs the same rootfs, boot, reconstruction, and audit pipeline, so the before
and after tables use the same workload.

### 8.0 Step 1 Build, Test, Measure

**Build:**

```sh
docker build -f docs/minimal-linux/max-coverage/Dockerfile.step1-gcov-pruned \
    -t maxcov-step1 .
```

**Test:** the build fails on the same conditions as Step 0 (dropped prerequisite,
missing or invalid checkpoint, changed unit inventory, zero denominator). Check
which pruned symbols stuck:

```sh
docker run --rm --entrypoint sh maxcov-step1 -c '
cd /workspace/linux
for c in VT SERIO INPUT_MOUSE HID_SUPPORT RD_ZSTD POWER_SUPPLY FUTEX_PI RT_MUTEXES; do
    printf "%s=" "$c"; ./scripts/config -s "$c"
done'
```

_Pass criterion:_ `VT`, `SERIO`, and `RD_ZSTD` print `n`; `INPUT_MOUSE` and
`HID_SUPPORT` print `undef` (their parent options are gone); `POWER_SUPPLY` may
remain `y`; `FUTEX_PI` and `RT_MUTEXES` remain `y` (see the notes below).

**Measure:**

```sh
docker run --rm maxcov-step1                              # SLOC, Image size, progression, harness outcome
docker run --rm maxcov-step1 cat /workspace/subsystem-table.md
```

Compare Step 0 and Step 1 only as whole runs. Pruning changes the denominator,
so never scale one from the other.

> **Verified prune behavior (check each symbol after `olddefconfig`):**
>
> - `VT`, `RD_ZSTD` (and the other `RD_*` codecs), `INPUT_MOUSE`, `SERIO` disable
>   cleanly and drop their object files from the link.
> - **`FUTEX_PI` cannot be disabled with `-d FUTEX_PI`.** It is a non-prompt
>   `bool` (`default y`, `depends on FUTEX && RT_MUTEXES`) that is auto-selected
>   whenever both dependencies are on, so the request is silently ignored.
>   `-d RT_MUTEXES` does **not** help either: `config FUTEX` in `init/Kconfig`
>   has `imply RT_MUTEXES`, and `RT_MUTEXES` is itself a non-prompt `bool`, so
>   that request is ignored too and both stay `y` (verified on v7.3-rc5 in the
>   Step 1 image). The reliable way to
>   remove PI-futex code is to drop the whole subsystem with `-d FUTEX`
>   (verified: `FUTEX=n`, and `FUTEX_PI`/`RT_MUTEXES` become unset) — then
>   re-test, since this removes all futex support.
> - `POWER_SUPPLY` may remain `y` if another enabled symbol selects it; confirm
>   with `./scripts/config -s POWER_SUPPLY` rather than assuming the `-d` took.
>
> With the workload prerequisites in place, the prune reduces the GCOV build
> from **164,992 → 146,810 DWARF SLOC** and the raw `Image` from
> **7,596,040 → 6,756,360 bytes** (GCC 13.3.0, binutils 2.42), and the
> executable-line denominator from **205,463 → 183,582**. These three
> quantities reproduced exactly in the 2026-10-31 and 2026-11-12 Step 1 builds.
> (An earlier hand-run recorded 149,102 DWARF SLOC and 6,901,768 bytes on
> 2026-10-18; the difference is the toolchain/`olddefconfig` variance this guide
> warns about, so treat the Dockerfile output as the reference.) Always
> re-boot the pruned image and re-run the harness; pruning changes the
> denominator, so re-generate the coverage table rather than scaling the old one.
>
> The pruned-config guard in the Dockerfile confirmed `VT`, `SERIO`, and
> `RD_ZSTD` are `n`, `INPUT_MOUSE` and `HID_SUPPORT` are unset (their parent
> options are gone), and `POWER_SUPPLY` stayed `y`, as noted above.

### 8.1 Post-Pruning Multi-Stage Coverage Progression

Use the same final-stage workload and gcov JSON source-line denominator before
and after pruning. The Step 0 and Step 1 images (2026-11-12) give the table
below; `docker run --rm maxcov-step1 cat /workspace/subsystem-table.md` prints
the post-pruning rows.

| Subsystem / Metric               | Pre-Pruning Cumulative<br>(All Stages / Best Coverage) | Post-Pruning Cumulative<br>(All Stages / Best Coverage) | Net Coverage Gain (%)    | Deadweight Removed & Notes                                         |
| :------------------------------- | :----------------------------------------------------- | :------------------------------------------------------ | :----------------------- | :----------------------------------------------------------------- |
| **Overall Kernel (Whole-Image)** | 45.20% (92,861 / 205,463)                              | 49.91% (91,619 / 183,582)                               | +4.71 percentage points  | Source-line denominator falls by 21,881; numerator falls by 1,242. |
| `init/`                          | 52.73% (656 / 1,244)                                   | 52.73% (656 / 1,244)                                    | 0.00 percentage points   | No init code removed                                               |
| `mm/`                            | 50.41% (14,667 / 29,095)                               | 50.60% (14,721 / 29,095)                                | +0.19 percentage points  | No swap or compaction removed                                      |
| `kernel/`                        | 48.24% (23,071 / 47,822)                               | 48.04% (22,973 / 47,822)                                | -0.20 percentage points  | PI futex remains linked                                            |
| `arch/arm64/`                    | 52.10% (4,348 / 8,346)                                 | 52.06% (4,345 / 8,346)                                  | -0.04 percentage points  | No architecture code removed                                       |
| `fs/`                            | 55.43% (17,596 / 31,742)                               | 55.99% (17,628 / 31,485)                                | +0.55 percentage points  | Removed devpts interfaces                                          |
| `lib/`                           | 49.65% (14,474 / 29,154)                               | 62.71% (14,433 / 23,014)                                | +13.07 percentage points | Removed unused decompressors                                       |
| `drivers/`                       | 21.45% (9,841 / 45,883)                                | 28.32% (8,670 / 30,615)                                 | +6.87 percentage points  | Removed VT/input/HID infrastructure                                |

Both runs report failures in all five stress-ng classes with no class watchdog
termination. These are exploration measurements, not full-suite acceptance.
Pruning reduces the denominator; execution also varies with removed paths and
workload timing (a run-to-run spread of about ±0.15 percentage points in the
overall percentage; see the variation note in Section 6), so differences in the
`mm/`, `kernel/`, and `arch/arm64/` rows of a few tenths of a point are within
noise. Across the three Step 1 runs recorded so far the final cumulative
coverage was 49.97% (2026-10-31), 49.92%, and 49.91% (2026-11-12) against a
constant 183,582 denominator.

### 8.2 Next Iteration Targets for Further Minimization

Following this iterative cycle, the next audit identifies subsequent candidate
areas for investigation in the next pruning round:

1. **`fs/` (VFS Features & Pseudo-Filesystems):** Audit `CONFIG_PROC_PAGE_MONITOR`,
   `CONFIG_SYSCTL`, `CONFIG_COREDUMP`, and advanced mount APIs (`fsopen`, `pnode`).
2. **`kernel/` (Optional POSIX Mechanisms):** Inspect whether the workload requires
   `CONFIG_SYSVIPC`, `CONFIG_SIGNALFD`, `CONFIG_TIMERFD`, `CONFIG_EVENTFD`, or `CONFIG_AIO`.
3. **`drivers/of/` (Device Tree Subsystem):** Evaluate unneeded device tree parsing
   features (`CONFIG_OF_OVERLAY`, dynamic device tree nodes).
4. **`lib/` (CRC implementation):** On kernels that still offer the slice-by-8
   CRC32 choice, replace it with a minimal bit-at-a-time implementation. **Note:**
   v7.3-rc5 no longer exposes `CONFIG_CRC32_SLICEBY8`/`CONFIG_CRC32_BIT`
   (`lib/crc/Kconfig` defines only `CRC32` and `CRC32_ARCH`), so this item is a
   no-op there; confirm the symbols exist for your kernel before relying on it.
5. **`mm/` (Memory Subsystem Tuning):** Evaluate memory compaction and swap stubs
   (`CONFIG_COMPACTION=n`, `CONFIG_SWAP=n`, `CONFIG_SLUB_TINY=y`).

## 9. Cross-Reference with Research Configurations & Advanced Minimization Targets

_(For SLOC accounting definitions across baseline, instrumented, and research profiles, see [Measurement Denominators & SLOC Accounting](./HelloInit.md#measurement-denominators-and-sloc-accounting))._

To take the next leap in kernel minimization, we can cross-reference our Section 7 audit findings with the published minimal research profiles analyzed in
[Kernel Config Analysis](KernelConfigAnalysis.md) and the aerospace framing in
[Software Minimization](../SoftwareMinimization.md):

- **Boeing 5.x `minimal_defconfig`:** Prior aerospace research targeting DO-178C
  certification review ([Boeing/linux@f5d4b42](https://github.com/Boeing/linux/commit/f5d4b42051b045fb667d69eeb0272a89dde6ba20)),
  which achieved 167,469 DWARF SLOC by eliminating IPC, debug interfaces, and advanced VM layers.
- **ELISA LFSCS Minimal Trace Config:** Derived from the Linux for Safety Critical
  Systems WG ftrace study ([`min_prog_trace`](https://github.com/elisa-tech/wg-lfscs/tree/main/min_prog_trace)),
  identifying essential runtime syscalls for simple C applications.
- **Upstream Kernel Size Reduction Work:** Upstream tinification guidelines
  ([elinux.org/Kernel_Size_Reduction_Work](https://elinux.org/Kernel_Size_Reduction_Work))
  for eliminating unneeded core OS and memory subsystems.

### 9.1 Advanced Research-Backed Pruning Recipe

Synthesizing these research profiles with our audit targets allows disabling
remaining unexercised core OS, pseudo-filesystem, and memory management subsystems:

```sh
./scripts/config \
    -d PROC_PAGE_MONITOR -d SYSCTL -d COREDUMP \
    -d SYSVIPC -d AIO -d IO_URING \
    -d SIGNALFD -d TIMERFD -d EVENTFD -d EPOLL \
    -d COMPACTION -d SWAP -d SHMEM \
    -e SLUB_TINY \
    -d OF_OVERLAY
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- clean
make -j"$(nproc)" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- Image
```

This research recipe remains unmeasured. Disabling `SHMEM` changes memfd backing
and shared-memory behavior even if `MEMFD_CREATE` remains enabled. Re-test the
corpus and label changed results rather than assuming its success paths survive.
The CRC32 slice-by-8/bit swap from [Section 8.2](#82-next-iteration-targets-for-further-minimization)
is omitted here because v7.3-rc5 does not expose those symbols; add it only on a
kernel that still offers the CRC32 implementation choice.

### 9.2 Macro Minimization & Coverage Progression Across Configurations

Comparing across configurations illustrates how systematic pruning shrinks the
linked codebase while driving whole-kernel coverage percentages into the upper tiers.

> **Scope of this table.** The `defconfig`, `tinyconfig` Step 0, and initial-pruning
> rows were measured in this workspace (see [Section 6](#6-measured-multi-stage-progression--differential-table-tinyconfig)
> and [Section 8](#8-iterative-kconfig-pruning--post-minimization-coverage-impact)). The
> **Research Profile Synthesis** row uses the Section 9.1 recipe and is a **target for the
> next iteration — it was not booted/measured in this run** (its values are marked
> `~`). Coverage percentages use the gcov JSON source-line union defined in
> [Measurement Denominators & SLOC Accounting](./HelloInit.md#measurement-denominators-and-sloc-accounting);
> regenerate per row because each prune changes the denominator.

| Configuration Profile                         | Linked DWARF SLOC           | Raw Image Size            | Measured in this run?   | Aerospace / Verification Notes                                                                                                                                            |
| :-------------------------------------------- | :-------------------------- | :------------------------ | :---------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **`defconfig` Baseline**                      | 1,959,778 lines             | 101,362,176 B (96.67 MiB) | yes (build+boot)        | Uninstrumented monolithic baseline; no whole-kernel GCOV percentage measured for this row.                                                                                |
| **`tinyconfig` Step 0 Baseline (GCOV)**       | 164,992 lines               | 7,596,040 B (7.24 MiB)    | yes (build+exploration) | Corrected prerequisites; 32.68% → 45.20% execution coverage, with suite failures (Section 6).                                                                             |
| **`tinyconfig` Initial Pruning (Section 8)**  | 146,810 lines               | 6,756,360 B (6.44 MiB)    | yes (build+exploration) | Removed VT/input/HID infrastructure and extra codecs; 49.91% final execution coverage, with suite failures.                                                               |
| **`tinyconfig` + Research Profile Synthesis** | **~118,500 lines (target)** | **~2.1 MiB (target)**     | **no — next iteration** | **Ultra-minimal profile (Section 9.1):** replaces multi-table CRCs, disables unneeded POSIX IPC/APIs, removes compaction/swap. Build, boot, and re-measure before citing. |

_Note: the uninstrumented tinyconfig baseline is 124,938 DWARF SLOC
([Hello Init Section 7.2](./HelloInit.md#72-build-and-sizing-iteration-record-v73-rc5-arm64)).
GCOV, self-tests, and suite prerequisites increase it to 164,992.
Earlier [Kernel Config Analysis](KernelConfigAnalysis.md) figures use LTS v6.18._

This iterative cycle—combining bottom-up Kconfig construction, whole-kernel GCOV
profiling, DWARF deadweight auditing, and research-backed configuration pruning—provides
a repeatable engineering method for tailoring Linux images for safety-critical deployments.

## 10. Measurement Environment, Core Count & Timing Record

The coverage numbers in this appendix are sensitive to how many CPUs the guest
runs on and how long each stage is given. Record these alongside the coverage
tables so a reviewer can reproduce and compare runs.

**Guest is single-core (single-processor SMP).** The QEMU commands in this guide
pass **no `-smp` flag**, so the `virt` machine presents **one vCPU**. The kernel
confirms this at boot:

```text
smp: Bringing up secondary CPUs ...
smp: Brought up 1 node, 1 CPU
SMP: Total of 1 processors activated.
```

This is intentional for the baseline: a single core makes stage ordering
deterministic and keeps GCOV counters free of cross-CPU interleaving. To measure
multi-core behavior (e.g. scheduler, RCU, per-CPU paths), add `-smp <N>` to the
QEMU command and re-record — the coverage and especially the timing will change.

**Measured environment and timing (2026-11-12, step Dockerfiles):**

| Item                                                 | Value                                                                                                                                                                                            |
| :--------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Host cores (`nproc`)                                 | 22                                                                                                                                                                                               |
| Host RAM                                             | 31 GiB                                                                                                                                                                                           |
| Guest vCPUs                                          | **1** (no `-smp`; `SMP: Total of 1 processors activated`)                                                                                                                                        |
| Toolchain                                            | GCC 13.3.0, binutils 2.42, QEMU 8.2.2, Go 1.26.0 (Syzkaller), cloc 1.98, target glibc 2.39                                                                                                       |
| Guest RAM                                            | 1024 MiB; approximately 7.6 MB initramfs with stress-ng and Syzkaller                                                                                                                            |
| Build: GCOV baseline `Image` (`make -j"$(nproc)"`)   | 125.7 s (both step images were building at the same time)                                                                                                                                        |
| Build: GCOV pruned `Image` (`make -j"$(nproc)"`)     | 123.6 s (same conditions)                                                                                                                                                                        |
| Syzkaller clone + `make prog2c` + reproducer         | 129 s baseline / 113 s pruned                                                                                                                                                                    |
| Guest run to the final harness line                  | 531 s baseline / 475 s pruned (`qemu-seconds.txt`); all checkpoints exported, no class watchdogs, suite failures recorded                                                                        |
| Whole `docker build`, `--no-cache`, both in parallel | 27 min each when the guest always ran to the 20 min `timeout`; about 16 min with the early stop (estimate: the 27 min minus the unused 11 min of the timeout, not re-measured with `--no-cache`) |
| Whole `docker build`, warm kernel layers             | 11.5 min baseline / 10.7 min pruned (rootfs, Syzkaller, guest run, analysis)                                                                                                                     |
| Dominant run cost                                    | stress-ng class sweep; unsupported stressors and resource failures remain                                                                                                                        |

Independent builds and guests overlap on this host; these times are records,
not latency targets. Record job count, guest cores, stage durations, suite
results, and watchdog limits whenever regenerating the tables.

## 11. Applying the Method to a Flight Workload (cFS)

Sections 3 to 10 drive the kernel with Alpine test suites. The same
checkpoint, reconstruct, and differential steps also measure which kernel code a
real application reaches. `max-coverage/Dockerfile.cfs-gcov` does this for the
[Hello cFS](./HelloCFS.md) workload: the Hello cFS kernel recipe plus whole-kernel
GCOV, the pinned cFS tree as one static musl ELF, and a PID 1 harness that
takes a checkpoint at each workload phase.

### 11.1 What Changed From the Alpine Walkthrough

| Piece              | Alpine suites (Sections 3 to 5)                 | cFS run                                                                                 | Reason                                                                                                                                                                        |
| :----------------- | :---------------------------------------------- | :-------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Checkpoint emitter | `system()` runs `find`, `tar`, `gzip`, `base64` | [`gcov_checkpoint.h`](./max-coverage/gcov_checkpoint.h) uses `open`/`read`/`write` only | A flight-style rootfs has no shell, and every process a shell starts would be counted as workload coverage. Output is an uncompressed tar.                                    |
| Stage list         | Four names hard-coded in the scripts            | `MAXCOV_STAGES` (ordered, space or comma separated)                                     | `diff_gcov.py` and `subsystem_table.py` serve any workload; unset, the Alpine defaults apply and their output is unchanged.                                                   |
| Harness footprint  | Stage 0 only                                    | Stage 0 plus a process-control stage                                                    | cFS runs as a child of the harness through a pipe. Stage 1 runs a trivial child the same way first, so fork, exec, pipe, exit and wait are already counted before cFS starts. |
| Workload driver    | `stress-ng`, `/proc` traversal, Syzkaller       | cFS startup, scheduler steady state, UDP ground commands from `cmdUtil`                 | These are the phases a cFS deployment goes through.                                                                                                                           |
| Pass gate          | None (exploration; suite failures are recorded) | [`cfs-expected-log.txt`](./max-coverage/cfs-expected-log.txt) strings must appear       | A run where cFS did not reach `OPERATIONAL`, or a command did not reach its application, must not produce numbers.                                                            |
| Run-to-run repeat  | Edit and rebuild                                | `--build-arg RUN_ID=<n>` repeats only the QEMU run and analysis                         | Measures the noise floor without rebuilding the kernel or cFS.                                                                                                                |

The harness is [`init-cfs-gcov.c`](./max-coverage/init-cfs-gcov.c). Its stages are:

| Stage | Name                     | What runs                                                                                                                |
| :---- | :----------------------- | :----------------------------------------------------------------------------------------------------------------------- |
| 0     | `STAGE0_HARNESS`         | Boot, mounts, loopback bring-up. No child exists yet.                                                                    |
| 1     | `STAGE1_PROCESS_CONTROL` | `cmdUtil --help` with stdout through a pipe: the control for process lifecycle.                                          |
| 2     | `STAGE2_CFE_STARTUP`     | `core-cpu1` started; wait for `OPERATIONAL state`, then 5 s.                                                             |
| 3     | `STAGE3_STEADY_STATE`    | 10 s with no commands; scheduler-driven periodic traffic only.                                                           |
| 4     | `STAGE4_GROUND_COMMANDS` | NOOP to ES, EVS, SB, TBL, TIME, `ci_lab`, `sample_app`, `to_lab`; ES Query All; SB routing dump; `to_lab` enable output. |

The run, from the harness's point of view:

```mermaid
sequenceDiagram
    autonumber
    participant H as PID 1 harness
    participant C as cmdUtil
    participant F as cFS core-cpu1
    participant L as Serial log
    participant A as Host analysis scripts

    H->>L: stage 0 checkpoint, harness only
    H->>C: cmdUtil --help through a pipe, the control
    C-->>H: usage text, exit 0
    H->>L: stage 1 checkpoint, process lifecycle
    H->>F: fork and exec core-cpu1, stdout through a pipe
    F-->>H: startup log until OPERATIONAL state
    H->>L: stage 2 checkpoint, cFE startup
    H->>H: wait 10 s with no commands
    H->>L: stage 3 checkpoint, steady state
    loop Each ground command
        H->>C: cmdUtil with pktid and cmdcode
        C->>F: UDP datagram to ci_lab port 1234
        F-->>H: EVS event on stdout
    end
    H->>H: find es_apps.dat and sb_route.dat
    H->>L: stage 4 checkpoint, ground commands
    L->>A: gate on cfs-expected-log.txt, extract the five archives
    A->>A: reconstruct, diff_gcov, stage_delta, subsystem_table
```

### 11.2 Build, Test, Measure

Run from the repository root:

```sh
docker build -f docs/minimal-linux/max-coverage/Dockerfile.cfs-gcov -t maxcov-cfs .
docker run --rm maxcov-cfs                                                # metrics and progression
docker run --rm maxcov-cfs cat /workspace/stage-deltas.txt                # kernel lines each phase adds
docker run --rm maxcov-cfs cat /workspace/subsystem-table.md              # per-directory partition
docker run --rm maxcov-cfs cat /workspace/unreached-ranking.txt           # linked code never executed
```

The build fails if a Kconfig prerequisite is dropped, any line in
`cfs-expected-log.txt` is missing from the console, the harness reports a
failure, a checkpoint is empty or invalid, or the unit inventory changes between
stages. To repeat only the guest run:

```sh
docker build -f docs/minimal-linux/max-coverage/Dockerfile.cfs-gcov --build-arg RUN_ID=2 -t maxcov-cfs-r2 .
```

To compare the same stage across two runs, copy one run's stage directories into the other
image's `/workspace/linux` and run
`stage_delta.py <run1>/<stage> <stage>` there. Lines gained show one direction of variation, lines
lost the other.

### 11.3 Recorded Results

Recorded 2026-11-15 on the host in [Section 10](#10-measurement-environment-core-count--timing-record),
GCC 13.3.0 kernel, Bootlin musl GCC 15.3.0 for cFS, QEMU 8.2.2, one vCPU, 1024 MiB.
The instrumented kernel has 248,641 linked DWARF SLOC and a 10,248,200 B `Image`; the gcov
executable-line denominator is 310,619. The guest run takes 65 to 70 s.

| Stage                    | Run 1 cumulative lines | Run 1 new | Run 1 % | Run 2 cumulative lines | Run 3 cumulative lines |
| :----------------------- | ---------------------: | --------: | ------: | ---------------------: | ---------------------: |
| `stage0_harness`         |                 61,737 |    61,737 |  19.88% |                 61,754 |                 61,938 |
| `stage1_process_control` |                 65,389 |     3,652 |  21.05% |                 65,416 |                 65,607 |
| `stage2_cfe_startup`     |                 70,115 |     4,726 |  22.57% |                 70,124 |                 70,316 |
| `stage3_steady_state`    |                 70,116 |         1 |  22.57% |                 70,150 |                 70,334 |
| `stage4_ground_commands` |                 73,528 |     3,412 |  23.67% |                 73,562 |                 73,734 |

Runs 1 and 2 used the same binary (`--build-arg RUN_ID=1` and `2`). Run 3 is the final rebuild after
lint-driven edits (C-style casts removed from the checkpoint header) that were not meant to change
behavior.

cFS adds 8,139 kernel lines in 217 files over the process-control baseline (stage 1 to stage 4).
The largest contributors, each traceable to a cFS or OSAL feature:

| Source file                  | New lines | Likely cFS / OSAL consumer (inferred from the feature, not traced)       |
| :--------------------------- | --------: | :----------------------------------------------------------------------- |
| `net/ipv4/udp.c`             |       615 | `ci_lab` and `to_lab` UDP sockets; `cmdUtil` send side                   |
| `net/core/dev.c`             |       373 | Loopback transmit and receive of those datagrams                         |
| `ipc/mqueue.c`               |       327 | OSAL queues (`mq_open`, `mq_send`, `mq_receive`) behind the Software Bus |
| `net/ipv4/ip_output.c`       |       279 | UDP transmit                                                             |
| `kernel/signal.c`            |       276 | OSAL task and timer signalling                                           |
| `kernel/sched/rt.c`          |       262 | `SCHED_RR` real-time tasks selected by `OS_Posix_GetSchedulerParams()`   |
| `kernel/time/posix-timers.c` |       225 | `timebase_posix_clock` and OSAL timers                                   |
| `kernel/futex/pi.c`          |       217 | `PTHREAD_PRIO_INHERIT` table mutexes                                     |
| `ipc/shm.c`                  |       176 | `CFE_PSP` `shmget` segments (CDS, reset, user reserved)                  |

By phase, startup adds 4,726 lines (`kernel/` +2,274, `ipc/` +649, `fs/` +430), steady state
adds none beyond noise, and ground commands add 3,412 lines, mostly in `net/` (8,182 to 10,484)
and the networking headers under `include/`. Every file-writing command was confirmed: after the last
checkpoint the harness finds `es_apps.dat` (2,528 B) and `sb_route.dat` (2,872 B) under the
volatile volume's backing directory.

**Noise floor.** Runs 1 and 2 (same binary) differed per stage by at most 57 lines gained and 39
lost, under 0.1% of 73,528, in 6 to 11 files such as `kernel/workqueue.c`,
`kernel/time/timekeeping.c`, `include/linux/rhashtable.h`, and `kernel/sched/core.c`. Run 3 was
higher than runs 1 and 2 in every stage, by 172 to 218 lines, and 132 of the difference is one file,
`kernel/locking/mutex.c`:
a contended-mutex path that only some boots reach. So the practical floor is a few dozen lines
per file, plus occasional single-file jumps of about 100 lines in locking and scheduler code.
Stage 3 shows the same effect: 1 new line in run 1, 26 in run 2, 18 in run 3. Deltas in the
thousands, such as the cFS startup and command stages, are well above this; treat a difference
smaller than about 200 lines, or any difference confined to `kernel/locking/`, `kernel/sched/`, or
`kernel/time/`, as noise until a repeat run confirms it.

### 11.4 Attribution Limits and Next Steps

- **GCOV is whole-kernel, not per-task.** It cannot say which cFS application caused a line. The
  stages separate phases, not applications. Per-application attribution needs one boot per
  application set (vary `cf/cfe_es_startup.scr`) compared with `stage_delta.py`, or KCOV in the
  application's own threads.
- **Only the applications in the startup script run:** `sch_lab`, `ci_lab`, `to_lab`, `sample_app`
  and the two libraries. `cf`, `hs`, `md`, `cs`, `fm`, `lc`, `sc`, `ds` and `hk` are linked in but
  never started, so their kernel paths are not in these numbers.
- **Stage 4 includes the ground client's send side.** `cmdUtil` creates the socket and sends the
  datagram; the receive side, the command handling, and `to_lab` telemetry are cFS. GCOV cannot
  separate the two halves of a loopback exchange. The 205 `net/ipv4/icmp.c` lines in stage 4 are
  consistent with `to_lab` telemetry to 127.0.0.1 with no listener, which was not checked
  separately.
- **cFS runs as a child of the harness here**, not as PID 1 as in [Hello cFS Section 3](./HelloCFS.md).
  The control stage removes the generic process-lifecycle cost, but cFS still sees a parent,
  a pipe on stdout, and a different `init` environment.
- **User-space cFS lines are not measured.** This is kernel coverage while cFS runs.
- **The pruning loop is not applied yet.** `unreached-ranking.txt` lists the linked code stage 4
  never executed (`net/core/dev.c`, `net/core/filter.c`, `net/ipv4/tcp_input.c`, and others);
  Section 8 applied to this kernel is the next step.

## 12. References & Navigation

- [Hello Init (Practice)](./HelloInit.md) — foundational practice walkthrough and single-syscall reachability baseline.
- [Hello cFS](./HelloCFS.md) — flight application scenario applying minimization to NASA cFS.
- [Software Minimization](../SoftwareMinimization.md) — parent framing document on aerospace kernel minimization and assurance boundaries.
- [AI Testing Steering Notes](./TestingSteeringNotes.md) — reviewer and agent validation steering notes.
- [Kernel Config Analysis](./KernelConfigAnalysis.md) — historical reference minimal configurations and SLOC comparisons.
- [Kernel Complexity](./KernelComplexity.md) — defining and measuring build-time and runtime complexity.
- [Certification Progression](./CertificationProgression.md) — assurance level progression (DO-178C, DO-297, AMC 20-193).

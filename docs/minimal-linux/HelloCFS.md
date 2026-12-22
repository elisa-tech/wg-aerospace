<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->
<!-- markdownlint-disable MD013 -->

# Hello cFS (Flight Workload)

This document applies the kernel minimization discipline to the NASA Core Flight
System (cFS), following the methodology established in [Hello Init (Practice)](./HelloInit.md).
It provides the initial baseline, syscall discovery, and observation tables for
evaluating cFS directly as PID 1 in a minimal Linux environment.

This analysis targets ARM64. For the separate RV64 analysis, see
[Hello cFS: RV64](./HelloCFS-RV64.md); for a comparison of the recorded
baselines, see [Architecture comparison](./HelloCFS-ArchitectureComparison.md).

## Table of Contents

- [Hello cFS (Flight Workload)](#hello-cfs-flight-workload)
  - [Table of Contents](#table-of-contents)
  - [1. Prerequisites](#1-prerequisites)
  - [2. Environment](#2-environment)
  - [3. Step 0: Initial cFS Flight Workload Baseline](#3-step-0-initial-cfs-flight-workload-baseline)
    - [Kernel Configuration Requirements Discovered for cFS PID 1](#kernel-configuration-requirements-discovered-for-cfs-pid-1)
    - [3.1 Build](#31-build)
    - [3.2 Test](#32-test)
    - [3.3 Measure](#33-measure)
  - [4. Step 1: Syscall Discovery (QEMU GDB Stub)](#4-step-1-syscall-discovery-qemu-gdb-stub)
    - [4.1 Build](#41-build)
    - [4.2 Test](#42-test)
    - [4.3 Measure](#43-measure)
  - [5. Measure and Record: Observation Tables](#5-measure-and-record-observation-tables)
    - [Measurement Denominators and SLOC Accounting](#measurement-denominators-and-sloc-accounting)
    - [5.1 Experiment Artifacts and Provenance Anchor](#51-experiment-artifacts-and-provenance-anchor)
    - [5.2 Build and Sizing Iteration Record](#52-build-and-sizing-iteration-record)
    - [5.3 User Space Footprint (Static vs Deployed)](#53-user-space-footprint-static-vs-deployed)
    - [5.4 Runtime Coverage (KCOV) Symbolized Reachability](#54-runtime-coverage-kcov-symbolized-reachability)
  - [Appendix 1. References](#appendix-1-references)
  - [Appendix 2. Step 1 Syscall Trace Cross-Compare](#appendix-2-step-1-syscall-trace-cross-compare)
    - [Trace Metrics](#trace-metrics)
    - [Syscalls Used per C Library](#syscalls-used-per-c-library)

## 1. Prerequisites

Before evaluating cFS:

- **Practice walkthrough:** Review [Hello Init (Practice)](./HelloInit.md)
  for the baseline PID 1 launch, feature probing, and SLOC measurement mechanics.
- **Aerospace context:** Review [Software Minimization](../SoftwareMinimization.md)
  for safety-critical framing and assurance boundaries.
- **cFS Compilation Reference:** See [Building cFS](../../demos/docs/Build-cFS.md) and [Rob Woolley's cFS Compilation Environment Recipe](https://gist.github.com/robwoolley/04ea0872a8ceb6cf7d3fa0ebab180b64#file-gistfile1-txt)
  for full cFS submodule provisioning (`cfe`, `osal`, `psp`), ARM64 CMake toolchain configuration (`aarch64-linux-gnu-gcc`), and staging `core-cpu1` with its `cf/` runtime directory into the initramfs.

## 2. Environment

This walkthrough uses containerized builds executed from the repository root. Dedicated step Dockerfiles in [docs/minimal-linux/hello-cfs/](./hello-cfs/README.md) encapsulate the complete cross-toolchain, kernel checkout, initramfs packing, sizing, and QEMU execution:

- `docs/minimal-linux/hello-cfs/Dockerfile.step0-cfs-baseline`
- `docs/minimal-linux/hello-cfs/Dockerfile.step1-cfs-prune`

> **Interactive Debugging Console & Bind-Mounting Local Sources:**
> Each container image includes `vim`, `kernel-sloc` on `PATH`, and all cross-compilation utilities. To launch an interactive debug shell inside any built image to inspect the kernel tree (`/workspace/linux`), generated `.config`, or staged `rootfs` instead of launching QEMU directly:
>
> ```sh
> docker run --rm -it --entrypoint bash hellocfs-step0
> ```
>
> To bind-mount a local Linux tree (e.g. `./linux`) over `/workspace/linux`:
>
> ```sh
> docker run --rm -it \
>     -v "$(pwd)/linux:/workspace/linux" \
>     --entrypoint bash \
>     hellocfs-step0
> ```

## 3. Step 0: Initial cFS Flight Workload Baseline

Evaluates full NASA cFS (`core-cpu1`) directly as PID 1 without a service manager. To avoid LGPL static-linking constraints and eliminate dynamic loader overhead in the minimal rootfs, cFS and its core applications (`cfe_assert`, `sample_lib`, `sch_lab`, `ci_lab`, `to_lab`, `sample_app`, `cf`, `hs`, `md`, `cs`, `fm`, `lc`, `sc`, `ds`, `hk`) are cross-compiled using the Bootlin `aarch64--musl` toolchain (`aarch64--musl--stable-2026.08-1` on `x86_64`, with fallback to the host cross-compiler on non-`x86_64` hosts) and linked into a single static ELF binary via OSAL's static loader (`OSAL_CONFIG_INCLUDE_STATIC_LOADER=TRUE`, `STATIC_APPLIST`, and `STATIC_SYMLIST`).

### Kernel Configuration Requirements Discovered for cFS PID 1

Starting from `make tinyconfig`, each kernel feature below was added in response to concrete runtime requirements during cFS initialization:

| Kconfig Options                                                   | cFS / OSAL / PSP Consumer                                      | Observed Failure When Omitted                                                              |
| ----------------------------------------------------------------- | -------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `PRINTK`, `TTY`, `SERIAL_AMBA_PL011`, `SERIAL_AMBA_PL011_CONSOLE` | Kernel & `OS_printf` console output                            | No serial console output on QEMU `virt` (`ttyAMA0`)                                        |
| `BINFMT_ELF`, `BLK_DEV_INITRD`                                    | Kernel initramfs unpack & ELF loader                           | Kernel cannot unpack `initramfs-cfs.cpio.gz` or execute `/init` (`core-cpu1`)              |
| `FUTEX`, `RT_MUTEXES` (selects `FUTEX_PI`)                        | `OS_Posix_TableMutex_Init()` (`PTHREAD_PRIO_INHERIT`)          | `OS_Posix_TableMutex_Init():233:Error: pthread_mutex_init failed: Operation not supported` |
| `POSIX_TIMERS`                                                    | `timebase_posix_clock` & OSAL timers (`clock_gettime`)         | POSIX clock / timer creation failure in `CFE_PSP` timebase initialization                  |
| `POSIX_MQUEUE`                                                    | `OS_QueueCreate_Impl()` (`mq_open`, `mq_unlink`)               | Software Bus message queue creation failure (`ENOSYS`)                                     |
| `SHMEM`, `TMPFS`, `SYSVIPC`                                       | `CFE_PSP` (`shmget` CDS/Reset/User segments) & `/tmp` RAM disk | `CFE_PSP - Cannot shmget CDS Shared memory Segment: Function not implemented`              |
| `NET`, `INET`                                                     | `CI_LAB` (UDP port 1234) & `TO_LAB` telemetry sockets          | Socket creation failure (`EAFNOSUPPORT`) in command ingest and telemetry apps              |

> **Rootfs Directory Note (`OS_FileSysStartVolume_Impl`):**
> In addition to kernel Kconfig options, `OS_FileSysStartVolume_Impl()` probes `/dev/shm`, `$TMPDIR`, `/var/tmp`, and `/tmp` for a writable directory to back cFS volatile (`RAM`) volumes. If none of those directories exist in the cpio archive, cFS aborts during early init with:
> `CFE_ES_InitializeFileSystems: Error Creating Volatile(RAM) Volume. EC = -106`.
> Creating `/tmp` and `/dev/shm` in the staged initramfs resolves this without mounting a separate filesystem.

### 3.1 Build

Build the initial baseline image using its dedicated Dockerfile:

```sh
docker build -f docs/minimal-linux/hello-cfs/Dockerfile.step0-cfs-baseline -t hellocfs-step0 .
```

### 3.2 Test

Boot the kernel under QEMU emulation:

```sh
docker run --rm -it hellocfs-step0
```

**Expected Console Output:**

```text
Booting Linux on physical CPU 0x0000000000 [0x411fd070]
Linux version 7.3.0-rc5 (...) (aarch64-linux-gnu-gcc ...) #1 SMP PREEMPT ...
Serial: AMBA PL011 UART driver
printk: console [ttyAMA0] enabled
Unpacking initramfs...
Run /init as init process
CFE_PSP: Default Reset SubType = 1
CFE_PSP: Default CPU ID = 1
CFE_PSP: Default Spacecraft ID = 66
CFE_PSP: Default CPU Name: cpu1
OS_Posix_GetSchedulerParams():208:Policy 1: available, min-max: 1-99
OS_Posix_GetSchedulerParams():208:Policy 2: available, min-max: 1-99
OS_Posix_TaskAPI_Impl_Init():401:Selected policy 2 for RT tasks, root task = 99
CFE_PSP: initializing module 'soft_timebase' with ID 0110ff00
CFE_PSP: Instantiated software timebase 'cFS-Master' running at 10000 usec
CFE_PSP: initializing module 'timebase_posix_clock' with ID 0110ff01
CFE_PSP: Using POSIX monotonic clock as CFE timebase
...
CFE_PSP: Starting the cFE with a POWER ON reset.
1980-001-00:00:01.32100 CFE_ES_SetupResetVariables: POWER ON RESET due to Power Cycle (Power Cycle).
1980-001-00:00:01.32275 CFE_ES_Main: CFE_ES_Main in EARLY_INIT state
1980-001-00:00:01.32401 CFE_ES_Main: CFE_ES_Main entering CORE_STARTUP state
EVS Port1 1980-012-14:03:20.06811 66/1/CFE_ES 1: cFE ES Initialized: CFE_ES v7.0.2-rc1-oss (Draco) DEV BUILD, based on v7.0.1, EDS disabled
...
1980-012-14:03:20.61639 CI_LAB listening on UDP port: 1234
EVS Port1 1980-012-14:03:20.61666 66/1/CI_LAB 3: CI Lab Initialized.CI Lab App v7.0.2-rc1-oss (Draco) DEV BUILD, based on v7.0.1, EDS disabled
EVS Port1 1980-012-14:03:20.61996 66/1/TO_LAB 1: TO Lab Initialized.TO Lab v7.0.2-rc1-oss (Draco) DEV BUILD, based on v7.0.1, EDS disabled, Awaiting enable command.
EVS Port1 1980-012-14:03:20.62147 66/1/SAMPLE_APP 1: Sample App Initialized.Sample App v7.0.2-rc1-oss (Draco) DEV BUILD, based on v7.0.1, EDS disabled
1980-012-14:03:20.65044 CFE_ES_Main: CFE_ES_Main entering APPS_INIT state
1980-012-14:03:20.65068 CFE_ES_Main: CFE_ES_Main entering OPERATIONAL state
EVS Port1 1980-012-14:03:20.67581 66/1/TO_LAB 19: L549 TO Lab subscribed to 31 messages from the table
EVS Port1 1980-012-14:03:22.00083 66/1/CFE_TIME 21: Stop FLYWHEEL
```

_Pass criterion:_ Kernel unpacks the rootfs, launches `core-cpu1` directly as PID 1 (`/init`), initializes OSAL (selecting `SCHED_RR` policy 2 for RT tasks) and CFE core services (`CFE_ES`, `CFE_EVS`, `CFE_SB`, `CFE_TBL`, `CFE_TIME`), loads the statically linked applications (`cfe_assert`, `sample_lib`, `sch_lab`, `ci_lab`, `to_lab`, `sample_app`) and tables from `/cf`, enters `OPERATIONAL` state, and transitions out of time flywheel mode (`Stop FLYWHEEL`) without panic. (Press `Ctrl-a` then `x` to exit QEMU).

### 3.3 Measure

Display the consolidated metrics report:

```sh
docker run --rm hellocfs-step0 cat /workspace/metrics.txt
```

_(Optional)_ Extract raw measurement files to host:

```sh
docker run --rm hellocfs-step0 cat /workspace/linux/sloc-dwarf.txt > sloc-dwarf-cfs-step0.txt
docker run --rm hellocfs-step0 cat /workspace/linux/linked.json > linked-cfs-step0.json
```

---

## 4. Step 1: Syscall Discovery (QEMU GDB Stub)

Discovers which system calls cFS issues, as the input for deciding which kernel options can be pruned. It applies the non-intrusive method of [Hello Init, Appendix 2](./HelloInit.md#appendix-2-non-intrusive-syscall-tracing-via-qemu-gdb-stub) ([Dockerfile.gdb-stub-tracing](./hello-init/Dockerfile.gdb-stub-tracing)) to the cFS workload:

- Builds the same kernel as Step 0 and a static cFS (`core-cpu1`) linked against the C library chosen with the `LIBC` build argument. The kernel layers are identical to `Dockerfile.step0-cfs-baseline` and independent of `LIBC`, so Docker builds the kernel once and reuses it for all three scenarios.
- Launches QEMU paused (`-S -gdb tcp:127.0.0.1:1234`, `nokaslr`) with `-icount shift=0,sleep=off`, so guest time advances with executed instructions instead of host time.
- Connects host `gdb-multiarch` and traps every EL0 syscall entry at `do_el0_svc`, logging the syscall number (`regs->regs[8]`) and arg0 (`regs->regs[0]`). cFS is the only user space process (PID 1 and its threads), so every captured entry belongs to the cFS workload.
- Resolves syscall numbers to names from the built kernel's `unistd` header and writes the distinct syscall set with call counts.

> **Why `-icount`:** Without it, every traced syscall stops the guest for the GDB round trip while guest time keeps running. The 10 ms soft timebase thread then consumes the time, a core app does not reach RUNNING within `CFE_PLATFORM_CORE_MAX_STARTUP_MSEC` (30 s), and `CFE_ES_CreateObjects()` calls `CFE_PSP_Panic(CFE_PSP_PANIC_CORE_APP)`, which aborts PID 1. With `-icount`, tracing overhead does not change what cFS sees as elapsed time. GDB also runs with `set breakpoint always-inserted on`, which avoids re-inserting the breakpoints at every stop and speeds up the trace.
>
> **Limitation:** The trace is dynamic. It lists only syscalls cFS issued during the trace window (boot, init, and early OPERATIONAL state). Paths not exercised in that window (for example ground commands, error handling, processor reset, table loads) do not appear. Treat the list as a lower bound.

Run the whole sequence once for each C library scenario. The same cFS source can issue different syscalls depending on the C library, so each scenario gets its own syscall list:

| `LIBC` value     | C library | User space toolchain                        | Host requirement |
| ---------------- | --------- | ------------------------------------------- | ---------------- |
| `musl` (default) | musl      | Bootlin `aarch64--musl--stable-2026.08-1`   | x86_64           |
| `uclibc`         | uClibc-ng | Bootlin `aarch64--uclibc--stable-2026.08-1` | x86_64           |
| `glibc`          | glibc     | Bootlin `aarch64--glibc--stable-2026.08-1`  | x86_64           |

### 4.1 Build

Build one image per C library, tagging each so the results can be compared:

```sh
for libc in musl uclibc glibc; do
    docker build -f docs/minimal-linux/hello-cfs/Dockerfile.step1-cfs-prune \
        --build-arg LIBC=$libc -t hellocfs-step1-$libc .
done
```

An unsupported `LIBC` value fails the build. All three scenarios use the same Bootlin release (same GCC), so they differ only by C library. The Bootlin toolchains are x86_64 binaries: on other hosts `musl` and `uclibc` fail, and `glibc` falls back to the Ubuntu `aarch64-linux-gnu` toolchain from apt. That is a different GCC, so those results are not directly comparable to x86_64 runs. `metrics.txt` records which toolchain was used.

Every syscall stops the guest at a breakpoint, so cFS runs much slower than in Step 0. The trace window defaults to 300 host seconds and must cover boot, cFS init, and the switch to OPERATIONAL state. The build fails if cFS terminates during the trace, if it does not reach OPERATIONAL, or if the trace lacks `mq_open`. Extend the window if the trace is cut short:

```sh
docker build -f docs/minimal-linux/hello-cfs/Dockerfile.step1-cfs-prune \
    --build-arg LIBC=musl --build-arg TRACE_SECONDS=600 -t hellocfs-step1-musl .
```

### 4.2 Test

The container does not boot QEMU interactively. It prints the distinct syscalls captured during the build (`<nr> <name> <count>`):

```sh
docker run --rm hellocfs-step1-musl
```

### 4.3 Measure

Display the trace summary (C library, static ELF size, window, invocations captured, distinct syscalls, and the syscall list) and save the used-syscall names for each scenario:

```sh
for libc in musl uclibc glibc; do
    docker run --rm hellocfs-step1-$libc cat /workspace/metrics.txt
    docker run --rm hellocfs-step1-$libc cat /workspace/cfs-syscalls-used.names > cfs-syscalls-used.$libc.names
done
```

Output files under `/workspace` in the image:

| File                      | Content                                                                   |
| ------------------------- | ------------------------------------------------------------------------- |
| `cfs-syscalls.log`        | Raw trace, one `syscall=<nr> arg0=<value>` line per syscall entry         |
| `cfs-syscalls-used.txt`   | Distinct syscalls used: `<nr> <name> <count>`                             |
| `cfs-syscalls-used.names` | Used syscall names only, one per line (input for the unused-syscall diff) |
| `syscall-names.txt`       | `<nr> <name>` for every syscall of this kernel's ARM64 table              |
| `metrics.txt`             | Formatted summary printed at the end of the build                         |

---

## 5. Measure and Record: Observation Tables

### Measurement Denominators and SLOC Accounting

To ensure consistent comparison across tables, this walkthrough tracks three primary source line metrics:

- **Base Linked DWARF SLOC (Uninstrumented):** Total unique source lines linked into `vmlinux` for the target configuration (measured via `kernel-sloc dwarf vmlinux`).
- **Compiled Source SLOC:** Total lines across all source files compiled into the build, derived from `compile_commands.json` (measured via `kernel-sloc kernel .`).
- **KCOV-Instrumented Linked DWARF SLOC:** Total linked source lines with KCOV compiler trace callbacks enabled, providing the exact denominator for single-syscall reachability calculations.

### 5.1 Experiment Artifacts and Provenance Anchor

Anchoring cFS experiment parameters ensures reviewable and reproducible metrics:

| Parameter                 | Recorded Value / Anchor                                                                                                                                                                                                                                           |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Execution Environment** | Standalone containerized builds (`ubuntu:24.04`, `docs/minimal-linux/hello-cfs/Dockerfile.step*`)                                                                                                                                                                 |
| **Kernel Repository**     | `https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux-stable.git` (`ARG KERNEL_REPO`)                                                                                                                                                                     |
| **Release Tag / Commit**  | `v7.3-rc5` (`ARG KERNEL_TAG`, tag commit `72d3fcf802c4`)                                                                                                                                                                                                          |
| **cFS Repository & Pin**  | `https://github.com/nasa/cFS.git` (`ARG CFS_COMMIT=1ca3a956d05348d2dce22447fa5eda74ddd89a55`, Draco `v7.0.2-rc1`)                                                                                                                                                 |
| **Target Architecture**   | `arm64` (`ARCH=arm64`, `CROSS_COMPILE=aarch64-linux-gnu-`)                                                                                                                                                                                                        |
| **Kernel Toolchain**      | GCC `13.3.0` (`aarch64-linux-gnu-gcc`), GNU ld `2.42` (`binutils-aarch64-linux-gnu`)                                                                                                                                                                              |
| **User Space Toolchain**  | Step 0: Bootlin `aarch64--musl--stable-2026.08-1` (GCC `15.3.0`, musl libc; SHA-256 `b388c480a48e...`). Step 1 adds `aarch64--uclibc--stable-2026.08-1` (SHA-256 `0ff5ef22c174...`) and `aarch64--glibc--stable-2026.08-1` (SHA-256 `0213efac9b55...`) via `LIBC` |
| **SLOC Helper / Counter** | `scripts/kernel-sloc` (SHA-256 `4f83ebd27759f6bff2d696260e665849575d1b31a5940676a57140f8c94e4f40`); `cloc` `1.98`                                                                                                                                                 |
| **Emulator Environment**  | QEMU `8.2.2` (`qemu-system-aarch64`, `-machine virt -cpu cortex-a57`), one vCPU                                                                                                                                                                                   |

### 5.2 Build and Sizing Iteration Record

| Configuration Step        | Adjustment / Kconfig Delta                                                                 | DWARF SLOC  | Compiled Source SLOC    | Raw Image             | Compressed Image (`.gz`) |
| ------------------------- | ------------------------------------------------------------------------------------------ | ----------- | ----------------------- | --------------------- | ------------------------ |
| `0. Initial cFS baseline` | `tinyconfig` + UART + `INITRD` + `FUTEX_PI` + `POSIX_TIMERS`/`MQUEUE` + `SYSVIPC` + `INET` | **203,682** | **538,768** (801 files) | 4,562,952 B (4.56 MB) | 1,865,171 B (1.87 MB)    |
| `1. Syscall discovery`    | None (trace only, kernel unchanged from Step 0; run for `LIBC=musl`, `uclibc`, `glibc`)    | n/a         | n/a                     | n/a                   | n/a                      |

Record the Step 1 results per C library:

| `LIBC`   | Toolchain (GCC)           | Static ELF (unstripped) | Syscall invocations captured | Distinct syscalls used | Trace status (300 s window)               |
| -------- | ------------------------- | ----------------------- | ---------------------------- | ---------------------- | ----------------------------------------- |
| `musl`   | Bootlin musl (`15.3.0`)   | 2,696,256 B (2.70 MB)   | 27,831                       | 46                     | Complete: reached `OPERATIONAL`, no panic |
| `uclibc` | Bootlin uclibc (`15.3.0`) | 3,093,240 B (3.09 MB)   | 28,887                       | 47                     | Complete: reached `OPERATIONAL`, no panic |
| `glibc`  | Bootlin glibc (`15.3.0`)  | 3,760,808 B (3.76 MB)   | 26,854                       | 50                     | Complete: reached `OPERATIONAL`, no panic |

The invocation count depends on how much of the 300 s host window remains after `OPERATIONAL` (the timebase and scheduler loops keep running), so it varies between hosts and runs. The distinct syscall set is the comparable value. Together the three sets cover 55 distinct syscalls (full per-syscall table in [Appendix 2](#appendix-2-step-1-syscall-trace-cross-compare)):

- musl only (vs. glibc): `clock_getres`, `clone`, `nanosleep`, `writev`
- glibc only (vs. musl): `clone3`, `getrandom`, `madvise`, `munmap`, `prlimit64`, `readlinkat`, `rseq`, `set_robust_list`
- uClibc-ng vs. musl: adds `clock_gettime`, `prlimit64`, `set_robust_list`; drops `nanosleep`, `writev`

> **uClibc-ng note:** cFS compiles with `-std=c99 -D_XOPEN_SOURCE=600`. In that mode the uClibc-ng aarch64 `<bits/stat.h>` declares the `st_*time` fields as `int`, so `struct stat` is 104 bytes while the kernel (`newfstatat`) writes 128. The first `stat()` in OSAL `OS_FileSysMountVolume_Impl()` then fails with `*** stack smashing detected ***`. The Step 1 Dockerfile adds `-D_DEFAULT_SOURCE` for `LIBC=uclibc`, which selects the `timespec` layout that matches the kernel.

### 5.3 User Space Footprint (Static vs Deployed)

| Configuration Step        | User Space Component                | Purpose / Description                                              | cFS DWARF SLOC | cFS Compiled SLOC      | Static ELF (unstripped) | Stripped Binary      | `initramfs-cfs.cpio.gz` Archive |
| :------------------------ | :---------------------------------- | :----------------------------------------------------------------- | :------------- | :--------------------- | :---------------------- | :------------------- | :------------------------------ |
| `0. Initial cFS baseline` | `core-cpu1` (`/init` + `/cf/*.tbl`) | Statically linked NASA cFS (`cfe`, `osal`, `psp`, core & lab apps) | **31,342**     | **74,480** (434 files) | 2,696,256 B (2.70 MB)   | 911,232 B (911.2 KB) | 1,018,578 B (1.02 MB)           |

### 5.4 Runtime Coverage (KCOV) Symbolized Reachability

| Kernel Subsystem / File  | Activated Functions | Sample Instruction Addresses | Unique Lines | Observation Scope             |
| :----------------------- | :------------------ | :--------------------------- | :----------- | :---------------------------- |
| _Subsystem path_         | _Function names_    | _PC list_                    | _Line count_ | Baseline cFS execution window |
| **Total Syscall Window** | _PCs_               | —                            | **Lines**    | **Baseline reachability**     |

## Appendix 1. References

- [Kernel Tailoring Guide (Draft PR)](https://matthew-l-weber.github.io/linux/admin-guide/kernel-tailoring.html)
  (`Documentation/admin-guide/kernel-tailoring.rst`) base build, iterate, evaluate, and measurement method.
- [Workload Tracing Guide (Draft PR)](https://matthew-l-weber.github.io/linux/admin-guide/workload-tracing.html)
  (`Documentation/admin-guide/workload-tracing.rst`) syscall and kernel-path discovery, including minimal user space.
- [Hello Init, Appendix 2: Non-Intrusive Syscall Tracing via QEMU GDB Stub](./HelloInit.md#appendix-2-non-intrusive-syscall-tracing-via-qemu-gdb-stub)
  ([Dockerfile.gdb-stub-tracing](./hello-init/Dockerfile.gdb-stub-tracing)) the method reused by Step 1.
- [Software Minimization](../SoftwareMinimization.md) — devcontainer setup,
  aerospace framing, and observations.
- [Hello Init (Practice)](./HelloInit.md) — foundational PID 1 practice walkthrough and measurement baseline.
- [Kernel Config Analysis](./KernelConfigAnalysis.md) — historical reference configuration comparison.

## Appendix 2. Step 1 Syscall Trace Cross-Compare

Results of [Step 1](#4-step-1-syscall-discovery-qemu-gdb-stub) for each `LIBC` scenario (run 2026-12-11, x86_64 host, `docker run --rm hellocfs-step1-<libc> cat /workspace/metrics.txt`). All three traces reached `OPERATIONAL` without a panic.

### Trace Metrics

| Metric                                   | `musl`                            | `uclibc`                          | `glibc`                           |
| ---------------------------------------- | --------------------------------- | --------------------------------- | --------------------------------- |
| User space toolchain (GCC)               | `Bootlin musl (15.3.0)`           | `Bootlin uclibc (15.3.0)`         | `Bootlin glibc (15.3.0)`          |
| Static ELF (unstripped, bytes)           | 2,696,256                         | 3,093,240                         | 3,760,808                         |
| Tracing hook                             | `do_el0_svc (ARM64 EL0 SVC trap)` | `do_el0_svc (ARM64 EL0 SVC trap)` | `do_el0_svc (ARM64 EL0 SVC trap)` |
| Trace window                             | `300 s`                           | `300 s`                           | `300 s`                           |
| Syscall invocations captured             | 27,831                            | 28,887                            | 26,854                            |
| Distinct syscalls used                   | 46                                | 47                                | 50                                |
| Syscall numbers in kernel `unistd` table | 328                               | 328                               | 328                               |

### Syscalls Used per C Library

Call counts from `/workspace/cfs-syscalls-used.txt` (ARM64 syscall number, name, invocations during the trace window); `—` means the syscall was not called. 55 distinct syscalls appear across the three scenarios, 42 of them in all three. Counts for the timebase and scheduler loops (for example `clock_nanosleep`, `rt_sigtimedwait`, `futex`) depend on how long the trace ran after `OPERATIONAL`; compare presence, not counts. **Bold** marks a count at least twice the row median (and at least 10 calls higher), where one C library calls the syscall notably more often than the other two.

| Nr  | Syscall                  | `musl` | `uclibc` | `glibc` | Used by            |
| --- | ------------------------ | -----: | -------: | ------: | ------------------ |
| 25  | `fcntl`                  |      2 |        2 |       2 | all                |
| 29  | `ioctl`                  |      1 |        3 |       1 | all                |
| 34  | `mkdirat`                |      1 |        1 |       1 | all                |
| 46  | `ftruncate`              |      1 |        1 |       1 | all                |
| 56  | `openat`                 |      8 |  **443** |      11 | all                |
| 57  | `close`                  |      8 |        8 |       8 | all                |
| 62  | `lseek`                  |      3 |        3 |       3 | all                |
| 63  | `read`                   |    475 |      475 |     475 | all                |
| 64  | `write`                  |     26 |       84 |      48 | all                |
| 66  | `writev`                 |     23 |        — |       — | musl only          |
| 72  | `pselect6`               |    759 |      696 |     745 | all                |
| 78  | `readlinkat`             |      — |        — |       1 | glibc only         |
| 79  | `newfstatat`             |      6 |        6 |       6 | all                |
| 96  | `set_tid_address`        |      1 |        1 |       1 | all                |
| 98  | `futex`                  |  4,043 |    3,245 |   4,133 | all                |
| 99  | `set_robust_list`        |      — |       15 |      15 | uclibc, glibc only |
| 101 | `nanosleep`              |      1 |        — |       — | musl only          |
| 107 | `timer_create`           |      1 |        1 |       1 | all                |
| 110 | `timer_settime`          |      1 |        1 |       1 | all                |
| 113 | `clock_gettime`          |      — |    6,760 |       — | uclibc only        |
| 114 | `clock_getres`           |      1 |        1 |       — | musl, uclibc only  |
| 115 | `clock_nanosleep`        |     87 |  **228** |      94 | all                |
| 119 | `sched_setscheduler`     |     15 |       15 |      15 | all                |
| 120 | `sched_getscheduler`     |      1 |        1 |       1 | all                |
| 121 | `sched_getparam`         |      1 |        1 |       1 | all                |
| 122 | `sched_setaffinity`      |      5 |        5 |       5 | all                |
| 123 | `sched_getaffinity`      |      1 |        1 |       1 | all                |
| 125 | `sched_get_priority_max` |      2 |       30 |      16 | all                |
| 126 | `sched_get_priority_min` |      2 |       30 |      16 | all                |
| 134 | `rt_sigaction`           |     15 |       18 |      16 | all                |
| 135 | `rt_sigprocmask`         |     50 |        3 |      45 | all                |
| 137 | `rt_sigtimedwait`        | 14,486 |   11,791 |  13,801 | all                |
| 167 | `prctl`                  |     12 |       12 |      12 | all                |
| 172 | `getpid`                 |     10 |   **24** |      10 | all                |
| 175 | `geteuid`                |      3 |        3 |       3 | all                |
| 177 | `getegid`                |      1 |        1 |       1 | all                |
| 180 | `mq_open`                |     10 |       10 |      10 | all                |
| 181 | `mq_unlink`              |     10 |       10 |      10 | all                |
| 182 | `mq_timedsend`           |  1,147 |      830 |   1,094 | all                |
| 183 | `mq_timedreceive`        |  6,556 |    4,070 |   6,178 | all                |
| 194 | `shmget`                 |      3 |        3 |       3 | all                |
| 196 | `shmat`                  |      3 |        3 |       3 | all                |
| 198 | `socket`                 |      1 |        1 |       1 | all                |
| 200 | `bind`                   |      1 |        1 |       1 | all                |
| 208 | `setsockopt`             |      1 |        1 |       1 | all                |
| 214 | `brk`                    |      2 |        5 |       4 | all                |
| 215 | `munmap`                 |      — |        — |       3 | glibc only         |
| 220 | `clone`                  |     14 |       14 |       — | musl, uclibc only  |
| 222 | `mmap`                   |     17 |       15 |      17 | all                |
| 226 | `mprotect`               |     14 |       14 |      17 | all                |
| 233 | `madvise`                |      — |        — |       3 | glibc only         |
| 261 | `prlimit64`              |      — |        1 |       2 | uclibc, glibc only |
| 278 | `getrandom`              |      — |        — |       2 | glibc only         |
| 293 | `rseq`                   |      — |        — |       1 | glibc only         |
| 435 | `clone3`                 |      — |        — |      14 | glibc only         |

> **vDSO calls are not traced:** musl and glibc service `clock_gettime` through the vDSO, which runs in user space and never enters `do_el0_svc`, so the call is missing from their lists. The uClibc-ng build makes the real syscall (6,760 calls). Treat vDSO-backed calls (`clock_gettime`, `gettimeofday`, `clock_getres`) as used by every scenario when mapping syscalls to kconfig options. The uClibc-ng build also opens files far more often (`openat` 443 vs. 8 and 11).
>
> **rseq** as an example is likely used by glibc and is likely not implemented in the kernel.  The kernel still allows these calls, but returns gracefully.

<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Hello cFS: RV64 baseline and runtime syscall discovery

This directory documents the RV64 cFS-on-Linux experiment, keeping its toolchain, kernel
configuration, tracing implementation, and results separate from the ARM64 workflow. It covers two
stages. Step 0 builds the pinned cFS workload with a minimal RV64 Linux kernel, boots cFS as PID 1
in QEMU, validates the static ELF, and records nine footprint measurements. Step 1 traces
syscall-entry events during startup and early `OPERATIONAL` execution, compares statically linked
musl, uClibc, and glibc variants, and resolves observed syscall numbers against the pinned RISC-V
Linux syscall table.

## Step 0: RV64 baseline

### Target

| Component                | Configuration                                                            |
| ------------------------ | ------------------------------------------------------------------------ |
| Architecture / ABI       | RV64GC / LP64D                                                           |
| QEMU machine             | `virt`, CPU `rv64`, one hardware thread, 512 MiB RAM                     |
| Firmware                 | OpenSBI `fw_dynamic`                                                     |
| Linux kernel             | `v7.3-rc5`                                                               |
| NASA cFS source          | commit `1ca3a956d05348d2dce22447fa5eda74ddd89a55`                        |
| Kernel compiler          | Ubuntu `riscv64-linux-gnu` cross-toolchain, GCC 13.3.0                   |
| cFS compiler / C library | Bootlin `riscv64-lp64d--musl--stable-2026.08-1` (GCC 15.3.0, musl 1.2.6) |
| cFS toolchain target     | `riscv64-buildroot-linux-musl`                                           |
| cFS build preset         | `qemu_yocto_linux` (existing cFS RISC-V preset)                          |
| QEMU version             | 8.2.2                                                                    |
| Build environment        | Ubuntu 24.04 container; x86_64 Docker host                               |
| Bootlin toolchains       | Stable 2026.08-1; GCC 15.3.0                                             |
| C libraries              | musl, uClibc, and glibc (Step 1)                                         |
| Runtime tracing          | Linux `raw_syscalls:sys_enter` ftrace tracepoint (Step 1)                |

The existing cFS preset and its `riscv64-poky-linux` configuration filenames are retained for
compatibility. The Dockerfile replaces the Poky SDK compiler settings with Bootlin's
Buildroot-generated RV64 musl toolchain. It does not build Yocto or use a Poky SDK.

The Bootlin archive contains x86_64-hosted compiler executables, so the Docker build host must be
`x86_64`.

#### Build-time compatibility shim

The Dockerfile adds a minimal `execinfo.h` compatibility header to the Bootlin musl sysroot. Its
`backtrace()` function returns `0`; it does not collect stack frames or perform stack unwinding.
Stack-backtrace functionality is therefore unavailable and is not validated by this baseline.

### Build

Run from the `wg-aerospace` repository root. The command below prints the full build output and
saves it to `/tmp/hello-cfs-rv64-build.log`:

```sh
set -o pipefail

docker build \
  --progress=plain \
  -f docs/minimal-linux/hello-cfs/rv64/Dockerfile.step0-cfs-baseline-riscv \
  -t hellocfs-step0-riscv64 . \
  2>&1 | tee /tmp/hello-cfs-rv64-build.log
```

The RV64 baseline Docker image built successfully.

### Run

Boot the kernel and cFS in QEMU:

```sh
docker run --rm -it hellocfs-step0-riscv64
```

The runtime test passes when Linux unpacks the initramfs, starts `/init` (the statically linked
`core-cpu1`) as PID 1, and cFS reaches `CFE_ES_Main entering OPERATIONAL state` without a kernel
panic or PID 1 termination. Exit QEMU with `Ctrl-a` followed by `x`.

#### Recorded boot validation

The RV64 runtime test completed successfully. The observed boot sequence included:

- OpenSBI initialization on the QEMU RISC-V virtual platform.
- Linux `7.3.0-rc5` boot.
- Initramfs unpacking and execution of `/init` as PID 1.
- cFS PSP and OSAL initialization.
- cFE core initialization.
- Startup of `SCH_LAB`, `CI_LAB`, `TO_LAB`, and `SAMPLE_APP`.
- Transition of cFE into the operational state.

The acceptance line was observed:

```text
CFE_ES_Main: CFE_ES_Main entering OPERATIONAL state
```

#### cFS runtime version and application status

The QEMU runtime log reported:

| Runtime field         | Observed value                          |
| --------------------- | --------------------------------------- |
| cFE release           | `v7.0.2-rc1-oss (Draco) DEV BUILD`      |
| cFE version baseline  | based on `v7.0.1`                       |
| OSAL / PSP versions   | `v7.0.2-rc1-oss`                        |
| EDS                   | Disabled                                |
| Mission configuration | `sample`                                |
| TO Lab startup status | Initialized; `Awaiting enable command.` |

`Awaiting enable command` is the status printed by TO Lab after initialization. It is an
application-level message, separate from the cFE operational-state check. The successful cFE
operational transition is confirmed independently by the acceptance line above.

The runtime log also identifies the checked-out mission source as `git:v7.0.1-177-g1ca3a95-dirty`.
The `dirty` suffix reflects local source/configuration modifications made during the build; the
pinned upstream cFS commit remains the source baseline, with the documented build-time configuration
changes applied on top.

### Static ELF validation

The cFS executable was inspected using `file` and `readelf`:

```sh
docker run --rm --entrypoint bash hellocfs-step0-riscv64 -c '
set -e

ELF=/workspace/rootfs/init

echo "=== ELF identification ==="
file "$ELF"

echo "=== ELF architecture ==="
riscv64-linux-readelf -h "$ELF" | grep -E "Class:|Machine:"

echo "=== Dynamic interpreter ==="
if riscv64-linux-readelf -lW "$ELF" | grep -q INTERP; then
    echo "FAIL: Dynamic interpreter exists"
    exit 1
else
    echo "PASS: No dynamic interpreter"
fi

echo "=== Dynamic dependencies ==="
if riscv64-linux-readelf -dW "$ELF" 2>/dev/null | grep -q NEEDED; then
    echo "FAIL: Dynamic dependencies exist"
    exit 1
else
    echo "PASS: No DT_NEEDED dependencies"
fi

echo "=== Shared libraries in rootfs ==="
SHARED_LIB=$(find /workspace/rootfs -type f \
    \( -name "*.so" -o -name "*.so.*" \) -print -quit)

if [ -n "$SHARED_LIB" ]; then
    echo "FAIL: Shared library found: $SHARED_LIB"
    exit 1
else
    echo "PASS: No shared libraries found in rootfs"
fi
'
```

Recorded validation results:

| Check                              | Result       |
| ---------------------------------- | ------------ |
| ELF class                          | ELF64        |
| Machine                            | RISC-V       |
| ABI                                | Double-float |
| Static executable                  | Confirmed    |
| Dynamic interpreter (`PT_INTERP`)  | Absent       |
| Dynamic dependencies (`DT_NEEDED`) | Absent       |
| Shared libraries in rootfs         | None found   |

The Docker build also checks the generated CPU1 OSAL header for the intended loader settings and
verifies that the cFS executable is ELF64/RISC-V with neither a dynamic interpreter nor dynamic
dependencies. These checks fail the image build if those properties regress.

The cFS build configuration disables the OSAL dynamic loader and enables the static loader. The
startup log uses `.so` filenames for configured modules, but those names alone do not establish that
the executable has dynamic ELF dependencies. The ELF inspection above is the evidence for static
linkage.

### Metrics

Print the consolidated Step 0 report:

```sh
docker run --rm hellocfs-step0-riscv64 cat /workspace/metrics.txt
```

#### Measured RV64 baseline

The following values were collected from the successful RV64 Docker build:

| #   | Measurement                       |     RV64 result |
| --- | --------------------------------- | --------------: |
| 1   | cFS DWARF linked SLOC             |    30,575 lines |
| 2   | cFS compiled source SLOC          |    74,480 lines |
| 3   | Raw static ELF size               | 2,926,392 bytes |
| 4   | Stripped static ELF size          |   890,888 bytes |
| 5   | Initramfs archive size            | 1,085,430 bytes |
| 6   | Kernel DWARF linked SLOC          |   162,872 lines |
| 7   | Kernel compiled source SLOC       |   518,833 lines |
| 8   | Raw kernel `Image` size           | 2,938,368 bytes |
| 9   | Compressed kernel `Image.gz` size | 1,456,090 bytes |

The generated `metrics.txt` report records target and toolchain metadata followed by these nine
footprint measurements. The cFS runtime version, EDS setting, and TO Lab startup message above are
observations from the QEMU console log; they are runtime metadata, not additional footprint
measurements emitted by the current `metrics.txt` generator.

Supporting reports are available under `/workspace` in the image:

- `cfs-riscv64-compiled.json`
- `cfs-riscv64-linked.json`
- `cfs-riscv64-sloc-compiled.txt`
- `cfs-riscv64-sloc-dwarf.txt`
- `linux/linked.json`
- `linux/compiled.json`
- `linux/sloc-dwarf.txt`
- `linux/sloc-compiled.txt`

Kernel compiled-source SLOC is best-effort; the Dockerfile allows that command to fail and reports
`N/A` when no result is available. The recorded RV64 build produced 518,833 compiled-source SLOC
across 815 files.

## Step 1: runtime syscall discovery

Build and tracing files:

- `Dockerfile.step1-cfs-prune-riscv`
- `rv64-trace-init.c`
- `rv64_syscall_map.py`
- `rv64_compare_syscalls.py`
- `export-rv64-results.sh`

Step 1 enables the Linux `raw_syscalls:sys_enter` tracepoint and records syscall entry events for
the cFS process tree. The trace launcher starts the collector, enables the event-fork filter, and
then executes the cFS ELF as PID 1. The launcher's initial `execve` handoff is recorded separately
and excluded from the cFS syscall totals.

The syscall trace is collected by ftrace. GDB remains attached for startup control and abort
diagnostics only. Per-syscall GDB breakpoints are not used because stopping on every syscall
perturbed cFS startup.

The kernel is configured with `CONFIG_FPU=y`, `CONFIG_FTRACE=y`, and `CONFIG_FTRACE_SYSCALLS=y`;
`FUNCTION_TRACER` remains disabled. QEMU explicitly enables the RISC-V F and D extensions for the
RV64GC / LP64D userspace ABI.

### Build all three variants

Run from the `wg-aerospace` repository root:

```bash
cd ~/wg-aerospace
set -euo pipefail
mkdir -p results/rv64

for libc in musl uclibc glibc; do
    docker build --progress=plain \
        -f docs/minimal-linux/hello-cfs/rv64/Dockerfile.step1-cfs-prune-riscv \
        --build-arg LIBC="$libc" \
        -t "hellocfs-step1-riscv64-$libc:updated" \
        .
done
```

`LIBC` selects the Bootlin userspace toolchain. The shared host dependencies, source checkouts, and
Linux kernel build are performed before `ARG LIBC`, so Docker can reuse those common layers across
the three variants when the build cache is available. The GDB dependency is also installed before
`ARG LIBC`. Do not use `--no-cache` for the normal three-library comparison because that forces
Docker to repeat the common build stages.

The Dockerfile's build arguments are:

| Build argument        | Default | Meaning                                           |
| --------------------- | ------: | ------------------------------------------------- |
| `LIBC`                |  `musl` | Toolchain selection: `musl`, `uclibc`, or `glibc` |
| `TRACE_GUEST_SECONDS` |    `30` | Guest-side trace collection window                |
| `TRACE_HOST_SECONDS`  |   `600` | Host-side QEMU/GDB watchdog                       |
| `TRACE_BUFFER_SIZE`   |    `4M` | Kernel trace buffer size                          |
| `TRACE_RUN_ID`        |     `0` | Run identifier included in the report             |

For a separate 60-second musl experiment, use a new image tag and run ID:

```bash
docker build --progress=plain \
    -f docs/minimal-linux/hello-cfs/rv64/Dockerfile.step1-cfs-prune-riscv \
    --build-arg LIBC=musl \
    --build-arg TRACE_GUEST_SECONDS=60 \
    --build-arg TRACE_RUN_ID=1 \
    -t hellocfs-step1-riscv64-musl:60s \
    .
```

### Run and save the metrics

The image's default command prints `/workspace/metrics.txt`. Use `tee` to display the report and
save a host-side copy:

```bash
cd ~/wg-aerospace
set -euo pipefail
mkdir -p results/rv64

for libc in musl uclibc glibc; do
    echo "========== RV64 ${libc} =========="
    docker run --rm "hellocfs-step1-riscv64-${libc}:updated" \
        | tee "results/rv64/${libc}-metrics.txt"
done
```

`set -o pipefail` is enabled by `set -euo pipefail`, so a failed `docker run` is not hidden by a
successful `tee` command.

### Export detailed artifacts

Each completed image retains the detailed experiment outputs under `/workspace`. Export them to the
host without rebuilding the image or running QEMU again:

```bash
cd ~/wg-aerospace
IMAGE_TAG=updated docs/minimal-linux/hello-cfs/rv64/export-rv64-results.sh
```

The script uses `docker create` and `docker cp` to copy the artifacts from each existing image. It
also copies each per-image `metrics.txt` to the top-level `results/rv64/<libc>-metrics.txt` path.
The script fails if an expected artifact is missing.

The exported per-library files are:

- `metrics.txt`
- `build-packages.txt`
- `cfs-cflags.txt`
- `execinfo-mode.txt`
- `toolchain-source.txt`
- `toolchain-sha256.txt`
- `trace-init-attributes.txt`
- `cfs-syscalls.log`
- `cfs-syscalls-cfs.log`
- `cfs-syscalls-used.txt`
- `cfs-syscalls-used.names`
- `cfs-tasks-used.txt`
- `syscall-counts.txt`
- `syscall-names.txt`
- `launcher-execve.txt`
- `rv64-observed-kernel-syscalls.tsv`
- `qemu-gdb.log`
- `gdb-stdout.log`

### Generate the cross-library syscall comparison

After exporting all three variants, generate a comparison report from the recorded
syscall-number/name/count files:

```bash
cd ~/wg-aerospace
python3 docs/minimal-linux/hello-cfs/rv64/rv64_compare_syscalls.py \
    --results-dir results/rv64 \
    --output results/rv64/syscall-set-comparison.txt
```

The comparison script checks that the same syscall number does not resolve to conflicting names
across the three reports. It writes the exact membership partition used in the cross-library results
below.

### Results directory layout

```text
results/rv64/
├── musl-metrics.txt
├── uclibc-metrics.txt
├── glibc-metrics.txt
├── syscall-set-comparison.txt
├── musl/
│   ├── metrics.txt
│   ├── build-packages.txt
│   ├── cfs-cflags.txt
│   ├── execinfo-mode.txt
│   ├── toolchain-source.txt
│   ├── toolchain-sha256.txt
│   ├── trace-init-attributes.txt
│   ├── cfs-syscalls.log
│   ├── cfs-syscalls-cfs.log
│   ├── cfs-syscalls-used.txt
│   ├── cfs-syscalls-used.names
│   ├── cfs-tasks-used.txt
│   ├── syscall-counts.txt
│   ├── syscall-names.txt
│   ├── launcher-execve.txt
│   ├── rv64-observed-kernel-syscalls.tsv
│   ├── qemu-gdb.log
│   └── gdb-stdout.log
├── uclibc/
│   └── ... (same files as musl/)
└── glibc/
    └── ... (same files as musl/)
```

### Recorded results

The updated Dockerfile was rebuilt and executed for musl, uClibc, and glibc on **2026-12-19**. All
three builds completed successfully. All three runtime reports reproduced the prior measurements.
Each run reached the cFS `OPERATIONAL` state and emitted `TRACEPOINT_DUMP_COMPLETE`.

| Metric                            |          musl |          uClibc |         glibc |
| --------------------------------- | ------------: | --------------: | ------------: |
| Static cFS ELF                    |   2,926,392 B |     3,351,520 B |   4,025,944 B |
| Raw trace events                  |         7,041 |          10,404 |         7,150 |
| Launcher `execve` events excluded |             1 |               1 |             1 |
| cFS syscall invocations           |         7,040 |          10,403 |         7,149 |
| Distinct cFS syscalls             |            46 |              47 |            51 |
| Task labels observed              |            15 |              15 |            15 |
| Trace entries / written           | 7,041 / 7,041 | 10,404 / 10,404 | 7,150 / 7,150 |
| cFS reached `OPERATIONAL`         |          PASS |            PASS |          PASS |
| Trace collector completed         |          PASS |            PASS |          PASS |

The launcher handoff is the first trace event, syscall `execve` (RISC-V syscall number 221). It is
saved separately and excluded from the cFS invocation count. In each run, the trace buffer's
entries-in-buffer value matched entries-written.

#### Cross-library syscall comparison

The union of the three observed syscall sets contains **56 distinct syscall numbers**. Their
intersection contains **42 syscall numbers** observed with all three C libraries.

| Exact set membership    | Count | Syscalls                                                                          |
| ----------------------- | ----: | --------------------------------------------------------------------------------- |
| musl, uClibc, and glibc |    42 | Common to all three sets                                                          |
| musl and uClibc only    |     2 | `clock_getres`, `clone`                                                           |
| musl and glibc only     |     0 | None                                                                              |
| uClibc and glibc only   |     2 | `set_robust_list`, `prlimit64`                                                    |
| musl only               |     2 | `writev`, `nanosleep`                                                             |
| uClibc only             |     1 | `clock_gettime`                                                                   |
| glibc only              |     7 | `readlinkat`, `munmap`, `madvise`, `riscv_hwprobe`, `getrandom`, `rseq`, `clone3` |

The rows form a disjoint partition of the 56-syscall union. The common intersection and exclusive
groups are derived from the observed syscall sets, not from a generic libc syscall list.

##### Per-syscall counts

The following table lists every syscall observed in at least one configuration, sorted by RV64
syscall number. Counts are kernel syscall-entry events during the 30-second guest trace window. A
dash (`—`) means that no corresponding syscall-entry event was observed in that run.

<!-- markdownlint-disable MD013 -->

| Nr  | Syscall                  |  musl | uClibc | glibc | Used by            |
| --- | ------------------------ | ----: | -----: | ----: | ------------------ |
| 25  | `fcntl`                  |     2 |      2 |     2 | all                |
| 29  | `ioctl`                  |     1 |      3 |     1 | all                |
| 34  | `mkdirat`                |     1 |      1 |     1 | all                |
| 46  | `ftruncate`              |     1 |      1 |     1 | all                |
| 56  | `openat`                 |     8 |    443 |    11 | all                |
| 57  | `close`                  |     8 |      8 |     8 | all                |
| 62  | `lseek`                  |     3 |      3 |     3 | all                |
| 63  | `read`                   |   475 |    475 |   475 | all                |
| 64  | `write`                  |    17 |     92 |    40 | all                |
| 66  | `writev`                 |    23 |      — |     — | musl only          |
| 72  | `pselect6`               |   532 |    532 |   531 | all                |
| 78  | `readlinkat`             |     — |      — |     1 | glibc only         |
| 79  | `newfstatat`             |     6 |      6 |     6 | all                |
| 96  | `set_tid_address`        |     1 |      1 |     1 | all                |
| 98  | `futex`                  |   893 |    952 |   944 | all                |
| 99  | `set_robust_list`        |     — |     15 |    15 | uClibc, glibc only |
| 101 | `nanosleep`              |     1 |      — |     — | musl only          |
| 107 | `timer_create`           |     1 |      1 |     1 | all                |
| 110 | `timer_settime`          |     1 |      1 |     1 | all                |
| 113 | `clock_gettime`          |     — |  2,772 |     — | uClibc only        |
| 114 | `clock_getres`           |     1 |      1 |     — | musl, uClibc only  |
| 115 | `clock_nanosleep`        |    50 |     51 |    52 | all                |
| 119 | `sched_setscheduler`     |    15 |     15 |    15 | all                |
| 120 | `sched_getscheduler`     |     1 |      1 |     1 | all                |
| 121 | `sched_getparam`         |     1 |      1 |     1 | all                |
| 122 | `sched_setaffinity`      |     5 |      5 |     5 | all                |
| 123 | `sched_getaffinity`      |     1 |      1 |     1 | all                |
| 125 | `sched_get_priority_max` |     2 |     30 |    16 | all                |
| 126 | `sched_get_priority_min` |     2 |     30 |    16 | all                |
| 134 | `rt_sigaction`           |    15 |     18 |    16 | all                |
| 135 | `rt_sigprocmask`         |    50 |      3 |    45 | all                |
| 137 | `rt_sigtimedwait`        | 3,003 |  3,003 | 3,003 | all                |
| 167 | `prctl`                  |    12 |     12 |    12 | all                |
| 172 | `getpid`                 |    10 |     24 |    10 | all                |
| 175 | `geteuid`                |     3 |      3 |     3 | all                |
| 177 | `getegid`                |     1 |      1 |     1 | all                |
| 180 | `mq_open`                |    10 |     10 |    10 | all                |
| 181 | `mq_unlink`              |    10 |     10 |    10 | all                |
| 182 | `mq_timedsend`           |   230 |    230 |   225 | all                |
| 183 | `mq_timedreceive`        | 1,588 |  1,588 | 1,580 | all                |
| 194 | `shmget`                 |     3 |      3 |     3 | all                |
| 196 | `shmat`                  |     3 |      3 |     3 | all                |
| 198 | `socket`                 |     1 |      1 |     1 | all                |
| 200 | `bind`                   |     1 |      1 |     1 | all                |
| 208 | `setsockopt`             |     1 |      1 |     1 | all                |
| 214 | `brk`                    |     2 |      5 |     5 | all                |
| 215 | `munmap`                 |     — |      — |     3 | glibc only         |
| 220 | `clone`                  |    14 |     14 |     — | musl, uClibc only  |
| 222 | `mmap`                   |    17 |     15 |    17 | all                |
| 226 | `mprotect`               |    14 |     14 |    17 | all                |
| 233 | `madvise`                |     — |      — |     1 | glibc only         |
| 258 | `riscv_hwprobe`          |     — |      — |    14 | glibc only         |
| 261 | `prlimit64`              |     — |      1 |     2 | uClibc, glibc only |
| 278 | `getrandom`              |     — |      — |     2 | glibc only         |
| 293 | `rseq`                   |     — |      — |     1 | glibc only         |
| 435 | `clone3`                 |     — |      — |    14 | glibc only         |

<!-- markdownlint-enable MD013 -->

The columns sum to 7,040, 10,403 and 7,149 invocations for musl, uClibc and glibc, respectively,
matching the metrics reports. The observed sets contain 46, 47 and 51 syscalls; their union contains
56 syscalls and their intersection contains 42.

The trace records kernel syscall-entry events, not userspace libc API calls. Calls serviced by the
vDSO do not enter the kernel and therefore do not appear at `raw_syscalls:sys_enter`. The zero
`clock_gettime` counts for musl and glibc therefore mean that no corresponding kernel syscall entry
was observed; they do not prove that the API was unused. The libc and vDSO dispatch paths should be
checked before interpreting an absent syscall as an unused API.

Invocation counts also depend on the traced execution window and runtime activity. They are workload
observations, not standalone performance measurements.

#### Static ELF size comparison

musl produced the smallest static cFS ELF in this build:

| Comparison               |   Difference |
| ------------------------ | -----------: |
| uClibc relative to musl  | 14.5% larger |
| glibc relative to musl   | 37.6% larger |
| glibc relative to uClibc | 20.1% larger |

These are executable file-size comparisons for this cFS configuration and toolchain set. They are
not measurements of total RAM use, complete root-filesystem size, or runtime performance.

#### Runtime differences to investigate

The uClibc run recorded 10,403 cFS syscall invocations, compared with 7,040 for musl and 7,149 for
glibc. Two notable differences in the recorded counts are:

| Syscall         | musl | uClibc | glibc |
| --------------- | ---: | -----: | ----: |
| `clock_gettime` |    0 |  2,772 |     0 |
| `openat`        |    8 |    443 |    11 |

These differences are follow-up investigation points, not proof that libc alone caused the observed
behavior. Compiler settings, linked runtime objects, feature-test macros, and workload execution
paths must also be considered.

#### Toolchain and build provenance

| C library | Toolchain archive SHA256                                           | `CMAKE_C_FLAGS_INIT`                          | `execinfo.h`          |
| --------- | ------------------------------------------------------------------ | --------------------------------------------- | --------------------- |
| musl      | `747286a6aec5def762a68491a884195a3a415352c76f70140e36eac48c77b73c` | `-march=rv64gc -mabi=lp64d`                   | Compatibility stub    |
| uClibc    | `b666baeb1c8023df1ef58df1e444beccfa64949e3d81d886a36d1b89347d0288` | `-march=rv64gc -mabi=lp64d -D_DEFAULT_SOURCE` | Compatibility stub    |
| glibc     | `5807565bd7af28d6be94d3e1a7da9f40d9a1875c741191a62c4c8024fd9467df` | `-march=rv64gc -mabi=lp64d`                   | Provided by toolchain |

For musl and uClibc, the Dockerfile adds a minimal `execinfo.h` compatibility header whose
`backtrace()` function returns `0`; it does not collect stack frames or perform stack unwinding.
Stack-backtrace functionality is therefore unavailable and is not validated by this experiment.
glibc provides `execinfo.h` through its toolchain sysroot.

The Dockerfile also records the installed Ubuntu package versions in `build-packages.txt`. The base
image is currently the mutable `ubuntu:24.04` tag and APT packages are resolved from the configured
repositories at build time. The package manifest records the versions used by a build, but does not
pin future builds to those versions. For archival-grade reproduction, pin `BASE_IMAGE` to a verified
image digest and use a package snapshot or explicit package versions.

Syscall number `79` is named `newfstatat` in the pinned RISC-V kernel syscall table. Some generic
syscall maps label the same number `fstatat`; this is a naming difference, not an additional
syscall. The observed syscall numbers are resolved against the pinned Linux source tree's syscall
table.

## Interpretation and limitations

These results describe syscalls observed during this particular cFS boot and early-`OPERATIONAL`
execution window. They are workload evidence, not a complete list of every syscall cFS could ever
invoke. Optional applications, different mission configurations, ground-command processing, table
loads, error paths, resets, hardware drivers, and longer-running mission behavior may exercise
additional interfaces.

The trace records syscall entry events and counts. It does not record the return value of each
syscall, prove that every possible call path was exercised, or identify the kernel functions and
Kconfig symbols required to implement each observed syscall. Those are later analysis steps.

The syscall inventory is an initial workload-derived input to syscall-to-kernel-function and Kconfig
analysis. It should be extended with mission-specific operations and failure/recovery paths before
it is used to justify a production kernel configuration.

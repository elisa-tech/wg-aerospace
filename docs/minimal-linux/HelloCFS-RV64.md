<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Hello cFS: RV64 baseline

This Step 0 baseline builds Linux and NASA Core Flight System (cFS) for RV64,
runs cFS as PID 1 in QEMU, and records footprint measurements. For the ARM64
analysis and a comparison, see [Hello cFS](./HelloCFS.md) and
[architecture comparison](./HelloCFS-ArchitectureComparison.md).

## Environment

| Component | Recorded configuration |
| --------- | ---------------------- |
| Target | RV64GC / LP64D; QEMU `virt`, CPU `rv64`, one hardware thread, 512 MiB |
| Firmware | OpenSBI `fw_dynamic` |
| Linux | `v7.3-rc5`; Ubuntu `riscv64-linux-gnu` GCC 13.3.0 |
| cFS | Commit `1ca3a956d05348d2dce22447fa5eda74ddd89a55` |
| cFS toolchain | Bootlin `riscv64-lp64d--musl--stable-2026.08-1`; GCC 15.3.0, musl 1.2.6 |
| cFS toolchain target | `riscv64-buildroot-linux-musl` |
| cFS preset | `qemu_yocto_linux`, configured for the Bootlin toolchain |
| QEMU | 8.2.2 |

The Bootlin toolchain requires an x86_64 build host. The cFS preset does not
build Yocto or use a Poky SDK. The existing `riscv64-poky-linux`
configuration filenames are retained for compatibility; the Dockerfile
replaces the Poky compiler settings with the Bootlin toolchain.

## Step 0: Initial cFS flight workload baseline

### Build

From the repository root, build and save the full output:

```sh
set -o pipefail

docker build \
  --progress=plain \
  -f docs/minimal-linux/hello-cfs/rv64/Dockerfile.step0-cfs-baseline-riscv \
  -t hellocfs-step0-riscv64 . \
  2>&1 | tee /tmp/hello-cfs-rv64-build.log
```

The RV64 baseline Docker image built successfully.

### Test

```sh
docker run --rm -it hellocfs-step0-riscv64
```

The runtime test passes when Linux unpacks the initramfs, starts the
statically linked `core-cpu1` as PID 1 (`/init`), and cFS reaches
`CFE_ES_Main entering OPERATIONAL state` without a kernel panic or PID 1
termination. Exit QEMU with `Ctrl-a` followed by `x`.

The recorded runtime test succeeded. The log shows OpenSBI initialization,
Linux `7.3.0-rc5` boot, initramfs unpacking, PSP and OSAL initialization,
cFE initialization, and startup of `SCH_LAB`, `CI_LAB`, `TO_LAB`, and
`SAMPLE_APP`. The acceptance line was:

```text
CFE_ES_Main: CFE_ES_Main entering OPERATIONAL state
```

The QEMU log also recorded:

| Runtime field | Observed value |
| ------------- | -------------- |
| cFE release | `v7.0.2-rc1-oss (Draco) DEV BUILD`, based on `v7.0.1` |
| OSAL / PSP versions | `v7.0.2-rc1-oss` |
| EDS | Disabled |
| Mission configuration | `sample` |
| TO Lab startup status | Initialized; `Awaiting enable command.` |

TO Lab's message is an application status, separate from the operational-state
check. The log identifies the mission source as
`git:v7.0.1-177-g1ca3a95-dirty`; the `dirty` suffix reflects build-time
source and configuration changes on top of the pinned cFS commit.

### Static ELF validation

The executable was inspected using `file` and `readelf`:

```sh
docker run --rm --entrypoint bash hellocfs-step0-riscv64 -c '
set -e

ELF=/workspace/rootfs/init
file "$ELF"
riscv64-linux-readelf -h "$ELF" | grep -E "Class:|Machine:"

if riscv64-linux-readelf -lW "$ELF" | grep -q INTERP; then
    echo "FAIL: Dynamic interpreter exists"
    exit 1
else
    echo "PASS: No dynamic interpreter"
fi

if riscv64-linux-readelf -dW "$ELF" 2>/dev/null | grep -q NEEDED; then
    echo "FAIL: Dynamic dependencies exist"
    exit 1
else
    echo "PASS: No DT_NEEDED dependencies"
fi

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

The recorded inspection identified an ELF64 RISC-V executable using the
double-float ABI, with no dynamic interpreter, `DT_NEEDED` dependencies, or
shared libraries in the rootfs. The build also verifies the ELF architecture,
absence of an interpreter and dynamic dependencies, and CPU1 OSAL static
loader configuration; these checks fail the build on regression.

The startup log uses `.so` filenames for configured modules, but the build
disables the OSAL dynamic loader and enables the static loader. Those names
alone do not establish dynamic ELF dependencies.

### Measure

Print the metrics report with:

```sh
docker run --rm hellocfs-step0-riscv64 cat /workspace/metrics.txt
```

## Observation table

| Measurement | RV64 result |
| ----------- | ----------: |
| cFS DWARF linked SLOC | 30,575 lines |
| cFS compiled source SLOC | 74,480 lines |
| Raw static ELF size | 2,926,392 bytes |
| Stripped static ELF size | 890,888 bytes |
| Initramfs archive size | 1,085,430 bytes |
| Kernel DWARF linked SLOC | 162,872 lines |
| Kernel compiled source SLOC | 518,833 lines |
| Raw kernel `Image` size | 2,938,368 bytes |
| Compressed kernel `Image.gz` size | 1,456,090 bytes |

The `metrics.txt` report contains target and toolchain metadata and these nine
measurements. The runtime version, EDS setting, and TO Lab status are console
observations, not additional measurements in that report.

Supporting reports under `/workspace` are:

- `cfs-riscv64-compiled.json`
- `cfs-riscv64-linked.json`
- `cfs-riscv64-sloc-compiled.txt`
- `cfs-riscv64-sloc-dwarf.txt`
- `linux/linked.json`
- `linux/compiled.json`
- `linux/sloc-dwarf.txt`
- `linux/sloc-compiled.txt`

Kernel compiled-source SLOC is best-effort. The recorded build measured
518,833 lines across 815 files.

This Step 0 baseline does not cover syscall discovery or workload mapping,
libc comparisons (glibc, musl, and uClibc-ng), kernel pruning, performance,
latency or boot-time benchmarking, or long-duration and fault-injection
testing.

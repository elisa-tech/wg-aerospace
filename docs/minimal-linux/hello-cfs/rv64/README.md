<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Hello cFS: RV64 baseline

Step 0 builds a minimal RV64 Linux kernel and the pinned NASA cFS workload, runs cFS directly as PID 1 in QEMU, and records the same nine footprint measurements as the ARM64 baseline.

## Target

| Component                | Configuration                                                            |
| ------------------------ | ------------------------------------------------------------------------ |
| Architecture / ABI       | RV64GC / LP64D                                                           |
| QEMU machine             | `virt`, CPU `rv64`, one hardware thread, 512 MiB RAM                                |
| Firmware                 | OpenSBI `fw_dynamic`                                                     |
| Linux kernel             | `v7.3-rc5`                                                               |
| NASA cFS source          | commit `1ca3a956d05348d2dce22447fa5eda74ddd89a55`                        |
| Kernel compiler          | Ubuntu `riscv64-linux-gnu` cross-toolchain, GCC 13.3.0                   |
| cFS compiler / C library | Bootlin `riscv64-lp64d--musl--stable-2026.08-1` (GCC 15.3.0, musl 1.2.6) |
| cFS toolchain target     | `riscv64-buildroot-linux-musl`                                           |
| cFS build preset         | `qemu_yocto_linux` (existing cFS RISC-V preset)                          |
| QEMU version             | 8.2.2                                                                    |

The existing cFS preset and its `riscv64-poky-linux` configuration filenames are retained for compatibility. The Dockerfile replaces the Poky SDK compiler settings with Bootlin's Buildroot-generated RV64 musl toolchain. It does not build Yocto or use a Poky SDK.

The Bootlin archive contains x86_64-hosted compiler executables, so the Docker build host must be `x86_64`.

### Build-time compatibility shim

The Dockerfile adds a minimal `execinfo.h` compatibility header to the Bootlin musl sysroot. Its `backtrace()` function returns `0`; it does not collect stack frames or perform stack unwinding. Stack-backtrace functionality is therefore unavailable and is not validated by this baseline.

## Build

Run from the `wg-aerospace` repository root. The command below prints the full build output and saves it to `/tmp/hello-cfs-rv64-build.log`:

```sh
set -o pipefail

docker build \
  --progress=plain \
  -f docs/minimal-linux/hello-cfs/rv64/Dockerfile.step0-cfs-baseline-riscv \
  -t hellocfs-step0-riscv64 . \
  2>&1 | tee /tmp/hello-cfs-rv64-build.log
```

The RV64 baseline Docker image built successfully.

## Run

Boot the kernel and cFS in QEMU:

```sh
docker run --rm -it hellocfs-step0-riscv64
```

The runtime test passes when Linux unpacks the initramfs, starts `/init` (the statically linked `core-cpu1`) as PID 1, and cFS reaches `CFE_ES_Main entering OPERATIONAL state` without a kernel panic or PID 1 termination. Exit QEMU with `Ctrl-a` followed by `x`.

### Recorded boot validation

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

### cFS runtime version and application status

The QEMU runtime log reported:

| Runtime field         | Observed value                          |
| --------------------- | --------------------------------------- |
| cFE release           | `v7.0.2-rc1-oss (Draco) DEV BUILD`      |
| cFE version baseline  | based on `v7.0.1`                       |
| OSAL / PSP versions   | `v7.0.2-rc1-oss`                        |
| EDS                   | Disabled                                |
| Mission configuration | `sample`                                |
| TO Lab startup status | Initialized; `Awaiting enable command.` |

`Awaiting enable command` is the status printed by TO Lab after initialization. It is an application-level message, separate from the cFE operational-state check. The successful cFE operational transition is confirmed independently by the acceptance line above.

The runtime log also identifies the checked-out mission source as `git:v7.0.1-177-g1ca3a95-dirty`. The `dirty` suffix reflects local source/configuration modifications made during the build; the pinned upstream cFS commit remains the source baseline, with the documented build-time configuration changes applied on top.

## Static ELF validation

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

The Docker build also checks the generated CPU1 OSAL header for the intended loader settings and verifies that the cFS executable is ELF64/RISC-V with neither a dynamic interpreter nor dynamic dependencies. These checks fail the image build if those properties regress.

The cFS build configuration disables the OSAL dynamic loader and enables the static loader. The startup log uses `.so` filenames for configured modules, but those names alone do not establish that the executable has dynamic ELF dependencies. The ELF inspection above is the evidence for static linkage.

## Metrics

Print the consolidated Step 0 report:

```sh
docker run --rm hellocfs-step0-riscv64 cat /workspace/metrics.txt
```

### Measured RV64 baseline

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

The generated `metrics.txt` report records target and toolchain metadata followed by these nine footprint measurements. The cFS runtime version, EDS setting, and TO Lab startup message above are observations from the QEMU console log; they are runtime metadata, not additional footprint measurements emitted by the current `metrics.txt` generator.

Supporting reports are available under `/workspace` in the image:

- `cfs-riscv64-compiled.json`
- `cfs-riscv64-linked.json`
- `cfs-riscv64-sloc-compiled.txt`
- `cfs-riscv64-sloc-dwarf.txt`
- `linux/linked.json`
- `linux/compiled.json`
- `linux/sloc-dwarf.txt`
- `linux/sloc-compiled.txt`

Kernel compiled-source SLOC is best-effort; the Dockerfile allows that command to fail and reports `N/A` when no result is available. The recorded RV64 build produced 518,833 compiled-source SLOC across 815 files.

## Scope

This is Step 0 only: baseline build, boot validation, static ELF inspection, and footprint measurement.

The following are outside the scope of this RV64 baseline:

- Syscall discovery and workload-to-syscall mapping.
- libc comparison (glibc, musl, and uClibc-ng).
- Kernel configuration pruning and minimization.
- Performance, latency, and boot-time benchmarking.
- Long-duration runtime and fault-injection testing.

The RV64 Step 0 baseline has been built, its static ELF properties have been checked, and cFS has successfully reached the operational state in QEMU.

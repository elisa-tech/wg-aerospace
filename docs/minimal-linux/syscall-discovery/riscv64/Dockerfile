# SPDX-License-Identifier: MIT

ARG BASE_IMAGE=ubuntu:24.04

FROM ${BASE_IMAGE} AS builder
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

ARG BASE_IMAGE
ARG KERNEL_REPO=https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git
ARG KERNEL_TAG=v7.3-rc5
ARG KERNEL_COMMIT=72d3fcf802c45d00b300f25b848a93c3a2bd7c7e
ARG SLOC_HELPER_URL=https://raw.githubusercontent.com/matthew-l-weber/linux/398a7781b2ddd81b8fcf809a019209a32c883c8d/scripts/kernel-sloc
ARG SLOC_HELPER_MIRROR_URL=https://cdn.jsdelivr.net/gh/matthew-l-weber/linux@398a7781b2ddd81b8fcf809a019209a32c883c8d/scripts/kernel-sloc
ARG SLOC_HELPER_SHA256=4f83ebd27759f6bff2d696260e665849575d1b31a5940676a57140f8c94e4f40
ARG BUSYBOX_VERSION=1.38.0
ARG BUSYBOX_URL=https://busybox.net/downloads/busybox-${BUSYBOX_VERSION}.tar.bz2
ARG BUSYBOX_SHA256=34f9ea6ff8636f2c9241153b9114eefa9e65674a45318ae1ef95bb5f31c53bb2

ENV ARCH=riscv \
    CROSS_COMPILE=riscv64-linux-gnu- \
    DEBIAN_FRONTEND=noninteractive

# hadolint ignore=DL3008
RUN apt-get update && apt-get install -y --no-install-recommends \
    bc binutils-riscv64-linux-gnu bison build-essential bzip2 ca-certificates \
    cloc curl flex gcc-riscv64-linux-gnu git gzip libelf-dev libssl-dev \
    make perl python3 rsync xz-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

RUN git clone --depth 1 --single-branch \
        --branch "${KERNEL_TAG}" "${KERNEL_REPO}" linux \
    && actual_commit="$(git -C linux rev-parse HEAD)" \
    && test "${actual_commit}" = "${KERNEL_COMMIT}"

RUN (curl -fLsS --retry 5 --retry-all-errors --retry-delay 5 \
        -o linux/scripts/kernel-sloc "${SLOC_HELPER_URL}" \
    || curl -fLsS --retry 3 --retry-all-errors --retry-delay 5 \
        -o linux/scripts/kernel-sloc "${SLOC_HELPER_MIRROR_URL}") \
    && printf '%s  %s\n' "${SLOC_HELPER_SHA256}" linux/scripts/kernel-sloc | sha256sum -c - \
    && chmod +x linux/scripts/kernel-sloc

COPY docs/minimal-linux/syscall-discovery/riscv64/kernel.config.baseline /workspace/kernel.config.baseline

WORKDIR /workspace/linux
RUN cp /workspace/kernel.config.baseline .config \
   && ./scripts/config --file .config \
        -e PROC_FS -e KALLSYMS -e PRINTK -e TTY \
        -e SERIAL_8250 -e SERIAL_8250_CONSOLE \
        -e BINFMT_ELF -e BINFMT_SCRIPT -e BLK_DEV_INITRD -d COMPAT \
        -d DEBUG_INFO_BTF -d DEBUG_INFO_BTF_MODULES \
    && make olddefconfig \
    && make -j"$(nproc)" Image \
    && test -s System.map \
    && kernel_sloc="$(scripts/kernel-sloc kernel .)" \
    && cp .config /workspace/kernel.config \
    && { \
        printf 'base_image=%s\n' "${BASE_IMAGE}"; \
        printf 'kernel_repository=%s\n' "${KERNEL_REPO}"; \
        printf 'kernel_tag=%s\n' "${KERNEL_TAG}"; \
        printf 'kernel_commit=%s\n' "$(git rev-parse HEAD)"; \
        printf 'kernel_commit_date=%s\n' "$(git show -s --format=%cI HEAD)"; \
        printf 'kernel_describe=%s\n' "$(git describe --always --tags HEAD)"; \
        printf 'kernel_sloc=%s\n' "${kernel_sloc}"; \
        printf 'sloc_helper_url=%s\n' "${SLOC_HELPER_URL}"; \
        printf 'sloc_helper_sha256=%s\n' "${SLOC_HELPER_SHA256}"; \
    } > /workspace/build-environment.txt

# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends libc6-dev-riscv64-cross \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
RUN curl -fsSLo "busybox-${BUSYBOX_VERSION}.tar.bz2" "${BUSYBOX_URL}" \
   && printf '%s  %s\n' "${BUSYBOX_SHA256}" "busybox-${BUSYBOX_VERSION}.tar.bz2" | sha256sum -c - \
   && mkdir busybox \
   && tar -xjf "busybox-${BUSYBOX_VERSION}.tar.bz2" -C busybox --strip-components=1

WORKDIR /workspace/busybox
RUN make defconfig \
    && sed -i \
        -e 's/^CONFIG_TC=y/# CONFIG_TC is not set/' \
        -e 's/^# CONFIG_STATIC is not set/CONFIG_STATIC=y/' \
        -e 's#^CONFIG_PREFIX="./_install"#CONFIG_PREFIX="/workspace/busybox-rootfs"#' \
        .config \
    && make oldconfig </dev/null >/dev/null \
    && grep -q '^CONFIG_STATIC=y$' .config \
    && grep -q '^# CONFIG_TC is not set$' .config \
    && grep -q '^CONFIG_MOUNT=y$' .config \
    && grep -q '^CONFIG_CAT=y$' .config \
    && grep -q '^CONFIG_SYNC=y$' .config \
    && grep -q '^CONFIG_POWEROFF=y$' .config \
    && grep -q '^CONFIG_SLEEP=y$' .config \
    && grep -Eq '^CONFIG_(ASH|HUSH)=y$' .config \
    && make -j"$(nproc)" CROSS_COMPILE="${CROSS_COMPILE}" install \
    && test -s /workspace/busybox-rootfs/bin/busybox \
    && riscv64-linux-gnu-readelf -h /workspace/busybox-rootfs/bin/busybox | grep -q 'Machine:.*RISC-V' \
    && riscv64-linux-gnu-readelf -l /workspace/busybox-rootfs/bin/busybox > /tmp/busybox-program-headers \
    && ! grep -q INTERP /tmp/busybox-program-headers \
    && { \
        printf 'busybox_version=%s\n' "${BUSYBOX_VERSION}"; \
        printf 'busybox_url=%s\n' "${BUSYBOX_URL}"; \
        printf 'busybox_sha256=%s\n' "${BUSYBOX_SHA256}"; \
    } >> /workspace/build-environment.txt

COPY docs/minimal-linux/syscall-discovery/riscv64/init /workspace/init

WORKDIR /workspace/linux
RUN make usr/gen_init_cpio \
    && printf '%s\n' \
        'dir /dev 0755 0 0' \
        'dir /proc 0555 0 0' \
        'dir /sys 0555 0 0' \
        'dir /tmp 01777 0 0' \
        'dir /bin 0755 0 0' \
        'nod /dev/console 0600 0 0 c 5 1' \
        'nod /dev/null 0666 0 0 c 1 3' \
        'file /bin/busybox /workspace/busybox-rootfs/bin/busybox 0755 0 0' \
        'slink /bin/sh busybox 0777 0 0' \
        'file /init /workspace/init 0755 0 0' \
        > /workspace/initramfs.list \
    && usr/gen_init_cpio /workspace/initramfs.list > /workspace/initramfs.cpio \
    && gzip -n -9 /workspace/initramfs.cpio \
    && test -s /workspace/initramfs.cpio.gz \
    && mkdir -p /workspace/metadata \
    && cp System.map /workspace/metadata/System.map \
    && cp kernel/sys_ni.c /workspace/metadata/kernel_sys_ni.c \
    && cp arch/riscv/include/generated/asm/syscall_table_64.h /workspace/metadata/ \
    && cp arch/riscv/include/generated/uapi/asm/unistd_64.h /workspace/metadata/ \
    && cp /workspace/kernel.config /workspace/metadata/kernel.config \
    && cp /workspace/build-environment.txt /workspace/metadata/build-environment.txt

FROM ${BASE_IMAGE} AS runtime

ENV DEBIAN_FRONTEND=noninteractive \
    QEMU_BIN=qemu-system-riscv64 \
    KERNEL_IMAGE=/opt/syscall-discovery/Image \
    INITRAMFS_IMAGE=/opt/syscall-discovery/initramfs.cpio.gz \
    KERNEL_METADATA=/opt/syscall-discovery/metadata \
    OUTPUT_DIR=/output

# hadolint ignore=DL3008
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 qemu-system-misc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/syscall-discovery
COPY --from=builder /workspace/linux/arch/riscv/boot/Image ./Image
COPY --from=builder /workspace/initramfs.cpio.gz ./initramfs.cpio.gz
COPY --from=builder /workspace/metadata ./metadata
COPY docs/minimal-linux/syscall-discovery/riscv64/generate_inventory.py ./generate_inventory.py

VOLUME ["/output"]
ENTRYPOINT ["python3", "/opt/syscall-discovery/generate_inventory.py"]

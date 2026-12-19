#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Export the Step 1 artifacts from the already-built RV64 libc images.

set -euo pipefail

repo_root="$(git rev-parse --show-toplevel)"
results_dir="${RESULTS_DIR:-${repo_root}/results/rv64}"
image_tag="${IMAGE_TAG:-updated}"

files=(
    metrics.txt
    build-packages.txt
    cfs-cflags.txt
    execinfo-mode.txt
    toolchain-source.txt
    toolchain-sha256.txt
    trace-init-attributes.txt
    cfs-syscalls.log
    cfs-syscalls-cfs.log
    cfs-syscalls-used.txt
    cfs-syscalls-used.names
    cfs-tasks-used.txt
    syscall-counts.txt
    syscall-names.txt
    launcher-execve.txt
    rv64-observed-kernel-syscalls.tsv
    qemu-gdb.log
    gdb-stdout.log
)

container_id=""
cleanup() {
    if [[ -n "${container_id}" ]]; then
        docker rm -f "${container_id}" >/dev/null 2>&1 || true
        container_id=""
    fi
}
trap cleanup EXIT INT TERM

mkdir -p "${results_dir}"

for libc in musl uclibc glibc; do
    image="hellocfs-step1-riscv64-${libc}:${image_tag}"
    output_dir="${results_dir}/${libc}"

    echo "Exporting ${libc} artifacts from ${image}"
    docker image inspect "${image}" >/dev/null
    mkdir -p "${output_dir}"

    container_id="$(docker create "${image}")"
    for file in "${files[@]}"; do
        docker cp "${container_id}:/workspace/${file}" "${output_dir}/${file}" >/dev/null
        echo "  exported ${file}"
    done

    docker rm "${container_id}" >/dev/null
    container_id=""
    cp "${output_dir}/metrics.txt" "${results_dir}/${libc}-metrics.txt"
done

echo "RV64 artifacts exported to ${results_dir}"

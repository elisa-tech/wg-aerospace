<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Use case call Minutes

Zoom link for call - <https://zoom-lfx.platform.linuxfoundation.org/meeting/95688254268?password=d7353f64-663f-4b53-8a8f-1e7b2ab7aa05>

**Holiday / Vacations / Conflicts**

- None.

**Parking lot:**

- Radiation testing - <https://github.com/elisa-tech/wg-aerospace/issues/151>
- Clean up landing page structure - <https://github.com/elisa-tech/wg-aerospace/issues/159>
- Further NASA flight support - <https://github.com/elisa-tech/wg-aerospace/issues/158>
- Python and Makefile structure - <https://github.com/elisa-tech/wg-aerospace/issues/157>
- [Mixed criticality discussions](https://terminplaner6.dfn.de/en/p/a56b64ee888e0c0f528fc4aaa86ba5e7-1835668)

**Presentations**

- None

## 20261211

**Attendance**

- Matt Weber - The Boeing Company
- Martin Halle - Hamburg University of Technology
- Leonidas Kosmidis - BSC
- Ivan Perez - KBR @ NASA ARC
- Rob Woolley - Wind River Systems, Inc.
- Yassine Cherni - GoMyRobot

**Discussion topics**

- Simulink and cFS/Copilot/OGMA
  - Share two example Simulink models with Ivan for testing: one simple logic model with atomic blocks and one with generated embedded C code demonstrating the interface for cFS integration
     - Martin - walked through example with atomic operations (not simulink specific) but they're getting optimized out.  Ticket open with Mathworks.
     - Generating embedded code is more complex than initially thought: the code generator optimizes out the atomic operations in embedded code, unlike in Simulink-simulated code
     - **ACTION:** Martin - Continue following up with MathWorks on the optimized-out atomic parts and report back
     - Matt suggested sharing Martin's research presentation on tooling/deployment challenges more broadly (e.g., with the automotive team)

- Kernel minimization effort w/ cFS
  - Action: Investigate which cFS and OSAL options can be disabled (Pausing this to see if general approach with syscalls can be applied)
    - Ivan suggested focusing on syscalls rather than disabling cFS/OSAL options, since it applies across frameworks
    - Direction: depth (aggressive trimming for the specific use case, syscall approach applies across frameworks); breadth (general profile supporting other configurations).
  - Matthias - Looked into a draft of TASK A - <https://github.com/elisa-tech/wg-aerospace/pull/276/changes>
    - Noticed, the value of "Syscall Numbers In unistd Table" in metrics.txt does not necessarily match the number of system calls in the kernel. It would be better to determine the number from /proc/kallsym of the actual kernel.  (TASK B)
    - Matthias, we'd like to cleanup the TASK A PR and merge with just the syscall listing output. Then figure out TASK B.
  - From call discussion
    - Added ideas for understanding call path of syscall to TASK B - strace (call trees), LTTng-UST, eBPF
    - It's hard because the stdlib used changes the syscall used list (did experiment quick with glibc and noticed delta.)
    - vdso use hides things a bit.
    - glibc vs musl vs uclibc syscall are different
      - Matt pushed <https://github.com/elisa-tech/wg-aerospace/commit/358663597962ee11ee5392fc4438ab1f06daa2b8> with example comparing all 3 stdlibs
  - **Next steps:** Explore QEMU instruction tracing or `strace` syscall dump for cFS (only dynamic syscalls items)
    - **TASK A:** [Create a Dockerfile that prints used syscalls of cFS](https://github.com/elisa-tech/wg-aerospace/issues/275)
    - **TASK B:** [Document how to list the enabled syscalls of a running Linux kernel](https://github.com/elisa-tech/wg-aerospace/issues/277)
    - **TASK C:** [Document how to map syscalls to kconfig options](https://github.com/elisa-tech/wg-aerospace/issues/278)
    - **TASK D:** [Find syscalls not used by cFS (diff TASK A and TASK B lists)](https://github.com/elisa-tech/wg-aerospace/issues/279)
    - **TASK E:** [Map unused syscalls to kconfig options](https://github.com/elisa-tech/wg-aerospace/issues/280)
    - **TASK F:** [Review proposed kconfig options to disable (use case call)](https://github.com/elisa-tech/wg-aerospace/issues/281)
    - **TASK G:** [Create a Dockerfile that builds a kernel with the TASK F options disabled](https://github.com/elisa-tech/wg-aerospace/issues/282)
    - Profit, iterate from this point and compare the TASK G metrics to [existing metrics](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/HelloCFS.md#5-measure-and-record-observation-tables)
  - Ivan: Question: Is it possible to disable MMU?
    - Similar example [RISC-V MMU-less](https://popovicu.com/posts/789-kb-linux-without-mmu-riscv/) - Based on [Micro distro guide](https://popovicu.com/posts/making-a-micro-linux-distro/)
    - [μClinux](https://en.wikipedia.org/wiki/%CE%9CClinux)
  - Should we benchmark on RISC-V?  Would it be different?  Yassine, would you mind sending a PR that adds a `docs/minimal-linux/hello-cfs/Dockerfile.step0-cfs-baseline-riscv` ?

**FYI**

- SGL SDK -> cFS build instructions in `meta-aerospace` - Merged [PR #6](https://github.com/elisa-tech/meta-aerospace/pull/6)

- **[#267 Document the automated AArch64/QEMU cabin lights demo](https://github.com/elisa-tech/wg-aerospace/pull/267)**
  - Martin - Reviewed the embedded demo documentation PR
  - Planning to merge today, if there is <https://github.com/elisa-tech/wg-aerospace/issues/126#issuecomment-7612427864> feedback, they can send a new PR

- [Ticket: clean up landing page structure](https://github.com/elisa-tech/wg-aerospace/issues/159)
  - Martin responded and we'd welcome the contribution (same person as #267)
  - **ACTION:** Matt - Comment on the ticket pointing the contributor to the demos README to follow the Ogma-style structure, via PRs
  - **ACTION:** Matt - Comment on the "Declare license and DCO plan for developer agreement" ticket with the relevant page/information

- [Kernel minimization effort]: Linux docs
  - **ACTION:** (no update) Matt - Working through feedback on the Linux patches sent to the kernel doc mailing list - <https://github.com/matthew-l-weber/linux/pull/1>

- Flight Software Workshop (FSW) and cFS symposium abstracts submitted

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls) still open (#269 merged 11/13)
  - **[#267 Document the automated AArch64/QEMU cabin lights demo](https://github.com/elisa-tech/wg-aerospace/pull/267)**
  - [#237 Update cFS demo to use Ogma 1.15.0](https://github.com/elisa-tech/wg-aerospace/pull/237) (draft)
  - [#231 feat: add ARINC 615A Tool Suite](https://github.com/elisa-tech/wg-aerospace/pull/231)
  - [#148 docs: add GodelEDGE onboard satellite AI inference product profile](https://github.com/elisa-tech/wg-aerospace/pull/148)

## 20261204

**Attendance**

- Matt Weber - The Boeing Company
- Martin Halle - Hamburg University of Technology
- Matthias Schmitz
- Shefali Sharma
- Yassine Cherni - GoMyRobot
- Ivan Perez - KBR @ NASA ARC
- Leonidas Kosmidis - BSC
- Rob Woolley - Wind River Systems, Inc.

**Discussion topics**

- [Simulink and cFS/Copilot/OGMA]: cFS/Copilot/OGMA interaction / linking with Simulink
  - Easy approach to generate / get / implement more complex s/w applications (distributed)
  - (Sept topic) Ogma simulink diagram -> tree of files/dirs w/ spec (figures out component layout based on a set of models)
    - Ivan noted progress on analyzing Simulink files for components/connections and generating multiple applications, though work was paused after September
    - Looking at wiring them together -- needing a diagram with enough complexity to get mapped to functions
  - Martin clarified his vision for two main approaches:
    - Implementing simple atomic functions/components directly
    - Generating wrapper code and interfaces automatically for complex algorithms / distributed applications implemented in Simulink to integrate into cFS
  - **ACTION:** Martin - Share two example Simulink models with Ivan for testing: one simple logic model with atomic blocks and one with generated embedded C code demonstrating the interface for cFS integration

- **[#267 Document the automated AArch64/QEMU cabin lights demo](https://github.com/elisa-tech/wg-aerospace/pull/267)**
  - **ACTION:** Martin - Review the embedded demo documentation PR

- SGL SDK -> cFS build instructions & `meta-aerospace`
  - Matthias gave an update on [PR #6](https://github.com/elisa-tech/meta-aerospace/pull/6) in `meta-aerospace` moving the Gist cFS build and SDK instructions into repo docs, incorporating feedback from Matt on using a pure SDK approach
  - Discussed challenges running cFS without `sudo` (especially in Docker environments and issues Ivan encountered at NASA); Matthias reported running cFS with QEMU without `sudo` by increasing message queue size and adjusting user limits
  - Agreed to clean up and merge the current PR first before addressing privilege management issues in smaller iterations
  - **ACTION:** Matthias - Update [PR #6](https://github.com/elisa-tech/meta-aerospace/pull/6) in `meta-aerospace` with message queue configuration/limits, a troubleshooting/FAQ section (covering `sudo`, capabilities, and shared memory segments), and documentation on binary expectations (e.g., 64-bit RISC-V)
  - Discuss registering `meta-aerospace`/SGL in the OpenEmbedded Layer Index
    - bitbake can now query the index (developers and AI would have more then just our website as a path to use)
    - <https://layers.openembedded.org/layerindex/branch/master/layers/>
    - Rob submitted an entry for the index (with Matt listed as lead)

- Michael Monaghan shared a NASA pub on Linux use - _I’ve learned this 2019 publication is commonly referenced when choosing an operating system: [Challenges Using Linux as a Real-Time Operating System.](https://ntrs.nasa.gov/citations/20200002390) Perhaps it could drive some commentary. I think our technical fellows and other folks would be very interested in updates or rebuttals._

- [Kernel minimization effort]: cFS/cFE and OSAL option reduction
  - **ACTION:** Ivan - Investigate which cFE and OSAL options can be disabled
  - **ACTION:** Matthias - Look into the kernel minimization / syscall-to-kconfig mapping work after completing the `meta-aerospace` PR
  - **Next steps:** Explore QEMU instruction tracing or `strace` syscall dump for cFS
    - FYI, this only will show dynamic items, if a path isn't taken, syscalls won't be in the list
    - **TASK A:** Use
      <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/hello-init/Dockerfile.gdb-stub-tracing>
      as an example to make a cFS dockerfile that dumps the syscall use
      (i.e. could update/replace the
      [example next step dockerfile](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/hello-cfs/Dockerfile.step1-cfs-prune)
      in helloCfs and pull over the cFS building details from the
      [first step dockerfile](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/hello-cfs/Dockerfile.step0-cfs-baseline))
      - Update the [docs for the new step](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/HelloCFS.md)
    - **TASK B:** Generically, make an example of how to make a list of enabled `syscalls` for your running Linux Kernel.
      - Add new doc under <https://github.com/elisa-tech/wg-aerospace/tree/main/docs/minimal-linux>
    - **TASK C:** Generically, make an example of how to map `syscalls` to `kconfig` options.
      - Add new doc under <https://github.com/elisa-tech/wg-aerospace/tree/main/docs/minimal-linux>
    - **TASK D:** Using the gdb-generated syscall list (TASK A), find what syscalls are not used (Diff the TASK A and B lists)
      - Update the [docs measurement section for the new step from TASK A to explain how to do this.](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/HelloCFS.md)
    - **TASK E:** Map unused syscalls to kconfig options (TASK D list converted to kconfig options)
      - Update the [docs measurement section for the new step from TASK A to explain how to do this.](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/HelloCFS.md)
    - **TASK F:** Review proposed options to disable (use case call)
    - **TASK G:** Make a 3rd docker file that takes [first step dockerfile](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/hello-cfs/Dockerfile.step0-cfs-baseline) and uses `./scripts/config` to `-d xyz-kconfig-opt` from TASK F.
      - Update the [docs metrics table for the new data (new rows for the step added)](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/HelloCFS.md)
    - Profit, iterate from this point and compare the TASK G metrics to [existing metrics](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/HelloCFS.md#5-measure-and-record-observation-tables)

- [Kernel minimization effort]: Linux docs
  - **ACTION:** Matt - Working through feedback on the Linux patches sent to the kernel doc mailing list - <https://github.com/matthew-l-weber/linux/pull/1>

- Flight Software Workshop (FSW) submissions (abstracts due Dec 4)
  - Discussed potential abstract submissions on kernel minimization and processor emulation, with both Matt and Leonidas planning to submit abstracts
  - **ACTION:** Matt - Write and share a Flight Software Workshop abstract submission based on the kernel minimization/emulation work
  - **ACTION:** Ivan - Review Matt's Flight Software Workshop submission once shared

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls) still open (#269 merged 11/13)
  - **ACTION:** Matt - Merge [#177 Mixed crit workshop](https://github.com/elisa-tech/wg-aerospace/pull/177) (mixed safety papers / AMD work) today
  - **[#267 Document the automated AArch64/QEMU cabin lights demo](https://github.com/elisa-tech/wg-aerospace/pull/267)**
  - [#237 Update cFS demo to use Ogma 1.15.0](https://github.com/elisa-tech/wg-aerospace/pull/237) (draft)
  - [#231 feat: add ARINC 615A Tool Suite](https://github.com/elisa-tech/wg-aerospace/pull/231)
  - [#148 docs: add GodelEDGE onboard satellite AI inference product profile](https://github.com/elisa-tech/wg-aerospace/pull/148)

## 20261127

**Call not held** (US Thanksgiving week; the meeting was cancelled).

## 20261120

**Attendance**

- Ivan Perez - KBR @ NASA
- Shefali Sharma
- Leonidas Kosmidis - BSC

**Discussion topics**

- Call ended early
  - Matt and Martin were both away, so Ivan and Shefali decided to conclude
    the meeting early
  - Leonidas joined later and was traveling, so he could not discuss much;
    Ivan suggested calling the meeting over
  - The group agreed the next meeting (11/27) would likely be cancelled due to
    Thanksgiving, and planned to reconnect in two weeks
  - **ACTION:** Leonidas - Check whether the next meeting occurrence will be
    cancelled due to Thanksgiving

## 20261113

**Attendance**

- Matt Weber - The Boeing Company
- Yassine Cherni - GoMyRobot
- Martin Halle - Hamburg University of Technology
- Matthias Schmitz
- Ivan Perez - KBR @ NASA
- Shefali Sharma
- Rob Woolley - Wind River Systems, Inc.

**Discussion topics**

- [Kernel minimization effort]: ELISA HelloInit instructions & PR #257
  - Martin and Matthias walked through the updated `HelloInit` documentation and
    QEMU Docker container implementation; verified that line counts match and
    the containerized workflow is reproducible
  - Matthias confirmed that Podman works as a drop-in replacement for Docker
  - Resolved DCO / commit authorship issue on
    [PR #257 Starting point for kernel minimization effort](https://github.com/elisa-tech/wg-aerospace/pull/257)
    (supporting [Issue #168](https://github.com/elisa-tech/wg-aerospace/issues/168))
    and merged it onto `main` via rebase and merge

- Git commit authorship, DCO sign-off, and AI contribution trailers
  - Discussed DCO requirements: the commit author name/email and `Signed-off-by`
    trailer must match the contributor's GitHub identity
  - Martin opened [PR #269](https://github.com/elisa-tech/wg-aerospace/pull/269)
    to document DCO recovery steps in `Contributing.md` (with follow-up
    refinement on the author phrasing requested by Rob)
  - Discussed AI-assisted contribution policies and commit trailers, comparing
    the Linux Foundation `Assisted-by:` format with the
    [Yocto Project AI-Assisted Contribution Policy](https://docs.yoctoproject.org/wrynose/contributor-guide/ai-assisted-contribution-policy.html)

- [Kernel minimization effort]: ELISA HelloCFS direct launch as userspace
  - Walked through `docs/minimal-linux/hello-cfs/Dockerfile.step0-cfs-baseline`
    demonstrating a prototype that launches cFS statically as the init process
    without a separate userspace
  - Addressed static linking and licensing considerations:
    - Uses a Bootlin `musl` toolchain on x86_64 to avoid static `glibc`/`libm`
      GPL linking issues (providing a stub `execinfo.h` header) and an Ubuntu
      cross-toolchain for ARM64
    - Statically links cFS applications and libraries into `core-cpu1` via
      `STATIC_APPLIST` and disables the dynamic loader
      (`OSAL_CONFIG_INCLUDE_DYNAMIC_LOADER`)
  - Discussed kernel configuration additions needed on top of `tinyconfig` for
    cFS (POSIX message queues, VFS, staging mount points, and sockets)
  - Reviewed initial kernel size metrics (~203k SLOC) and the distinction
    between compiled source metrics and DWARF-linked metrics (using unstripped
    DWARF debug symbols to identify linked functions before stripping)
  - Explored ways to further reduce both cFS and kernel footprint:
    - Disabling unneeded OSAL options in `osal/default_config.cmake` (adjusted
      via `sample_defs/aarch64-linux_osconfig.cmake`), such as
      `OSAL_CONFIG_INCLUDE_DNS FALSE`, `OSAL_CONFIG_INCLUDE_DYNAMIC_LOADER`,
      and bugcheck options
    - Removing default test applications in `cfe/cmake/mission_defaults.cmake`
      (`APPEND MISSION_GLOBAL_APPLIST cfe_assert cfe_testcase`)
    - Using data-driven analysis (`strace` syscall dumps, KCOV, or QEMU
      instruction tracing) to identify unused kernel features
  - Yassine, noted `runit` as a minimal option if an init wrapper is needed later for
    process supervision / automatic restarts
  - **ACTION:** Ivan - Investigate the cFS/cFE configuration side to identify
    which cFE and OSAL options can be disabled to further reduce image and
    kernel requirements
  - **ACTION:** Explore using QEMU instruction tracing or `strace` to
    generate a syscall dump for cFS to identify which kernel options can be
    removed

- SGL SDK -> cFS build instructions & `meta-aerospace`
  - Discussed transferring the
    [cFS Yocto SDK build instructions Gist](https://gist.github.com/robwoolley/04ea0872a8ceb6cf7d3fa0ebab180b64#file-gistfile1-txt)
    into a `docs/` Markdown file referenced from `README.md` in
    [meta-aerospace](https://github.com/elisa-tech/meta-aerospace)
  - Added Matthias ([`@mattthias`](https://github.com/mattthias)) to the
    `meta-aerospace` repository to contribute the documentation PR
  - Yassine asked whether there are future plans to register
    `meta-aerospace`/SGL in the
    [OpenEmbedded Layer Index](https://layers.openembedded.org/layerindex/branch/master/layers/)
    (potentially targeting the next LTS)
    - **ACTION:** This is a good question and we should discuss next time
  - **ACTION:** Matthias - Opening a PR in `meta-aerospace` transferring the
    SGL/SDK cFS build instructions from the Gist into the repository
    documentation

**Not discussed / Carryover items**

- [Kernel minimization effort]: Linux docs
  - **ACTION:** Matt - Working through constructive feedback received on the
    Linux patches sent to the kernel doc mailing list

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)
  - **NEW** [#269 Contributing.md: Add DCO fix instructions](https://github.com/elisa-tech/wg-aerospace/pull/269)
  - **NEW** [#267 Document the automated AArch64/QEMU cabin lights demo](https://github.com/elisa-tech/wg-aerospace/pull/267)
  - [#237 Update cFS demo to use Ogma 1.15.0](https://github.com/elisa-tech/wg-aerospace/pull/237)
  - [#231 ARINC 615A Tool Suite](https://github.com/elisa-tech/wg-aerospace/pull/231)
  - [#177 Mixed crit workshop](https://github.com/elisa-tech/wg-aerospace/pull/177)

- Revisit parking lot items
  - **ACTION:** Matt - Work on [merging material supporting the Xen Summit talk](https://github.com/elisa-tech/wg-aerospace/pull/177)

---

## 20261106

**Attendance**

- Matt Weber - The Boeing Company
- Rob Woolley - Wind River Systems, Inc.
- Ivan Perez - KBR @ NASA
- Shefali Sharma
- Martin Halle - Hamburg University of Technology
- Yassine Cherni - GoMyRobot
- Leonidas Kosmidis - BSC

**Discussion topics**

- Kernel minimization effort & KCOV documentation
  - Matt submitted Linux patches for the minimization guide and KCOV
    documentation to the linux-doc and KCOV mailing lists (addressing
    clarifications, licensing, and minimization guide)
    - Discussion/Patches:
      <https://lore.kernel.org/linux-doc/20261105013823.29741-1-matthew.l.weber@gmail.com/>
    - PR: <https://github.com/matthew-l-weber/linux/pull/1>
  - Matt and Ivan updated documentation and Docker files so that the
    "Hello World" and "Hello Init" examples are fully containerized and
    reproducible
  - Matt updated the [Documentation wrt discussion w/ Ivan](https://github.com/elisa-tech/wg-aerospace/blob/develop-kernel-minimization/docs/minimal-linux/HelloInit.md)
  - Addressed line count measurement discrepancies between builds (one
    discrepancy was due to using a full defconfig instead of a bottom-up build)
  - **ACTION:** Matt - Work through constructive feedback received on the
    Linux patches sent to the kernel doc mailing list
  - **ACTION:** Ivan - Walk through updated HelloInit documentation and
    examples to verify line counts match and containerized workflow is
    reproducible

- cFS integration as init process & Docker build environment
  - Discussed technical requirements for running cFS as an init process,
    including a minimal root filesystem containing the `core-cpu1` binary
    and `cf` directory
  - Explored static vs dynamic linking to reduce glibc/libm dependencies,
    and evaluated the MUSL library as a license-compatible alternative
  - Discussed handling cFS execution / automatic restarts and potential need
    for an init wrapper to handle mounts before executing cFS
  - Martin demonstrated a successful run of the sample cFS app in the current
    environment (with sudo):
    ```text
    sudo ./core-cpu1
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
    CFE_PSP: initializing module 'eeprom_mmap_file' with ID 0110ff02
    CFE_PSP: Using MMAP simulated EEPROM implementation
    CFE_PSP: initializing module 'port_notimpl' with ID 0110ff03
    CFE_PSP: I/O Port access not implemented
    CFE_PSP: initializing module 'iodriver' with ID 0110ff04
    CFE_PSP: initializing module 'linux_sysmon' with ID 0110ff05
    CFE_PSP: EEPROM Range (2) created: Start Address = F651D4CEE000, Size = 00080000 Status = 0
    CFE_PSP: initializing module 'endian_api' with ID 0110ff06
    CFE_PSP: Host CPU Endian=LITTLE
    CFE_PSP: initializing module 'ram_notimpl' with ID 0110ff07
    CFE_PSP: Physical RAM access not implemented
    CFE_PSP: Starting the cFE with a POWER ON reset.
    CFE_PSP: Clearing out CFE CDS Shared memory segment.
    CFE_PSP: Clearing out CFE Reset Shared memory segment.
    CFE_PSP: Clearing out CFE User Reserved Shared memory segment.
    1980-001-00:13:19.55663 CFE_ES_SetupResetVariables: POWER ON RESET due to Power Cycle (Power Cycle).
    1980-001-00:13:19.55679 CFE_ES_Main: CFE_ES_Main in EARLY_INIT state
    Number of addresses returned by backtrace = 1
    CFE_PSP: CFE_PSP_AttachExceptions called
    1980-001-00:13:19.55719 CFE_ES_Main: CFE_ES_Main entering CORE_STARTUP state
    1980-001-00:13:19.55719 CFE_ES_CreateObjects: Starting Object Creation calls.
    ```
  - Found option for static app build:
    ```text
    #  <cpuname>_STATIC_APPLIST : list of applications to build and statically
    #       link with the CFE executable.  This is similar to the "APPLIST"
    #       except the application is built with STATIC linkage, and it is
    #       included directly when linking the CFE core executable itself.
    #       No separate application file is generated for these apps.
    ```
  - Agreed to use existing ARM toolchain rather than creating full SGL build
  - Reviewed existing Gist and Docker files as starting point for cFS build
    sequence:
    - Baseline Dockerfile:
      `docs/minimal-linux/hello-cfs/Dockerfile.step0-cfs-baseline`
    - PR changes reference:
      <https://github.com/elisa-tech/wg-aerospace/pull/257/changes#diff-bcedf95c727e8451faf9d6a415167f84abdc573545c9192909f4101824d0bf1aR68>
  - **ACTION:** Matt - Copy CFS build sequence from Gist into the Dockerfile as
    commented-out steps to provide a starting baseline
  - **ACTION:** Martin - Continue working on CFS build from Hello CFS Dockerfile
    baseline, test running CFS as an init process, and report findings/issues

- AI transcription tools discussion
  - Team discussed inaccuracies in AI speaker identification and noted risks of
    misattributed meeting statements
  - Agreed that raw meeting transcripts should not be shared externally

**Not discussed but FYI**

- QEMU instruction introspection for coverage
  - Carryover ACTION: Rob - Look for the video link on QEMU instruction introspection

- SGL SDK -> cFS build instructions

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)
  - [#257 Starting point for kernel minimization effort](https://github.com/elisa-tech/wg-aerospace/pull/257)
  - [#237 Update cFS demo to use Ogma 1.15.0](https://github.com/elisa-tech/wg-aerospace/pull/237)
  - [#231 ARINC 615A Tool Suite](https://github.com/elisa-tech/wg-aerospace/pull/231)
  - [#177 Mixed crit workshop](https://github.com/elisa-tech/wg-aerospace/pull/177)

- Revisit parking lot items
  - ACTION: Matt - Work on [merging material supporting the Xen Summit talk](https://github.com/elisa-tech/wg-aerospace/pull/177)

---

## 20261030

**Attendance**

- Matt Weber - The Boeing Company
- Yassine Cherni - GoMyRobot
- Ivan Perez - KBR @ NASA
- Leonidas Kosmidis - BSC
- Shefali Sharma
- Paulpandian Velusamy

**Discussion topics**

- Kernel minimization effort
  - ACTION: Weber - Need to walk example and check again prior sloc table in helloinit.md, Ivan's live use case walk through in the call had higher values
  - Continued to walk the HelloInit steps - got through kcov and found a broken assumption as sysfs is off with tiny
  - [Feedback on Kernel doc update](https://github.com/matthew-l-weber/linux/pull/1)
  - **ACTION:** Everyone is welcome to start to look at the next step where we take the HelloInit.md process and apply it to cFS
    - We started to sketch it out here - <https://github.com/elisa-tech/wg-aerospace/pull/257/changes#diff-41fdbdf2764036e2ecb603de8840ec101abe6d24c6f89299eee9b40b345046c3>
    - And it would take a build sequence like "SGL SDK -> cFS build instructions" we had been working in prior calls as a start

**Not discussed but FYI**

- QEMU instruction introspection for coverage
  - Carryover ACTION: Rob - Look for the video link on QEMU instruction introspection

- SGL SDK -> cFS build instructions

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)
  - [#257 Starting point for kernel minimization effort](https://github.com/elisa-tech/wg-aerospace/pull/257)
  - [#237 Update cFS demo to use Ogma 1.15.0](https://github.com/elisa-tech/wg-aerospace/pull/237)
  - [#231 ARINC 615A Tool Suite](https://github.com/elisa-tech/wg-aerospace/pull/231)
  - [#177 Mixed crit workshop](https://github.com/elisa-tech/wg-aerospace/pull/177)

- Revisit parking lot items
  - ACTION: Matt - Work on [merging material supporting the Xen Summit talk](https://github.com/elisa-tech/wg-aerospace/pull/177)

---

## 20261023

**Attendance**

- Matt Weber - The Boeing Company
- Yassine Cherni - GoMyRobot
- Ivan Perez - KBR @ NASA
- Leonidas Kosmidis - BSC
- Shefali Sharma
- Martin Halle - Hamburg University of Technology

**Discussion topics**

- Leonidas presented on ["Faithful Emulation of Space Processors SoCs using Open Source Technologies"](https://onedrive.live.com/?id=%2Fpersonal%2F01b8647ed2301e95%2FDocuments%2FSMC%2DIT%202026%2FKosmidis%5FSpace%5FProcessors%5FQEMU%5FELISA%5FOct%5F2026%2Epdf&listurl=%2Fpersonal%2F01b8647ed2301e95%2FDocuments&ithint=file%2Cpdf&e=taUegA&migratedtospo=true&parent=%2Fpersonal%2F01b8647ed2301e95%2FDocuments%2FSMC%2DIT%202026&redeem=aHR0cHM6Ly8xZHJ2Lm1zL2IvYy8wMWI4NjQ3ZWQyMzAxZTk1L0lRRG1wemF2NkFpdlNvenZoR0FsbnpDcUFjYTlTYmlwaFN0cWx6VTE1VTlTdFZFP2U9dGFVZWdB&ga=1)
  - [**Recording**](https://zoom.us/rec/share/042njoaTE_1LK4mfYFemextrY_ApO1v0V4axot-oFvYBRExAWa-X5NCPg6QsMwdN.jAftrhvUmBguxCZt)

- Kernel minimization effort
  - [Feedback on Kernel doc update](https://github.com/matthew-l-weber/linux/pull/1#issuecomment-6336553402)
  - Ivan did a walk through
    - Pre-built files for sequence with Dockerfile and then source file
    - kcov instruction flow is confusing
    - instructions refer to sloc script that isn't in the ELISA PR as it was moved to Linux PR
    - TBD Weber to work with Ivan to add example files from call to a comment on the PR
  - Carryover ACTION: Decide if we look at coverage at the instruction or source code level
  - Carryover ACTION: TESTING - review [basics of minimizing](https://matthew-l-weber.github.io/linux/admin-guide/kernel-minimization.html)
  - PR: [Starting point for kernel minimization effort - #257](https://github.com/elisa-tech/wg-aerospace/pull/257)

**Not discussed but FYI**

- QEMU instruction introspection for coverage
  - Carryover ACTION: Rob - Look for the video link on QEMU instruction introspection

- SGL SDK -> cFS build instructions

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)
  - [#257 Starting point for kernel minimization effort](https://github.com/elisa-tech/wg-aerospace/pull/257)
  - [#237 Update cFS demo to use Ogma 1.15.0](https://github.com/elisa-tech/wg-aerospace/pull/237)
  - [#231 ARINC 615A Tool Suite](https://github.com/elisa-tech/wg-aerospace/pull/231)
  - [#177 Mixed crit workshop](https://github.com/elisa-tech/wg-aerospace/pull/177)

- Revisit parking lot items
  - ACTION: Matt - Work on [merging material supporting the Xen Summit talk](https://github.com/elisa-tech/wg-aerospace/pull/177)

---

## 20261016

**Attendance**

- Matt Weber - The Boeing Company
- Martin Halle - Hamburg University of Technology
- Rob Woolley - Wind River Systems, Inc.
- Ivan Perez - KBR @ NASA
- Shefali Sharma
- Yassine Cherni - GoMyRobot
- Leonidas Kosmidis - BSC
- Wanja Zaeske - DLR
- Nick Zajerko-McKee - VORAGO Technologies
- Benjamin Pellieux - Coros Space

**Discussion topics**

- QEMU instruction introspection for coverage
  - Link to EPAM Xen fault injection [plus all the coverage discussion videos](https://wiki.xenproject.org/wiki/FuSa_SIG/Meetings) (Search for coverage and/or EPAM to find patches plus videos)
  - ACTION: Rob - Look for the video link on QEMU instruction introspection.
    - [Instrumenting, Introspection, and Debugging with QEMU](http://events17.linuxfoundation.org/sites/events/files/slides/presentation_9.pdf)

- Kernel minimization effort
  - ACTION: Need to decide if we look at coverage at the instruction or source code level
  - ACTION: TESTING!!! Start here to review [basics of minimizing](https://matthew-l-weber.github.io/linux/admin-guide/kernel-minimization.html)
  - ACTION: Matt to demo basic app using instructions

- Leonidas presented on ["Faithful Emulation of Space Processors SoCs using Open Source Technologies"](https://onedrive.live.com/?id=%2Fpersonal%2F01b8647ed2301e95%2FDocuments%2FSMC%2DIT%202026%2FKosmidis%5FSpace%5FProcessors%5FQEMU%5FELISA%5FOct%5F2026%2Epdf&listurl=%2Fpersonal%2F01b8647ed2301e95%2FDocuments&ithint=file%2Cpdf&e=taUegA&migratedtospo=true&parent=%2Fpersonal%2F01b8647ed2301e95%2FDocuments%2FSMC%2DIT%202026&redeem=aHR0cHM6Ly8xZHJ2Lm1zL2IvYy8wMWI4NjQ3ZWQyMzAxZTk1L0lRRG1wemF2NkFpdlNvenZoR0FsbnpDcUFjYTlTYmlwaFN0cWx6VTE1VTlTdFZFP2U9dGFVZWdB&ga=1)

- FYI from Matt - Haoda Wang <haoda.wang@columbia.edu> contacted me with HPSC and fault tolerant research interest. I've invited him to our weekly calls.

**Not discussed but FYI**

- SGL SDK -> cFS build instructions
  - Direction: Add the instructions to a `docs/` folder in [meta-aerospace](https://github.com/elisa-tech/meta-aerospace).

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items
  - ACTION: Matt - Work on [merging material supporting the Xen Summit talk](https://github.com/elisa-tech/wg-aerospace/pull/177).

---

## 20261009

**Attendance**

- Matt Weber - The Boeing Company
- Martin Halle - Hamburg University of Technology
- Rob Woolley - Wind River Systems, Inc.
- Ivan Perez - KBR @ NASA
- Shefali Sharma
- Yassine Cherni - GoMyRobot
- Benjamin Pellieux - Coros Space

**Discussion topics**

- QEMU instruction introspection for coverage
  - Discussed a possible automation approach to distinguish enabled kernel subsystems from those actually observed in execution.
  - ACTION: Rob - Look for the video link on QEMU instruction introspection.
  - ACTION: Matt - Get the EPAM Xen information on a similar approach.
  - Yassine shared [QEMU with cache-aware fault injection support](https://github.com/radshield/qemu-hce).

- SGL SDK -> cFS build instructions
  - Martin continued the live walkthrough of the [updated instructions](https://gist.github.com/robwoolley/04ea0872a8ceb6cf7d3fa0ebab180b64).
  - Direction: Add the instructions to a `docs/` folder in [meta-aerospace](https://github.com/elisa-tech/meta-aerospace).

- [Starting point for kernel minimization effort - #257](https://github.com/elisa-tech/wg-aerospace/pull/257)
  - Shared a [medical-device workload tracing example](https://elisa.tech/blog/2023/05/03/what-happens-when-openaps-commands-run-on-linux/) using the workload documentation added to the kernel docs.
  - ACTION: Matt - Try Ivan's Dockerfile steps; Ivan reported no output when he tried them.
  - Goal: Use and improve the existing workload documentation. Keep the working group's example focused on the basics without additional userspace tooling, for example using QEMU/GDB.

**Not discussed but FYI**

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items
  - ACTION: Matt - Work on [merging material supporting the Xen Summit talk](https://github.com/elisa-tech/wg-aerospace/pull/177).

---

## 20261002

**Attendance**

- Matt Weber - The Boeing Company
- Ivan Perez - KBR @ NASA
- Martin Halle - Hamburg University of Technology
- Rob Wooley - Wind River Systems, Inc.
- Yassine Cherni - GoMyRobot
- Benjamin Pellieux - Coros Space
- Leonidas Kosmidis - BSC

**Discussion topics**

- SGL SDK -> cFS build instructions
  - Matt added findings to - <https://gist.github.com/robwoolley/04ea0872a8ceb6cf7d3fa0ebab180b64?permalink_comment_id=6352526#gistcomment-6352526>
  - Martin doing a live walk through

**Not discussed but FYI**

- Raphel interested in giving Hypervisor talk
  - ACTION: Weber asked Min about a seminar and email thread with Martin + Raphel is started

- [Starting point for kernel minimization effort - #257](https://github.com/elisa-tech/wg-aerospace/pull/257)
  - Weber mentioned in SGL call and shared a link for others to review
  - ACTION: Weber reaching out to Shefali who contributed to the workflow tracing docs

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items
  - ACTION: Matt - Going to work on [merging material supporting the Xen summit talk](https://github.com/elisa-tech/wg-aerospace/pull/177)

---

## 20260925

**Attendance**

- Matt Weber - The Boeing Company
- Ivan Perez - KBR @ NASA
- Martin Halle - Hamburg University of Technology
- Benjamin Pellieux - Coros Space

**Discussion topics**

- (Weber) [Presented at Xen Summit last week](https://xensummit2026.sched.com/event/2RDrH/arinc-653-on-xen-a-unikraft-safety-architecture) - has slide and video (soon) links
  - ACTION: Matt - Going to work on [merging material supporting that talk](https://github.com/elisa-tech/wg-aerospace/pull/177)

- [Starting point for kernel minimization effort - #257](https://github.com/elisa-tech/wg-aerospace/pull/257)
  - Practice to trace userspace and identify kernel dead code? (glues evaluation practice against a minimized config)
    - Could be a steering file and/or to get to a tool that glues it together?
  - Another example of code base size for userspace framework [a653lib](https://github.com/airbus/a653lib)
    - Could cross check size against other open impl to add to the userspace table

- New releases of Copilot <https://github.com/Copilot-Language/copilot/releases/tag/v4.8.1> and Ogma <https://github.com/nasa/ogma/releases/tag/v1.16.0>

- Raphel interested in giving Hypervisor talk
  - ACTION: Weber to ask Min about a seminar (use Martin's email to open the discussion)

- Ogma simulink diagram -> tree of files/dirs w/ spec

**Next time**

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

---

## 20260918

**Attendance**

- Matt Weber - The Boeing Company
- Ivan Perez - KBR @ NASA
- Brian Wood - The Boeing Company
- Pawel Wodnicki - 32bitmicro
- Rob Woolley - Wind River System
- Shefali Sharma
- Yassine Cherni - GoMyRobot
- Benjamin Pellieux - Coros Space

**Discussion topics**

- Added videos to register ("Devcontainer", "cFS SGL prebuilt")
  - <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/register.md#seminars-talks-and-blog-posts>

- SGL SDK -> cFS build instructions
  - Matt added findings to - <https://gist.github.com/robwoolley/04ea0872a8ceb6cf7d3fa0ebab180b64?permalink_comment_id=6352526#gistcomment-6352526>

- Ogma simulink diagram -> tree of files/dirs w/ spec (figures out component layout based on a set of models)
  - Next step wiring them together
  - Need diagram with enough complexity to get mapped to functions

- cFS on Min Linux concept
  - SLOC, function counts metrics (distro generic)
    - Kernel APIs
    - Assuming direct cFS start from setting as bootargs init=<cFS start application> (minimal user space libs)
  - How do we resume working this topic?
    - More of a sell from Ivan's perspective to drive interest
      - Could use counts and cfg that Nix refined for the Kernel
      - Add a image build for the meta-aerospace cFS using measurement kernel config - iterate from this removing user space
      - Landing page - doc that talks about current state of minimizing, how to get counts, how to try it and/or get general feedback
        - [Nix minimizing doc](https://github.com/elisa-tech/wg-aerospace/blob/main/demos/AvioNix-demo/NixBasedKernelConfig.md)
          - Covers most steps but not completely user friendly
        - [Minimizing plan](https://github.com/elisa-tech/wg-aerospace/issues/168)
        - [Linux Kernel minimized config refs](https://github.com/elisa-tech/wg-aerospace/issues/139)
        - [(draft)Minimal linux kernel plan](https://github.com/elisa-tech/wg-aerospace/pull/179)
    - Process we use - iteration on change / test / doc of the exercise (distro generic)
    - Clear userspace application support / integration approaches for understanding if a Kernel is missing a config feature
    - ACTION: Ivan was going to start an outline and we work parts of the existing material in
      - <https://github.com/elisa-tech/wg-aerospace/pull/257/changes>
      - Structured assuming a new user that built Linux for the first time and was tasked to minimize it
      - Ties the basics together
      - Separate template to capture a workload like cFS
    - ACTION: Matt
      - [Grab basic process example to add to the doc / qemu launch](https://github.com/elisa-tech/wg-aerospace/pull/257/changes#r4049822174)
      - [See if I can get the sloc counter as well to for metrics part](https://github.com/unikraft/unikraft/pull/1880/changes)
    - Should note in the basic example the assumptions
      - Do we adhere to any of the POSIX standards as a requirement?
      - Do we assume multiuser system or init system
    - Next time - walk the progression as a new user to Linux
      - Removing networking stack
      - Measuring
      - Review progression so far

**Next time**

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

---

## 20260911

**Attendance**

- Matt Weber - The Boeing Company
- Martin Halle - Hamburg University of Technology
- Shefali Sharma
- Benjamin Pellieux - Coros Space
- Yassine Cherni - GoMyRobot
- Ivan Perez - KBR @ NASA
- Leonidas Kosmidis - BSC
- Rob Woolley - Wind River System

**Discussion topics**

- SGL SDK -> cFS build instructions
  - TBD add docs to meta-aerospace
    - SGL would add docs for prebuilt SDK use (Longer term - SGL releases images and SDK that we use)
    - meta-aerospace documents use of the prebuilt SDK for cFS building
    - meta-aerospace documents use of cFS built as part of a Yocto build
  - Martin tried to follow [Draft instructions](https://gist.github.com/robwoolley/04ea0872a8ceb6cf7d3fa0ebab180b64#file-gistfile1-txt)
    - Suggestion: Open the wg-aerospace project in vscode and then click "open in devcontainer" when prompted. Use the terminal from this perspective within the vscode and you'll have the dependencies needed.
  - Matt got filesystem error `bitbake core-image-minimal -c populate_sdk` - trying again to get more logs

- Ogma simulink gen

- cFS on Min Linux concept
  - SLOC, function counts metrics (distro generic)
    - Kernel APIs
    - Assuming direct cFS start from setting as bootargs init=<cFS start application> (minimal user space libs)
  - How do we resume working this topic?
    - More of a sell from Ivan's perspective to drive interest
      - Could use counts and cfg that Nix refined for the Kernel
      - Add a image build for the meta-aerospace cFS using measurement kernel config - iterate from this removing user space
      - Landing page - doc that talks about current state of minimizing, how to get counts, how to try it and/or get general feedback
        - [Nix minimizing doc](https://github.com/elisa-tech/wg-aerospace/blob/main/demos/AvioNix-demo/NixBasedKernelConfig.md)
          - Covers most steps but not completely user friendly
        - [Minimizing plan](https://github.com/elisa-tech/wg-aerospace/issues/168)
        - [Linux Kernel minimized config refs](https://github.com/elisa-tech/wg-aerospace/issues/139)
        - [(draft)Minimal linux kernel plan](https://github.com/elisa-tech/wg-aerospace/pull/179)
    - Process we use - iteration on change / test / doc of the exercise (distro generic)
    - Clear userspace application support / integration approaches for understanding if a Kernel is missing a config feature

**Next time**

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

## 20260904

**Attendance**

- Matt Weber - The Boeing Company
- Martin Halle - Hamburg University of Technology
- Shefali Sharma
- Benjamin Pellieux - Coros Space
- Yassine Cherni - GoMyRobot
- Ivan Perez - KBR @ NASA
- Leonidas Kosmidis - BSC

**Discussion topics**

- Demo of the change in workflow to use a devcontainer
  - Starting from a [new user's perspective here](https://github.com/elisa-tech/wg-aerospace#elisa-aerospace-working-group)
  - Action: add the prior video demos and such to our resources as well as this one

- SGL SDK -> cFS build instructions
  - TBD add docs to meta-aerospace
  - Martin tried to follow [Draft instructions](https://gist.github.com/robwoolley/04ea0872a8ceb6cf7d3fa0ebab180b64#file-gistfile1-txt)
    - Action: Matt to add to devcontainer the pre-reqs so this runs.
    - Suggestion: Open the wg-aerospace project in vscode and then click "open in devcontainer" when prompted. Use the terminal from this perspective within the vscode and you'll have the dependencies needed.
  - Matt got this error

  ```bash
  | DEBUG: Executing shell function do_configure
  | cp: failed to get current directory No such file or directory (os error 2)
  | WARNING: exit code 1 from a shell command.
  ERROR: Task (virtual:native:/workspaces/wg-aerospace/meta-aerospace/cfs-sgl-qemuriscv64/build/../layers/openembedded-core/meta/recipes-devtools/perl/perl_5.38.4.bb:do_configure) failed with exit code '1'
  NOTE: Tasks Summary: Attempted 1162 tasks of which 216 didn't need to be rerun and 1 failed.
  ```

- Discussed Ogma generation

- Check if the Xen summit will be recorded - <https://xenproject.org/resources/summit-2026/>
  - Ask Matt for vouchers for free virtual attendance (live)

- Wendi shared public work from the LLVM Qualification Working Group and asked whether anyone might have capacity to provide a functional safety review.
  The group is developing generic workflows, templates, and guidance for establishing confidence in the use of software tools.
  Although this work originates in the LLVM community, it is intended to be reusable for other open-source projects and tools and across IEC 61508, EN 50716, ISO 26262, IEC 62304, and DO-178C/DO-330. <https://llvm.org/docs/QualGroup.html>
  - Current contributions: <https://github.com/llvm/llvm-wgs/pulls>
    - PR #38 – Workflow views and graph generator
    - PR #46 – TPL-001: Need for Tool Confidence (already merged)
    - PR #47 – TPL-006: Safety Considerations
    - PR #48 – TPL-002: Tool Usage Plan
    - PR #57 – TPL-003: Tool Classification Report
    - PR #73 – TPL-004: Tool Qualification Report
    - TPL-005, a Safety Manual template with accompanying guidance, is planned next.
  - Now that TPL-001 has been merged, it can serve as the starting version for evaluating GCC, QEMU, and OpenFastTrace usage in the Xen FuSa WG. Templates have not yet been applied to those tools, so this is not a request to review completed Xen examples. At this stage, review of the generic templates and guidance themselves is sought.
  - Review of TPL-003 and TPL-004 would be especially valuable (most substantial artifacts; cover tool-malfunction analysis and classification, qualification approaches, evidence, supporting controls, and differences among standards).
  - Even feedback limited to one template, one standard, or a few specific sections would be helpful.
  - Already shared with the ELISA Tools Working Group, plus Eclipse and AGL ecosystems. Direct review through GitHub is preferred for transparency; confidential technical comments by email can also be considered.

**Next time**

- cFS on Min Linux concept
  - Ivan: Getting traction/discussion on this

- (carried from 20260828) Roundtable / brainstorming approach for main call (Wanja/Martin)
  - What topic should we bring next call?

- (carried from 20260828) QEMU pre-built for HPSC follow-up
  - Action: Weber to follow up with Microchip (license/binary distro check)

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

---

## 20260828

**Attendance**

- Matt Weber - The Boeing Company
- Ivan Perez - KBR @ NASA
- Martin Halle - Hamburg University of Technology
- Rob Woolley - Wind River System
- Leonidas Kosmidis - BSC
- Pawel Wodnicki - 32bitmicro
- Wanja Zaeske - DLR

**Discussion topics**

- QEMU pre-built for HPSC - would this be beneficial?
  - bound environment? devcontainer / build and then instructions to use it
  - license violation with binary distro???? need to check
  - Action: Weber to follow up with Microchip

- Ogma and nix - template expansion error - change is complete and staged for next release (end of Sept)

- Ivan still looking into Ogma block diagram gen for cFS

- Action: Weber to prepare for next time to present the devcontainer approach to starting up the env (more / less walk the docs). Record this for adding to our instructions.

- SGL talked a bit about CI challenges with fork'n and proposing updates to meta-sgl
  - A fork should be able to locally run on CI resources they manage (or have less limitation opening a PR upstream and use the project's runners)
  - CI workflows should have more conditions such that large rebuilds only occur then needed for non-common items

- Rob shared a space grade linux set of steps to build a SDK to later use for a cFS build
  - TBD add docs to meta-aerospace
  - [Recording of Draft Instructions walk through](TBD add from <https://elisa.tech/community/meetings/> for this call)
  - [Draft instructions](https://gist.github.com/robwoolley/04ea0872a8ceb6cf7d3fa0ebab180b64#file-gistfile1-txt)
  - TBD targeting initial hardware once demo/instructions are stable

- Discussed university / research groups joining ELISA (pointed people towards sending Min a note)

- Presentation on QEMU (Leonidas)
  - Targeting Oct 2nd in this use case call

**Next time?**

- cFS on Min Linux concept
  - Ivan: assuming direct cFS start from setting as bootargs init=<cFS start application>

- Roundtable / brainstorming approach for main call (Wanja/Martin)
  - What topic should we bring next call?

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

---

## 20260821

**Attendance**

- Martin Halle - Hamburg University of Technology
- Ivan Perez - KBR @ NASA
- Brian Wood - Boeing
- Leonidas Kosmidis - BSC
- Shefali Sharma
- Rob Woolley - WRS

**Discussion topics**

- Progress on Simulink to OGMA application transitions
  - Ivan presented Simulink to model implementation implement din Haskell
  - Discussion of what should be generated:
    - Full generation incl. function vs. partial generation (container)
    - Possible partial container generation workflow
      - Create functions from Simulink blocks
      - Create interfaces between blocks (can be scalar signals/vectors/matrices or more complex structs)
      - Auto-connect what's possible
      - Leave detailed implementation / special interfaces to the user (structs could be added out of code generation)
      - Ivan implemented a possible solution stub live, looks promising
  - Discussion on containers and links between them, what’s possible / needed in Simulink
    - Identification that there are 1:1 relations between Simulink and OGMA items (like constants) that may be useful

- cFS recipe on meta-aerospace
  - (Postponed to next time) (SDK flow - Case 1) Package / build existing demo application (Rob's workflow discussion)
  - Discussion for what target: HW or QEMU (ARM/???):
    - Decision: Rob can setup the demo to show
      - Yocto SDK to build cFS and
      - deploy cFS application to a QEMU instance,
      - alternatively (via pivot) to HW, likely Beaglebone,
      - but other HW would be possible

- Information if we want to continue on hypervisors (likely not any time soon)
  - (Martin) Read about PRTOS Hypervisor: <https://github.com/prtos-project/prtos-hypervisor>

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

## 20260814

**Attendance**

- Matt Weber (The Boeing Company)
- Ivan Perez (KBR @ NASA)
- Martin Halle - Hamburg University of Technology
- Brian Wood - Boeing
- Pawel Wodnicki - 32bitmicro
- Wanja Zaeske - DLR
- Shefali Sharma

**Discussion topics**

- Ogma demo update status
  - Draft PR <https://github.com/elisa-tech/wg-aerospace/pull/237>
  - Ivan's progress on getting other 2 apps auto-gen'd
  - Shared PR material and doc updates to support (couple quick MRs for generated naming updates)
  - Ivan did a ogma walk through
  - ACTION: Weber: for these changes to work - need to bump to ubuntu latest and not locking to release such that we get Ogma
    - We'll need to bump this in the Makefile to pickup the container with 1.15+
    - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/src/monitors/Makefile#L17>
    - This change maintains existing demos (definitely other envs pulling Ogma in not using the Container would also need updates.)

- cFS recipe on meta-aerospace
  - Complete
    - Rob's [PR: layer move to ELISA meta-aerospace](https://github.com/elisa-tech/meta-aerospace/pull/5)
    - Matt's pjt files update [PR: CI, Contrib and licensing](https://github.com/elisa-tech/meta-aerospace/pull/4/changes)
  - (Next time) (SDK flow - Case 1) Package / build existing demo application (Rob's workflow discussion)
  - Hardware builds
    - New: SGL discord had a thread started on HPSC support, Matt published this - <https://github.com/elisa-tech/meta-sgl/pull/61>
    - Mentioned to Pawel that opening a PR on meta-sgl will use their CI runners and could help with rebuild testing

- Idea: Roundtable or approach on main call for brainstorming / innovative discussions? (Wanja/Martin)

- (Next time) cfs on Min Linux concept
  - Ivan: assuming direct cFS start from setting as bootargs init=<cFS start application>

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

---

## 20260807

**Attendance**

- Matt Weber (The Boeing Company)
- Ivan Perez (KBR @ NASA)
- Martin Halle - Hamburg University of Technology
- Brian Wood - Boeing
- Rob Woolley - Wind River

**Discussion topics**

- Ogma
  - ACTION: Ivan - plans to make an update to the current demo
  - Draft PR <https://github.com/elisa-tech/wg-aerospace/pull/237>
  - Version update plus cfs bump
  - 1 of our 3 apps is auto-gen (trying to get other two as well using new Ogma feature)

- DASC
  - Wanja has a NixOS-talk for embedded Linux in Avionics as a tutorial session

- cfs on Min Linux (starting to hear more interest from NASA to look at a concept) (Possible demo?)
  - Action:
    - Ivan checking to see if there is opportunity for NASA contribution to help us build it
    - Matt can help NASA fill out scenarios and use case details to help us set reqt for this (plus set prior research known constraints)

- cFS recipe on meta-sgl
  - Moved PX4 into [another repo](https://github.com/robwoolley/meta-px4) - Has a on target build workflow and renode/qemu hardware sim
  - Rob's ready to PR over into ELISA meta-aerospace
  - Matt needs to merge PR after resolving comments from Ramon - [PR: meta-aerospace - CI, Contrib and licensing](https://github.com/elisa-tech/meta-aerospace/pull/4/changes)
  - Next time
    - (SDK flow - Case 1) Package / build existing demo application (ACTION: Rob taking a look at this to discuss a workflow next time)
    - Hardware builds

- Blog post status (Basic demo)
  - [Draft from LXF marketing](https://docs.google.com/document/d/1wh-UV0HaqnnQbdP7qGcR7SJOn62R570HHTBfbi7wcCs/edit?usp=sharing)
  - Action: Matt to reply to LXF to release
  - Next post idea - meta-sgl work once we have a hardware target ready

- Re: PREEMPT-RT - ELISA Online Seminar - Aerospace-focused
  - [AeroWG discussion](https://github.com/elisa-tech/wg-aerospace/blob/main/meeting-minutes/ELISA-AeroWG-Meeting-20260709.md#new-topics)
  - Action was to survey the list, no feedback from that.
  - What's next step?
  - A comparison scenario like "Linux stable vs Xenomai/RTEMS" (e.g., jitter, other items to compare/contrast, porting)
  - Embedded perspective - system tuning, state of the art for real-time tooling (e.g., analyzers) and virtualized systems with guest/partitions achieving real-time performance
  - Designing for I/O Drivers (are there multiple suggested approaches that could be compared?)

**Next time**

- PR: [ARINC 615a dataloader](https://github.com/elisa-tech/wg-aerospace/pull/231)

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

---

## 20260723

**Attendance**

- Matt Weber (The Boeing Company)
- Ivan Perez (KBR @ NASA)
- Rob Woolley - Wind River
- Pawel Wodnicki (32bitmicro)
- Benjamin Pellieux

**Discussion topics**

- cFS recipe on meta-sgl
  - Created - <https://github.com/elisa-tech/meta-aerospace>
  - [quick start and example cmdUtil app](https://github.com/robwoolley/meta-aerospace/pull/1)
  - (Ivan) talked through cFS question feedback
    - Doc workflows (update readme?)
      - SDK based approach for dev (formal final build may go to the full Yocto perspective to have a clean production image)
        - Is the first step, showing how to incrementally do this (vs doc'n it)?
        - Case (0) - Builds all of cFS plus mission apps (outside yocto)
      - Yocto based (kickstart, Yocto has a larger role)
        - Case (1) - cFS not designed to build as libs used generically by missions without cFS improvements to accommodate that style
        - Case (2) - cFS plus mission apps could be all wrapped within Yocto to output complete system image
  - Next steps
    - px4 split and then look towards migration to <https://github.com/elisa-tech/meta-aerospace>
    - (SDK flow - Case 1) Package / build existing demo application (ACTION: Rob taking a look at this to discuss a workflow next time)
      - Based on doc steps - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/docs/Build-cFS.md#apply-necessary-prebuild-patch-build-cfs-and-load-cfs-build-to-qemu-emulation>
      - Scripts - <https://github.com/elisa-tech/wg-aerospace/tree/main/demos/copilot/src/cfs/scripts>
      - App files - <https://github.com/elisa-tech/wg-aerospace/tree/main/demos/copilot/src/cfs/apps>
      - Env for ogma/depends - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/env/Dockerfile#L58>
    - What simulators would we want to hookup?
      - Is there an existing demo / scripts that could be added as examples on top of this? Not a new demo but a re-pkg'n.
    - Support for devcontainer sandboxing the user's dev env? (Yocto build, customization workflow)

- TSN hardware support? Is there a possible concept demo that could be interesting with this? (Ivan)
  - <https://docs.beagleboard.org/boards/beagleplay/01-introduction.html> ?
  - <https://www.beagleboard.org/boards/beagleplay>

- Pawel BSP status [(BeagleY-AI)](https://github.com/elisa-tech/wg-aerospace/issues/228)
  - CI build size challenges (custom runners)
  - <https://www.beagleboard.org/boards/pocketbeagle-2>
  - <https://www.beagleboard.org/boards/beagley-ai>
  - <https://www.beagleboard.org/boards/beaglev-fire>

- Ogma
  - New release (cFS updated to 7.0.1)
  - Active vs passive signals concept for monitor evaluation
  - Demo could be built for all apps from one template
  - ACTION: Ivan - plans to make an update to the current demo

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

**Items for Aug**

- PR: [ARINC 615a dataloader](https://github.com/elisa-tech/wg-aerospace/pull/231)

- Blog post status
  - Basic demo: [Updated draft from LXF marketing](https://docs.google.com/document/d/1wh-UV0HaqnnQbdP7qGcR7SJOn62R570HHTBfbi7wcCs/edit?usp=sharing)
  - Nix kernel tailoring/analysis blog post timeline

- Soon (talk accepted that will make the slides) - QEMU (Future call - Leonidas) - (starting in Use case call)
  - Once this is firm, ACTION: (Weber) Invite others from SGL and AeroWG

---

## 20260717

**Attendance**

- Matt Weber (The Boeing Company)
- Rob Woolley - Wind River
- Pawel Wodnicki (32bitmicro)
- Ivan Perez (KBR @ NASA)
- Brian Wood (The Boeing Company)
- Benjamin Pellieux

**Discussion topics**

- <https://elisa.tech/community/meetings/> now has video links on the respective call

- cFS recipe on meta-sgl - follow-up from Rob's demo last week
  - [Recording from 7/10](https://zoom.us/rec/play/YlvWNGvCFU8nmu9vfFevlR7BgqiNbZF8WQ_85qNL5jDICubI4-PZiXQMGrYCto6N3L80csZXW1QLB32Y.6y-BWDRxvEZT0Vnu)
  - <https://github.com/robwoolley/meta-aerospace>
  - I created 3 recipes:
    - `cfs-native-std-native` - Builds the native_std target config for the host machine using the documented steps in the README
    - `cfs-hosttools-native` - Builds cfeconfig_platformdata_tool and elf2cfetbl as host tools
    - `cfs` - Creates a sgl-linux target config using the CMake toolchain file from bitbake - Builds the sample missionconfig example against sgl-linux using simple.mk.
  - The end result is that I was able to run the core-cpu1 demo on both my build machine (using cfs-native-std-native) and inside QEMU (using cfs).
  - It now includes PX4 and F Prime as well. It also has kas configuration files that demonstrate how to build each framework for SGL on qemuarm64.
  - I have booted each framework in QEMU and tested them. The only thing holding me back from publishing it to a wider audience is that I want to be respectful to the NASA folks that work on cFS and F Prime. I would like to make sure that I am directing new users to use the correct target configurations and sample applications.
  - ACTION: (All) - feedback on trying this from us before moving to ELISA
    - [Weber's cmdUtil addition](https://github.com/robwoolley/meta-aerospace/pull/1)
  - ACTION: (Specific project stakeholders) - feedback that projects recipe assumptions are correct for configuration and build targets
    - Stakeholders (Ivan P to take questions to fprime & cfs)
    - Questions:
      - cFS
        - Recipes described here: <https://github.com/robwoolley/meta-aerospace/blob/main/README.cfs.md>
        - Currently hardcoded for MISSIONCONFIG=sample; Both sample_defs and simple_defs (symlink to cFE) are present; which is preferred?
        - Is there perhaps a more suitable way of overriding TBLTOOL? (see <https://github.com/robwoolley/meta-aerospace/blob/main/recipes-cfs/cfs/cfs/override-tbltool.patch>)
        - Added a custom target config "sgl-linux" to directly ingest the CMake Toolchain file from Yocto. Does NASA approve of this approach?
        - Does this approach for creating sgl-linux look appropriate for cFS? (<https://github.com/robwoolley/meta-aerospace/blob/main/recipes-cfs/cfs/cfs-7.0.1.inc#L89>)
          - Currently, the Yocto CMake toolchain file has to be copied in to create a cFS toolchain file: <https://github.com/robwoolley/meta-aerospace/blob/main/recipes-cfs/cfs/cfs-7.0.1.inc#L94>
          - As an alternative, would an override in cFE (<https://github.com/nasa/cFE/blob/1e74317f06eee26974f7a3c6ab2d9a24593ea193/cmake/mission_build.cmake#L626>) for setting CMAKE_TOOLCHAIN_CMAKE for non-native builds be acceptable? This would negate needing the copy as -DCMAKE_TOOLCHAIN_FILE=${WORKDIR}/toolchain.cmake would be used instead.
      - F Prime:
        - Recipes described here: <https://github.com/robwoolley/meta-aerospace/blob/main/README.fprime.md>
        - Created a native host tool that downloads the Scala + GraalVM PyPI package and runs it as a host tool: fprime-fpp-native_3.2.0.bb
        - Build the Ref app by default, is that the correct example to present as the default?
        - Are there any other tutorials or examples we should include? (<https://fprime.jpl.nasa.gov/latest/docs/tutorials/>)
  - ACTION: (Weber)
    - ELISA repo for [meta-aerospace](https://github.com/elisa-tech/meta-aerospace/)
    - [Todo, when migrated, add a visual of our assumed CI workflow and how it integrates with SGL for hardware access](https://github.com/elisa-tech/meta-aerospace/issues/1)
  - Next steps
    - Package / build existing demo application (ACTION: Rob taking a look at this to discuss a workflow next time)
      - Based on doc steps - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/docs/Build-cFS.md#apply-necessary-prebuild-patch-build-cfs-and-load-cfs-build-to-qemu-emulation>
      - Scripts - <https://github.com/elisa-tech/wg-aerospace/tree/main/demos/copilot/src/cfs/scripts>
      - App files - <https://github.com/elisa-tech/wg-aerospace/tree/main/demos/copilot/src/cfs/apps>
      - Env for ogma/depends - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/env/Dockerfile#L58>
    - What simulators would we want to hookup?
      - Is there an existing demo / scripts that could be added as examples on top of this? Not a new demo but a re-pkg'n.
    - Support for devcontainer sandboxing the user's dev env? (Yocto build, customization workflow)

- Pawel BSP status [(BeagleY-AI)](https://github.com/elisa-tech/wg-aerospace/issues/228)

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

**Items for Aug**

- PR: [ARINC 615a dataloader](https://github.com/elisa-tech/wg-aerospace/pull/231)

- Blog post status
  - Basic demo: [Updated draft from LXF marketing](https://docs.google.com/document/d/1wh-UV0HaqnnQbdP7qGcR7SJOn62R570HHTBfbi7wcCs/edit?usp=sharing)
  - Nix kernel tailoring/analysis blog post timeline

- Soon (talk accepted that will make the slides) - QEMU (Future call - Leonidas) - (starting in Use case call)
  - Once this is firm, ACTION: (Weber) Invite others from SGL and AeroWG

---

## 20260710

**Attendance**

- Matt Weber (The Boeing Company)
- Martin Halle (Hamburg University of Technology, TUHH)
- Rob Woolley - Wind River
- Pawel Wodnicki (32bitmicro)
- Ivan Perez (KBR @ NASA)
- Benjamin Pellieux
- Wanja Zaeske (DLR)
- Shefali Sharma

**Discussion topics**

- Demo cFS recipe addition to meta-sgl (Rob demo'd)
  - See the last call's notes for more details on this
  - [Recording from today](https://zoom.us/rec/play/YlvWNGvCFU8nmu9vfFevlR7BgqiNbZF8WQ_85qNL5jDICubI4-PZiXQMGrYCto6N3L80csZXW1QLB32Y.6y-BWDRxvEZT0Vnu)

- PR: [ARINC 615a dataloader](https://github.com/elisa-tech/wg-aerospace/pull/231)
  - Working through pkg dependencies to get to a point of build

- Copilot had a new release (Ogma release is coming July 21st)

**Possible topics**

- Pawel BSP status update [(BeagleY-AI)](https://github.com/elisa-tech/wg-aerospace/issues/228)

- [Mixed criticality meeting time poll](https://terminplaner6.dfn.de/en/p/a56b64ee888e0c0f528fc4aaa86ba5e7-1835668)

- Blog post status
  - Basic demo
    - [Updated draft from LXF marketing](https://docs.google.com/document/d/1wh-UV0HaqnnQbdP7qGcR7SJOn62R570HHTBfbi7wcCs/edit?usp=sharing)
  - New: Nix kernel tailoring/analysis blog post (ask Wanja?)

- Items to discuss on mailing list (ACTION: Weber to make posts)
  - New use case / demo: [ARINC 615a dataloader](https://github.com/elisa-tech/wg-aerospace/pull/231)
  - New use case / product capture: Linux RT capabilities - RTL webinar idea

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

---

## 20260703

**NO call 7/3/2026 (US on holiday)**

## 20260626

**Attendance**

- Matt Weber (The Boeing Company)
- Martin Halle (Hamburg University of Technology, TUHH)
- Brian Wood (The Boeing Company)
- Ivan Perez (KBR @ NASA)
- Pawel Wodnicki (32bitmicro)
- Ivan Rodriguez (Coros Space)
- Benjamin Pellieux
- Shefali Sharma
- Rob Woolley - Wind River

**Discussion topics**

- Nix seminar debrief (June 23 - AvioNix seminar happened this week)
  - Should we wait for the main AeroWG call or any points to mention today?
  - Very technical / deep dive - good tie of a practical example
  - Good clarifications on intentions of what Nix is trying to solve (Q/A from audience)
    - Talk split overview / concept with the example from AeroWg
  - Action: Do we look at a blog post (part of the talk video/demo portion with a post)?
    - We had discussed using Nix for kernel tailoring / analysis as a blog post, this could be that post.
  - Action: Link to video and seminar information after posted in our docs

- Embedded cFS demo - Migrate to SGL (continued)
  - Pawel BSP status update [(BeagleBone meta layer selection)](https://github.com/elisa-tech/wg-aerospace/issues/228)
    - Action: Pawel is looking into adding the build for a hw target: `BeagleY-AI`
    - Add a [new board config](https://github.com/elisa-tech/meta-sgl/tree/main/kas/machine)
    - Update workflow to include in [CI testing (new file similar to these in this folder)](https://github.com/elisa-tech/meta-sgl/tree/main/.github/workflows)
  - cFS/demo recipe addition to meta-sgl (Action: Rob mentioned walking through this in 7/10 call)
    - Move this [existing raw sequence](https://github.com/elisa-tech/wg-aerospace/blob/main/demos/docs/Build-cFS.md) as a recipe to assemble the demo on top of QEMU
    - Demo - create recipe so demo is built and included in target images
      - Docs and user experience could build on this so they pull images and go
    - Target QEMU(generic)
    - Run per current directions after QEMU is launched
    - Wanja did a similar [example to this with Nix](https://github.com/elisa-tech/wg-aerospace/tree/main/demos/AvioNix-demo/pkgs)

  - PhD thesis topics (brainstorming)
    - GPU-driven acceleration in a safety critical environment (cert included)
    - Partitioning on GPUs, Resource Management (safe, convenient, certifiable)
    - Interference management on GPU, scheduling - clock speed modification?
    - Energy management on GPUs (probably including thermal, cooling?)
    - WCET estimation / guarantees on GPU, different jobs of different levels of criticality
    - Re-configuration of priorities to achieve timing guarantees / deadlines to control deadline misses dynamically
      - Note Ivan: cFS would allow to measure / move / change application priorities and similar parameters
      - Space: Related to battery usage / mission needs
    - Compression on GPUs - pre-processing of information before sending to ground / telemetry
    - (To be considered: GPUs are likely always in relation to CPUs as master controller)

  - Michael Monaghan is discussing additional NASA collaboration on this (contacts/interest pending)

- Thesis proposals and timeline (carried from 20260619)

- [GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)
  - Action: testing of the Nix instructions after the recent PR that updated the build workflow (i.e. does it build and do the docs match the changes)

- Revisit parking lot items

- Blog post status - (Weber) still pending

- ACTION: Weber - Send out a doodle poll for further conversation on mixed criticality and DO-178 topics (post workshop and seminar)
  - Will try <https://terminplaner6.dfn.de/en> instead of doodle

---

## 20260619

**Attendance**

- Matt Weber (The Boeing Company)
- Martin Halle (Hamburg University of Technology, TUHH)
- Brian Wood (The Boeing Company)
- Ivan Perez (KBR @ NASA)
- Ivan Rodriguez (Coros Space)
- Wanja Zaeske - DLR
- Rob Woolley - Wind River
- Leonidas Kosmidis - Barcelona Supercomputing Center

**Discussion topics**

- Thesis proposals and timeline discussion (carried from 20260612)

- Embedded cFS demo - Migrate to SGL and document (carried from 20260612)
  - Yocto "scarthgap"
  - Could branch off meta-sgl `main` and evolve the concept before pulling into official??
    - Initially work this dev in this call and find points to tie into SGL when we can (plus through the PRs and mailing list discussion)
    - BSP - (default support in SGL) - would someone like to add this?
      - Which meta to start from? <https://layers.openembedded.org/layerindex/branch/master/machines/?q=beaglebone&search=1>
      - ACTION: Pawel checking into it
    - cFS - recipe addition to SGL
      - requires a profile / options approach
    - Phase 1
      - Demo - create recipe so demo is built and included in target images
        - Docs and user experience could build on this so they pull images and go
      - Target BB Black and QEMU(generic)
      - Stretch goal - [QEMU (BB Black)](https://github.com/marwan475/Qemu-Beagle)
      - Could look at ptest (headless testing of the demo) of cFS using this
    - Phase 2
      - Support a build flow outside of the Yocto build
      - Users can build a cFS application
      - Docs around composing this into a rootfs to run the demo
      - Alternate approaches (through SGL docs but not folded into SGL material), e.g. Nix, Buildroot
    - Phase 3
      - Build on prior work and start look at the minimizing an other aspects of the demo
      - Align to [profiles](https://github.com/elisa-tech/meta-sgl/issues/53)
  - Docs - try to add under <https://sgl.elisa.tech/what-is-sgl.html>
  - Hardware
    - Ramon mentioned SGL has plans for a hardware farm
    - QEMU AARCH64 virt target
      - QEMU ARM Versatile/vexpress virt target (if we use the BeagleboneBlack)
    - [TI Beaglebone Black ARMv7](https://www.beagleboard.org/boards/beaglebone-black) (accessible as a start) - Would be a new image target to SGL (SGL is RISC-V focused today)
      - Ideally images still boot in QEMU as well
      - 32bit so maybe we look for targets 64bit as well?
    - ? Xilinx Ultrascale+ - boot complication may not be worth starting with this (advoid multistage boot to start)
    - RPI (less ideal to start with)
      - Falls into the less standard boot flow
      - Ethernet is via USB, ideally we have a direct attached GPIO and Ethernet to start
      - Determinisum will need tuning
    - x86_64 PC?
      - Would need to define tuning, bound power/clk dyn configurations
      - Find a. [embedded flavor](https://www.advantech.com/en-us/products/pc-104-cpu-boards-i-o-modules/sub_1-2jkltu)
        - [Further board options](https://www.advantech.com/en-us/products/embedded-single-board-computers/sub_c427052f-f55f-4d47-9a84-3a11ed5295df)
    - Nvidia
      - <https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/nano-super-developer-kit/>
      - <https://developer.nvidia.com/embedded/jetson-nano>
      - The Jetson Nano (2019) and Jetson Orin Nano (2023) are NVIDIA's entry-level edge AI platforms, but they target very different performance needs and lifecycles.
      - Would need to evaluate what is supported and what kernels/revs things are on
      - May have out of tree code that would add Xen/Linux support
    - [Ardunio Uno Q](https://docs.arduino.cc/hardware/uno-q/)
      - 64bit, has interfaces, recent silicon - "Quad-core Arm® Cortex®-A53 @ 2.0 GHz"
    - [Ardunio Nano](https://store-usa.arduino.cc/products/arduino-nano-33-iot)
      - Could be a mmu-less retarget
      - Might not be used / adopted to relate to SGL audience as initial target
      - There are TSN enabled Nano, for time-sync communication between devices
    - Microchip HPSC (Assuming this target support will come through future SGL efforts)

- System simulation - <https://pterolabs.ai/>

- Blog post status - (Weber) review post and follow up with Marketing (STILL pending...)

[GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Revisit parking lot items

- ACTION: Weber - Send out a doodle poll for further conversation on mixed criticaily and DO-178 topics (post workshop and seminar)

---

## 20260612

**Attendance**

- Matt Weber (The Boeing Company)
- Martin Halle (Hamburg University of Technology, TUHH)
- Brian Wood (The Boeing Company)
- Ivan Perez (KBR @ NASA)
- Ivan Rodriguez (Coros Space)

**Discussion topics**

ACTION: Embedded cFS demo - Migrate to SGL and then document

- Rob mentioned in AeroWG call that SGL is starting cFS recipe work soon
- [Vote on these ideas by clicking the up arrow to the left of the idea](https://github.com/elisa-tech/wg-aerospace/discussions?discussions_q=is%3Aopen+label%3Ademo+)
  - Reflection on engagement and votes
    - Think about smaller updates
    - Short content that drives brief engagement
    - Review the barrier to entry and our audience....
    - Can marketing help with pictures and diagrams?
      - Idea to improve image quality (e.g. of demos) to attract more people visually
        - Tried: [this AI tool](https://canvus.ai/tools/sketch-to-image)
        - ...but it does not generate great images out of sketches.
  - The focus on SGL demo of the cFS would give a student and other company stakeholders builds to extend and target to hardware (<https://github.com/elisa-tech/meta-sgl/tree/main>)
    - Thesis ideas around driving this work
      - Minimal kernel iterating on impacts of configuration change plus retargeting to SGL for re-evaluation
        - Using ideas we captured about aspects of [Min Kernel plan](https://github.com/elisa-tech/wg-aerospace/issues/168)
      - Bring it to life on hardware (RPi, should be cheap/available) and "measure" performance, in comparison to an alternative
        - SGL would have interest in this as well (they have some HW target ideas too)
        - NVIDIA modules or some hardened hardware already evaluated for radiation use? LX2160?
      - Minimal vs normal distro kernels impacts when faults are injected (targeted to some hardware)
        - SGL would have interest as well, they have talked about redundancy/fault injection testing
      - ACTION: Next time talk about how to make proposals and timeline
    - ACTION: Email Ramon about discussing in next SGL call 1) SGL hardware targets, 2) Talk through SGL cFS demo and what build it would start from.

- ACTION: (Weber) review blog post and follow up with Marketing email to work on posting
  - No update but they were supporting the workshop this week. Expecting details next week.

Next time revisit parking lot items as well

---

## 20260605

**Attendance**

- Martin Halle (Hamburg University of Technology, TUHH)
- Pawel Wodnicki (32bitmicro)
- Ivan Perez (KBR @ NASA)
- Leonidas Kosmidis (BSC)
- Brian Wood (The Boeing Company)
- Ivan Rodriguez (Coros Space)
- Matt Weber (The Boeing Company)

**Discussion topics**

- **ACTION:** (Weber) review post and follow up with Marketing email to work on posting

- ELISA blog post - what do we want to do after the first one?
  - What content, what doc work do we need to finish?
    - [Example: Clean up docs/links we point at for demo](https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/Readme.md#getting-started)
  - Audience: Students (Martin: Try to have students review our video/post before published)
  - Sharing future concepts / blog post ideas (builds on current demos)
    - Nix seminar showing applicability to safety systems and how it's used to build the cFS Lights demo (June 2026)
      - Could do a post later this summer for this
    - Copilot cFS approach for development of applications on a Linux system - Is this on top of a SGL stack/build? (See if we can ask Rob next time)
    - Nix analysis (measurable aspects) of how configuration dependencies impact the Linux kernel
      - Playground to test different configurations - boot time, size, reliability, recoverability
      - Do with Lights example
      - Observe the footprint of python use and how lang/API use in userspace propagates to build time, img size, complexity and scheduling? (python garbage collection, etc)
    - Some concept of how systems or partitions communicate with each other (looking at aspects of how you'd design and constrain it?)
      - How deep do we go with a complex system or do we keep concepts more system level?
    - Copilot monitoring of Lights process(s) execution w/ RT priority
      - Show scheduling is enforced
      - Have a non-RT process causes an intentional OOM event (could be tmpfs overrun)
      - Convert demo code away from python to C
    - Linux Kernel eBPF Copilot monitors
    - WCET with eBPF: BPF-Prime <https://drive.google.com/file/d/1pC442s_kTjPOh7SsPzbpZ4zhxManvTtl/view> from FSW 2026, suggestion to use eBPF for critical/real-time scenarios. <https://github.com/fprime-bpf>
    - Interpreter languages and impacts to embedded products (blog post?) , mem / scheduling / fault approach / size / ...
    - WASM for embedded and safety - similar impact list for the system with this approach
      - How would we run our demo in this env? (which parts would be use it for and how does comms work?)
    - Same is likely true for other languages like RUST
  - What environments are we looking to do these concepts on top of?
    - Basic native demo on container env (current blog post)
      - Embedded (Keep for a cross-build test case of native example and not demo use)
        - Buildroot-based Linux Kernel and busybox env
    - **ACTION:** Embedded cFS demo - Migrate to SGL and then document for usability
    - Nix builds
      - Embedded build for testing kernel configurations
      - Embedded cFS light demo
    - SGL cFS build w/ Yocto
      - Uses cFS layer
      - **ACTION:** Port over our embedded cFS demo
  - [Vote on these ideas by clicking the up arrow to the left of the idea](https://github.com/elisa-tech/wg-aerospace/discussions?discussions_q=is%3Aopen+label%3Ademo+)

[GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- None to address in this call

**Next time** - What's missing for documentation of demos and needed actions?

## 20260529

**Attendance**

- Martin Halle (Hamburg University of Technology, TUHH)
- Pawel Wodnicki (32bitmicro)
- Ivan Perez (KBR @ NASA)
- Brian Wood (The Boeing Company)
- Ivan Rodriguez (Coros Space)

**Discussion topics**

- Addressing demo videos
  - Watching video as a group. Decision: Fine to be released
  - Prepared appendix material (will be sent via email)
  - Open topics:
    - Final compilation and upload of the video/content (Min?)
    - Do we need a front-page (looks like this from the video series) - template to be used?
    - Transition to Matt to have a look

[GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- None addressed in this call

## 20260522

**Attendance**

- Martin Halle (Hamburg University of Technology, TUHH)
- Wanja Zaeske (DLR)
- Pawel Wodnicki (32bitmicro)
- Ivan Perez (KBR @ NASA)
- Brian Wood (The Boeing Company)
- Shefali Sharma
- Leonidas Kosmidis (Barcelona Supercomputing Center)

**Discussion topics**

- Addressing demo videos: Min and Maemalynn Meanor <maemalynn@linuxfoundation.org> asked about based on the annual update material.
  _"During your update last week, you mentioned the cabin lights demo. We were wondering if you'd be interested in sharing more
  details about it in a blog and the collaboration under the ELISA Project. We'd love to publish more details in the next few
  weeks - we can even embed your video in it."_
  - Prepared and did the demo and recorded it to the cloud (short snippet for trial beforehand)
  - Demo used: Starting with the Basic Demo
  - We did not find out how to access/download the video which is supposed to be recorded in the cloud
  - Action: Ask Min and review next week
  - From the audience it seems to be feasible well done
  - ToDo: Description of the video should link the two pages shown in the browser

[GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- [integrate cfs into AvioNix NixOS config and Debugging steps](https://github.com/elisa-tech/wg-aerospace/pull/190) discussed and merged

## 20260515

**Attendance**

- Matt Weber (The Boeing Company)
- Martin Halle (Hamburg University of Technology, TUHH)
- Wanja Zaeske (DLR)
- Pawel Wodnicki (32bitmicro)
- Ivan Perez (KBR @ NASA)
- Benjamin Pellieux
- Brian Wood (The Boeing Company)

**Discussion topics**

[GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- [cfs demo doc](https://github.com/elisa-tech/wg-aerospace/pull/134) updates the cFS build instructions
  - TODO the Cabin Lights embedded demo instructions need created
  - Then a Cabin lights version of the instructions that pulls the build-cfs.md instructions together with running the lights demo, e,g. [embedded demo](https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/Readme.md).
  - References:
    - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/docs/Build-cFS.md>
    - <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/use-cases/use-case-cabin-lights-cfs.md>
  - ACTIONs:
    - Container is fixed in - <https://github.com/elisa-tech/wg-aerospace/pull/188> and updates to instructions commented on <https://github.com/elisa-tech/wg-aerospace/pull/134>
    - Make embedded demo instructions
    - Make embedded demo plus cFS cabin lights instructions
      - Update steps to patch
      - Add command sequence to generate the apps
      - Copy apps so they get into the emulation rootfs
      - Update the docs for the embedded demo so it show cases the cFS apps deployment of the cabin lights demo
      - Do the demo and fix any docs
      - We need to see if we point the user to follow the build cfs script or do we clean that up so it is user friendly in the [embedded demo page](https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/Readme.md)?

(From last call)Wanja brought a topic on systemd startup issues with cfs

- The group did live debug and found kernel dependencies at fault.

**Possible topics?**

- Nix - Who to use beyond the practice captured so far for, e.g. bringing an application to the environment. (Wanja and Martin discussion)
  - build flow plus possibly targeting hardware

[Minimal Kernel Plan](https://github.com/elisa-tech/wg-aerospace/pull/179) [[Issue Link]](https://github.com/elisa-tech/wg-aerospace/issues/168)

[Mixed Criticality Material](https://github.com/elisa-tech/wg-aerospace/pull/177)

SystemsWG copilot monitoring Linux - ACTION: Ivan is preparing example (2wks?)

SGL roadmap alignment (from Apr SGL call discussion)

- Using a cfs image in a AeroWG demo
  - Mostly a vanilla OE, so customization approach is a ?
  - We could PR an application via a doc/manual based demo
    - This would drive items to remove from the SGL build
    - Doesn't change the SGL build initially, just shows use
    - We could pull our cFS+sample app directly over (QEMU ARM64) and tailor docs
    - Future: Target hardware or QEMU RISC-V?
- visibility to minimal kernel work
- add a mixed functionality/criticality example for space (like SoDev) to the Xen workshop talk

---

## 20260508

**Attendance**

- Matt Weber (The Boeing Company)
- Martin Halle (Hamburg University of Technology, TUHH)
- Ivan Perez (KBR @ NASA)
- Pawel Wodnicki (32bitmicro)
- Daniel Riechers (Collins Aerospace)
- Salim Jalaleddine (Boeing)
- Rob Woolley (Wind River Systems, Inc)
- Wanja Zaeske (DLR)
- Brian Wood (The Boeing Company)

**Discussion topics**

[GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- Ivan looking at the [cfs demo doc](https://github.com/elisa-tech/wg-aerospace/pull/134) as the embedded demo PR that pulls the build-cfs.md instructions together with running the lights demo, e,g. [embedded demo](https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/Readme.md) would allow you to run the cfs based lights demo.
  - Goal: Reproduce the steps, enhance (link) documentation so each step is properly documented
  - Pawel tried the build cfs directions from last time, debugged with Ivan and Salim to get the list of actions below.
  - Weber mentioned that we kept the changes as a patch so far but we should figure out the right way to store the app / demo material for when it's folded into Nix and SGL like environments as a demonstration.
  - References:
    - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/docs/Build-cFS.md>
    - <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/use-cases/use-case-cabin-lights-cfs.md>
  - ACTIONs:
    - Back the Makefile up to 23de7a8bf7a7452088c4dd1a0bac9de9b4d597c5
      - Drops us to Ubuntu 22 with old working cabal and tools (successfully demoed)
      - ACTION: Weber need to get the U26 build to work and verify the tools are good. Also need to fix the permission issue that was blocking earlier this year.
    - Update steps to patch
    - Add command sequence to generate the apps
    - Copy apps so they get into the emulation rootfs
    - Update the docs for the embedded demo so it show cases the cFS apps deployment of the cabin lights demo
    - Jump version of ogma, cabal based on needed updates - <https://gitlab.com/elisa-tech/aero-wg/aero-wg-ci/-/jobs/14091079727>
    - Regenerate any content because of the new tools
    - Do the demo and fix any docs
    - We need to see if we point the user to follow the build cfs script or do we clean that up so it is user friendly in the [embedded demo page](https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/Readme.md)?

- [Add nix-based kernel config documentation](https://github.com/elisa-tech/wg-aerospace/pull/176)
  - Rework lint/signoff after call to merge for contributions
  - ACTION: Weber - Fork force pushing doesn't work - start debug with LXF team
    - e.g., `git remote add martin git://github.com/martin/myfork`
    - `git push -f -u martin ab12kdl:pr-branch`
    - <https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/committing-changes-to-a-pull-request-branch-created-from-a-fork>
    - Weber tried the fork force push from the discussion last time and still got a permission denied and Martin checked on his end that the checkbox was set.
    - Weber sent a note to LXF support to see if they know why the permission error
  - Live debug with Martin to try and run the formatter

Wanja brought a topic on systemd startup issues with cfs

```text
May 08 14:19:03 nixos systemd[1]: Started elisa-demo-cfs.service.
May 08 14:19:04 nixos core-cpu1[283]: CFE_PSP: Default Reset Type = PO
May 08 14:19:04 nixos core-cpu1[283]: CFE_PSP: Default Reset SubType = 1
May 08 14:19:04 nixos core-cpu1[283]: CFE_PSP: Default CPU ID = 1
May 08 14:19:04 nixos core-cpu1[283]: CFE_PSP: Default Spacecraft ID = 42
May 08 14:19:04 nixos core-cpu1[283]: CFE_PSP: Default CPU Name: cpu1
May 08 14:19:04 nixos core-cpu1[283]: CFE_PSP: Starting the cFE with a POWER ON reset.
May 08 14:19:04 nixos systemd[1]: elisa-demo-cfs.service: Main process exited, code=exited, status=255/EXCEPTION
May 08 14:19:04 nixos systemd[1]: elisa-demo-cfs.service: Failed with result 'exit-code'.
```

- Did some live Ivan/Wanja working to recreate
- `nix run .\#nixosConfigurations.elisa-demo-cfs.config.system.build.standaloneRamdiskVm`
- `systemctl status elisa-demo-cfs`
- ACTION: Ivan investigating

**Possible topics?**

- Nix - Who to use beyond the practice captured so far for, e.g. bringing an application to the environment. (Wanja and Martin discussion)
  - build flow plus possibly targeting hardware

SystemsWG copilot monitoring Linux - ACTION: Ivan is preparing example (2wks?)

SGL roadmap alignment (from Apr SGL call discussion)

- Using a cfs image in a AeroWG demo
  - Mostly a vanilla OE, so customization approach is a ?
  - We could PR an application via a doc/manual based demo
    - This would drive items to remove from the SGL build
    - Doesn't change the SGL build initially, just shows use
    - We could pull our cFS+sample app directly over (QEMU ARM64) and tailor docs
    - Future: Target hardware or QEMU RISC-V?
- visibility to minimal kernel work
- add a mixed functionality/criticality example for space (like SoDev) to the Xen workshop talk

[GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- [Minimal Kernel Plan](https://github.com/elisa-tech/wg-aerospace/pull/179) [[Issue Link]](https://github.com/elisa-tech/wg-aerospace/issues/168)
  - **ACTION: Weber to update the ticket and breakout into sub tickets. Also clarified the scope at this point to workflow capture for feedback.**
- [Mixed Criticality Material](https://github.com/elisa-tech/wg-aerospace/pull/177) supporting:

---

## 20260501

**Attendance**

- Matt Weber (The Boeing Company)
- Martin Halle (Hamburg University of Technology, TUHH)
- Ivan Perez (KBR @ NASA)
- Arthur Melo Cruz (Mathworks)
- Rob Woolley (Wind River Systems, Inc)
- Pawel Wodnicki (32bitmicro)
- Brian Wood (The Boeing Company)

**Discussion topics**

- Nix - Who to use beyond the practice captured so far for, e.g. bringing an application to the environment. (Wanja and Martin discussion)
  - build flow plus possibly targeting hardware

[GitHub PRs](https://github.com/elisa-tech/wg-aerospace/pulls)

- ACTION: Weber - Fork force pushing doesn't work - start debug with LXF team
  - e.g., `git remote add martin git://github.com/martin/myfork`
  - `git push -f -u martin ab12kdl:pr-branch`
  - <https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/committing-changes-to-a-pull-request-branch-created-from-a-fork>

- [Add nix-based kernel config documentation](https://github.com/elisa-tech/wg-aerospace/pull/174)
  - Rework lint/signoff after call to merge for contributions
  - ACTION: ? some progress since last week
- Ivan looking at the [cfs demo doc](https://github.com/elisa-tech/wg-aerospace/pull/134) as the embedded demo PR that pulls the build-cfs.md instructions together with running the lights demo, e,g. [embedded demo](https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/Readme.md) would allow you to run the cfs based lights demo.
  - ACTIONs:
  - Pinged Salim on the PR for any existing docs and to redo the demo
  - @martin and other: Reproduce the steps, enhance (link) documentation so each step is properly documented
  - References:
    - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/docs/Build-cFS.md>
    - <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/use-cases/use-case-cabin-lights-cfs.md>
- [Minimal Kernel Plan](https://github.com/elisa-tech/wg-aerospace/pull/179) [[Issue Link]](https://github.com/elisa-tech/wg-aerospace/issues/168)
  - **ACTION: Weber to update the ticket and breakout into sub tickets. Also clarified the scope at this point to workflow capture for feedback.**
- [Mixed Criticality Material](https://github.com/elisa-tech/wg-aerospace/pull/177) supporting:
  - May 13th virtual seminar - <https://elisa.tech/event/elisa-seminar-functional-safety-with-xen-zephyr-and-linux-for-avionics-automotive-and-industrial/>
  - London (virtual) workshop - <https://elisa.tech/event/elisa-workshop-london-2026/> (advanced topics beyond the seminar talk)

SystemsWG copilot monitoring Linux - ACTION: Ivan is preparing example (2wks?)

**Presentations**

QEMU (Future call - Leonidas) - May 8th (starting in Use case call)

- Once this is firm, ACTION: (Weber) Invite others from SGL and AeroWG

**Possible topics?**

SGL roadmap alignment (from Apr SGL call discussion)

- Using a cfs image in a AeroWG demo
  - Mostly a vanilla OE, so customization approach is a ?
  - We could PR an application via a doc/manual based demo
    - This would drive items to remove from the SGL build
    - Doesn't change the SGL build initially, just shows use
    - We could pull our cFS+sample app directly over (QEMU ARM64) and tailor docs
    - Future: Target hardware or QEMU RISC-V?
- visibility to minimal kernel work
- add a mixed functionality/criticality example for space (like SoDev) to the Xen workshop talk

---

## 20260424

**Attendance**

- Matt Weber (The Boeing Company)
- Brian Wood (The Boeing Company)
- Ivan Perez (KBR @ NASA)
- Rob Woolley (Wind River Systems, Inc)
- Benjamin Pellieux (Coros Space)
- Ivan Rodriguez (Coros Space)
- Wanja Zaeske (German Aerospace Center, DLR)

**Discussion topics**

Paper

- 4/23 call on survey to determine if DASC deadline is still possible
- Plan to continue work but withdraw from the event at this point
  - Looking at minimal scope/content to get to a complete draft
  - Do we change the target event / audience
  - Is there another paper that would make sense to do in parallel (gives a place to move content and advance a focused paper where people might have more interest)
- Do we do a tracking outside of overleaf? Could use a discussion thread outside of that environment. example - <https://github.com/elisa-tech/wg-aerospace/discussions/94>
- ACTION: Need help with finding people with examples that can be cited

GitHub PRs - <https://github.com/elisa-tech/wg-aerospace/pulls>

- Add nix-based kernel config documentation - <https://github.com/elisa-tech/wg-aerospace/pull/174>
  - Rework lint/signoff after call to merge for contributions
  - ACTION: weber to work with Martin offline
- Ivan looking at the [cfs demo doc](https://github.com/elisa-tech/wg-aerospace/pull/134) as the embedded demo PR that pulls the build-cfs.md instructions together with running the lights demo, e,g. embedded demo <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/Readme.md> would allow you to run the cfs based lights demo. ACTION: @martin did you have a start on this doc?

HPSC QEMU status - Weber ping'd the SGL email thread

SystemsWG copilot monitoring Linux - ACTION: Ivan is preparing example (2wks?)

Mixed criticality with xen

- May 13th virtual seminar - <https://elisa.tech/event/elisa-seminar-functional-safety-with-xen-zephyr-and-linux-for-avionics-automotive-and-industrial/>
- London (virtual) workshop - <https://elisa.tech/event/elisa-workshop-london-2026/> (advanced topics beyond the seminar talk)
- Ongoing working sessions (See mailing list for invite)

Nix presentation - June 23

- Erin provides an introduction to Nix (concept, principals, 30,000 feet view on the implementation), I surely can jump in and demo how this works for the WG-Aerospace use-case.
- Topics of interest that I would like to get into: (Wanja)
  - Building a package
  - Building a kernel
  - Estimating SLoC via elf-to-sloc
  - Changing the kernel config
  - Rebuilding, gauging impact to SLoC
  - Configuring a whole userspace via NixOS
  - Building
  - Running & debugging the kernel via GDB
  - Cross compiling (x86 to aarch64)

Continue minimal kernel discussion - <https://github.com/elisa-tech/wg-aerospace/issues/168>

- Refined steps in the ticket

**Possible topics? (didn't cover these)**

Presentations

- QEMU (Future call - Leonidas) - May 8th (starting in Use case call)
  - Once this is firm, ACTION: (Weber) Invite others from SGL and AeroWG

SGL roadmap alignment (from Apr SGL call discussion)

- Using a cfs image in a AeroWG demo
  - Mostly a vanilla OE, so customization approach is a ?
  - We could PR an application via a doc/manual based demo
    - This would drive items to remove from the SGL build
    - Doesn't change the SGL build initially, just shows use
    - We could pull our cFS+sample app directly over (QEMU ARM64) and tailor docs
    - Future: Target hardware or QEMU RISC-V?
- visibility to minimal kernel work
- add a mixed functionality/criticality example for space (like SoDev) to the Xen workshop talk

---

## 20260417

**Attendance**

- Matt Weber (The Boeing Company)
- Brian Wood (The Boeing Company)
- Martin Halle (Hamburg University of Technology, TUHH)
- Daniel Riechers (Collins Aerospace)
- Ivan Perez (KBR @ NASA)
- Pawel Wodnicki (32bitmicro)
- Rob Woolley (Wind River Systems, Inc)
- Benjamin Pellieux (Coros Space)

**Discussion topics**

The draft schedule for the ELISA Workshop in London (June 9-11), co-hosted by Canonical, is now available: <https://elisa.tech/event/elisa-workshop-london-2026/> . You can start to register for virtual and in-person.

GitHub PRs - <https://github.com/elisa-tech/wg-aerospace/pulls>

- (merged) package cFS demo app in Nix - <https://github.com/elisa-tech/wg-aerospace/pull/164>
  - Ivan and Wanja worked through a file UTF encoding issue [(upstream Ogma fix pending)](https://github.com/nasa/ogma/issues/390)
- Add nix-based kernel config documentation - <https://github.com/elisa-tech/wg-aerospace/pull/174>
  - Rework lint/signoff after call to merge for contributions

New members - Welcome!

- Discussed scope of main call (req/concept definition) / wkly (taking the concept to a tangible demo or ref system)
- Discussed new member topics - university outreach
  - example project - <https://git.ece.iastate.edu/sddec21-02>
  - could stitch together an existing demo, our docs/practice as a basis to then have a university project focused on a new scenario (example measurement approach, kernel minimalization, or some analysis concepts).
  - Martin mentioned a thesis opportunity

Next paper meeting is Apr 23rd - Martin will be out, still continue to assemble material (Martin is sending a summary pre-call)

SGL roadmap alignment (from Apr SGL call discussion)

- Using a cfs image in a AeroWG demo
  - Mostly a vanilla OE, so customization approach is a ?
  - We could PR an application via a doc/manual based demo
    - This would drive items to remove from the SGL build
    - Doesn't change the SGL build initially, just shows use
    - We could pull our cFS+sample app directly over (QEMU ARM64) and tailor docs
    - Future: Target hardware or QEMU RISC-V?
- visibility to minimal kernel work
- add a mixed functionality/criticality example for space (like SoDev) to the Xen workshop talk

**Possible topics? (did not discuss these)**

Continue minimal kernel discussion - <https://github.com/elisa-tech/wg-aerospace/issues/168>

- ACTION: Open call for help on refining the existing config research found in the ticket 168 links to

Refs from last time

- Kernel config parser - <https://git.afnix.fr/rokc/rokc>
- NIX example of expressing configuration
  - <https://github.com/elisa-tech/wg-aerospace/blob/c66da7a41bea478b34aef96db5a34d3e40b8381a/demos/AvioNix-demo/pkgs/minimal-linux-kernel.nix#L77-L196>
  - `nix build .\#minimal-linux-kernel.configfile`

- System call / application dependency tracing refs
  - Official doc - <https://docs.kernel.org/admin-guide/workload-tracing.html>
  - <https://elisa.tech/blog/2022/02/02/discovery-linux-kernel-subsystems-used-by-openaps/>
  - <https://github.com/elisa-tech/ELISA-White-Papers/blob/master/Processes/Discovering_Linux_kernel_subsystems_used_by_a_workload.md>

Presentations

- QEMU (Future call - Leonidas) - May 8th (starting in Use case call)
  - Once this is firm, ACTION: (Weber) Invite others from SGL and AeroWG

- Nix
  - TSC discussed it would be a great idea to have a seminar on Nix with the Avionics demonstration as part of it. Dates proposed
    - Tues, May 5th at 9am Central
    - Wed, May 6th at 9am Central
    - Wed, May 13th at 9am Central
  - ACTION: (Weber) following up with Wanja and Erin

- Xen seminar
  - ACTION: Weber and AMD setting something up in May before the June workshop

---

## 20260410

**Attendance**

- Matt Weber (Boeing)
- Brian Wood (Boeing)
- Martin Halle (TUHH)
- Ivan Perez (KBR @ NASA ARC)
- Leonidas Kosmidis (Barcelona Supercomputing Center)
- Ivan Rodriguez (Coros Space)
- Rob Woolley (Wind River Ssytems, Inc.)

**Discussion topics**

GitHub PRs - <https://github.com/elisa-tech/wg-aerospace/pulls>

- (will merge) docs: Basic demo update (from 3 to 4 Tmux panes) - <https://github.com/elisa-tech/wg-aerospace/pull/171>
- (will merge) docs: Update Dockerfile reference in EnvSetup.md - <https://github.com/elisa-tech/wg-aerospace/pull/170>
- package cFS demo app in Nix - <https://github.com/elisa-tech/wg-aerospace/pull/164>

DASC - Wanja proposed a Nix overview talk

- Weber mentioned as part of the Nix overview in ELISA we could get OK on material reuse/mention for DASC talk

VMA / page discussion (radiation observations and complexity of behavior)

- VMA work
  - <https://github.com/elisa-tech/wg-lfscs>
  - <https://directory.elisa.tech/annual-update/2026-02/Linux_Features_WG_Updates_2026.pdf>
- Here's the Nvidia talk on Linux memory safe allocation - <https://www.phoronix.com/news/NVIDIA-ASIL-B-Linux-Kernel>

Discussed how to look at minimal kernel work - <https://github.com/elisa-tech/wg-aerospace/issues/168>

- ACTION: Martin is going to look at doc how to change a kernel with Nix
- ACTION: Open call for help on refining the existing config research found in the ticket 168 links to

Kernel config parser - <https://git.afnix.fr/rokc/rokc>

NIX example of expressing configuration

- <https://github.com/elisa-tech/wg-aerospace/blob/c66da7a41bea478b34aef96db5a34d3e40b8381a/demos/AvioNix-demo/pkgs/minimal-linux-kernel.nix#L77-L196>
  <https://git.afnix.fr/rokc/rokc>
- `nix build .\#minimal-linux-kernel.configfile`

System call / application dependency tracing refs

- Official doc - <https://docs.kernel.org/admin-guide/workload-tracing.html>
- <https://elisa.tech/blog/2022/02/02/discovery-linux-kernel-subsystems-used-by-openaps/>

---

## 20260403

**Attendance**

- Matt Weber (Boeing)
- Brian Wood (Boeing)
- Benjamin Pellieux (Coros Space)
- Ivan Perez (KBR @ NASA ARC)
- Leonidas Kosmidis (Barcelona Supercomputing Center)

**Discussion topics**

Presentation on QEMU (Future call - Leonidas)

- May 8th (starting in Use case call) - ACTION: Invite others from SGL and AeroWG

Presentation on Nix

- TSC discussed it would be a great idea to have a seminar on Nix with the Avionics demonstration as part of it. Dates proposed
  - Tues, May 5th at 9am Central
  - Wed, May 6th at 9am Central
  - Wed, May 13th at 9am Central

QEMU fault injection framework - <https://lists.elisa.tech/g/aerospace/topic/qemu_fault_injection/118597179>

Brainstorming on how to look at minimal kernel work - <https://github.com/elisa-tech/wg-aerospace/issues/168>

- ACTION: Matt folded the discussion into a planning ticket for comments

---

## 20260327

**Attendance**

- Matt Weber (Boeing)
- Ivan Perez (KBR @ NASA ARC)
- Brian Wood (Boeing)
- Leonidas Kosmidis (Barcelona Supercomputing Center)
- Naga (Timesys / Lynx)
- Ivan Rodriguez (Coros Space)
- Rob Woolley (Wind Rvier Systems, Inc)

**Discussion topics**

Presentation on Nix - Matt mentioned there is email traffic to do as a ELISA seminar

Minimal kernel work - <https://github.com/elisa-tech/wg-aerospace/issues/139>

- (Ivan) What state is this in? Where would we start?
- (Rob) Should decide the use case we're going to hit with it
  - Confirm what part of what we already defined as a case to scope it?
  - What processor arch? (microcontroller or processor?)
  - Define the limitations we assume which could frame the use case as we have noted capability but not
    - Do we model after a profile to get limitations and apply against the basic use case demo? <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/product-profiles.md>
- Monitor around a behavior (maybe build on formal proof of scheduler or memory allocator bounding)
  - What about integrating with ftrace to have copilot monitoring trace?
- Real time topics / proofs might be something to ask other ELISA groups for interest on building cross group
  - ACTION: Matt invite features WG group leads to discuss monitoring kernel (Ivan making example for discussion - 4/24 call???)
  - <https://lists.elisa.tech/g/linux-features/topic/monitoring_and_measuring/118537431>
  - <https://fosdem.org/2026/schedule/event/A9QEXB-externally-verifying-linux-scheduling/>
  - <https://flint.cs.yale.edu/certikos/publications/cav19.pdf>
  - <https://docs.kernel.org/trace/rv/monitor_synthesis.html>
  -
- Use case development and requirements
  - Take a cabin profile example, adjust cabin light use case to use (rehost)
    - How do we doc the changes? [Yocto has an example methodology](https://docs.yoctoproject.org/kernel-dev/advanced.html#scc-description-file-reference)
  - Draw up use case and profile
  - ACTIONS: Next time figure out prior research around Min kernel approach and prior research? <https://lists.elisa.tech/g/linux-features/topic/state_of_the_minimal_kernel/118537049>
  - ACTION: Matt asked Linux features group and ELISA leads --> The AeroWG use case call discussed where we should start when reviewing the current state of minimizing the Linux
    kernel. Who would be best to invite to our Friday calls to refresh the team on where to contribute/start on this topic? Plus, how does this work between teams?
    E.g. should we get a use case together, minimized config and demo within AeroWG or a combination?
  - ACTION: Matt asked --> Kate, with respect to some of the research, a document “Analysis of Linux real time in safety critical systems draft” was mentioned. Was this ever
    published in some form? There are tables in that talking about kernel configuration and detailed aspects of things to disable + why.
- Brainstorming on how to look at minimal kernel work
  - Establish builds (done)
  - Builds can be measured for SLOC and image size (done)
  - Organize the research to inform starting config (started in <https://github.com/elisa-tech/wg-aerospace/issues/139>)
  - Define a product that uses our “cabin light” demo to set the specific constrains on the system - <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/product-profiles.md#software-level-d>
  - If needed, clarify the “cabin lights use case” to operate within product profile - <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/use-cases/use-case-cabin-lights.md>
  - Start Minimal Kernel documentation / requirements (there are a few examples of how this has been done in markdown tables / Yocto SCC)
  - Build Linux Kernel config to match requirements and measure
  - Rehost “cabin light” demo on defined “minimal” Linux Kernel.

Slides from Flight Software Workshop

- <https://drive.google.com/drive/folders/1D3R9HSWGSUVk7yKNpEKenLaNMhtphAbL>

## 20260320 and 20260313

Paper discussions

---

## 20260306

**Attendance**

- Matt Weber (Boeing)
- Leonidas Kosmidis (Barcelona Supercomputing Center)
- Martin Halle (Hamburg University of Technology, TUHH)
- Ivan Perez (KBR @ NASA ARC)
- Ivan Rodriguez (Coros Space)
- Brian Wood (Boeing)
- Wanja Zaeske (German Aerospace Center, DLR)

**Discussion topics**

Merged PRs

- Securing per email from LXF - <https://github.com/elisa-tech/wg-aerospace/pull/155>
  - Fix bug this created with test results - <https://github.com/elisa-tech/wg-aerospace/pull/156>
  - [Security Advisory details](https://github.com/elisa-tech/wg-aerospace/issues/160)
  - Security bump super-linter - <https://github.com/elisa-tech/wg-aerospace/pull/154>
- Lint clean up - <https://github.com/elisa-tech/wg-aerospace/pull/149>
  - Added lint rules to Contributing - <https://github.com/elisa-tech/wg-aerospace/blob/main/Contributing.md#style-guide>
  - Set to fail but excluded a few folders - <https://github.com/elisa-tech/wg-aerospace/blob/main/.github/super-linter.env#L4>

Open PRs - <https://github.com/elisa-tech/wg-aerospace/pulls>

- Wanja - <https://github.com/elisa-tech/wg-aerospace/pull/150>
  - Github CI action caching - rate limited, falls back to full build
  - Background on options - <https://github.com/elisa-tech/wg-aerospace/pull/150#issuecomment-3997840436>
  - ACTION: Option3 - Setting up <https://www.cachix.org/> - Weber has set the token

Ivan

- Lunar missions with Linux and Rust
- ACTION: Checking on getting more information and mission name + kernel config
- <https://erau.edu/eaglecam>

Martin

- still in Nix debug, had to reset env
- live walked through the build and working out gaps in docs plus ARM64 has the host system

**Items we have open but not discussed**

Presentation on QEMU (Future call - Leonidas)

Minimal kernel - <https://github.com/elisa-tech/wg-aerospace/issues/139>

Radiation testing - <https://github.com/elisa-tech/wg-aerospace/issues/151>

Clean up landing page structure - <https://github.com/elisa-tech/wg-aerospace/issues/159>

Further NASA flight support - <https://github.com/elisa-tech/wg-aerospace/issues/158>

Python and Makefile structure - <https://github.com/elisa-tech/wg-aerospace/issues/157>

---

## 20260227

**Attendance**

- Matt Weber (Boeing)
- Leonidas Kosmidis (Barcelona Supercomputing Center)
- Martin Halle (Hamburg University of Technology)
- Ivan Rodriguez (Coros Space)
- Ivan Perez (KBR @ NASA ARC)
- Brian Wood (Boeing)
- Wanja Zaeske

**Discussion topics**

Martin

- Tested Nix instructions - has feedback for Wanja's (merged) PR

AI/ML SGL email

- Minimal requirements? Are they really minimal?
- How would you have a qualified coexist with non (this would 100% that sort of case?)
- ACTION: Matt to respond with points around
  - Invite them to join the next SGL or Aerospace call
  - Mention Minimal features and discuss what the provide builds on it….
  - Where is your interest in participating in helping us define and mature the projects towards your goals?

Radiation testing

- <https://github.com/elisa-tech/wg-aerospace/issues/151>

QEMU based code coverage (Wanja mentioned)

- NQC²: A Non-Intrusive QEMU Code Coverage Plugin - <https://dl.acm.org/doi/10.1145/3642921.3642924>
- Couverture from adacore qemu (Ivan R)

Presentation on QEMU (Future call - Leonidas)

Doc update (Martin)

- Matt added CI check - <https://github.com/elisa-tech/wg-aerospace/blob/main/.github/workflows/register-check.yml>
- (Last call) Ivan had a reference for doc approach / structure
  - <https://github.com/nasa/ogma>
  - <https://github.com/ivanperez-keera/Yampa>
  - <https://github.com/ivanperez-keera/dunai/>
  - <https://github.com/Copilot-Language/copilot/>
  - Our landing pages in specific topics would follow a similar structures (suggested) ACTION: Martin said he'd take a look at example for next time

(Last call) cFS (Ivan)

- topic of platforms to support at TSC this week
- need to get minimal kernel work and minimal dependency pieces aligned with SGL
- could help with getting it to fly and further NASA support
- ACTION: Matt will reach out to Ramon and Rob to see how we best coordinate this as it has been discussed before and building confidence for all stakeholders will only help SGL success and further round out the definition of our industry needs.

(Last call) Discussion on python and Makefile

- organizing of python (follow python practice standard)
- split the Makefile so docker and build are split (layers that streamline but also allow advanced use)
  - allows inclusion of the build in nix and other use
  - allows us to still have a focus on demo
  - update the end user perspective, 1) maybe there are parts they need to focus on 2) or others may want to do part of the concept
  - for the advanced case - update the goals and outline how we handle docs + setup details where we expect "conventions to apply"
  - top level must be simple
    - individual components are made to be accessible
- (Matt) PR for the goal/design update
  - <https://github.com/elisa-tech/wg-aerospace/tree/main/demos>
  - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/Readme.md>

---

## 20260220

**Attendance**

- Matt Weber (Boeing)
- Wanja Zaeske
- Brian Wood (Boeing)
- Martin Halle (Hamburg University of Technology)
- Ivan Rodriguez (Coros Space)
- Leonidas Kosmidis (Barcelona Supercomputing Center)
- Ivan Perez (KBR @ NASA ARC)
- Nagamahesh Gamidi (Timesys / Lynx)

**Discussion topics**

Presentation on QEMU

- Leonidas will try for Feb 27th

Discussion on python and Makefile

- organizing of python (follow python practice standard)
- split the Makefile so docker and build are split (layers that streamline but also allow advanced use)
  - allows inclusion of the build in nix and other use
  - allows us to still have a focus on demo
  - update the end user perspective, 1) maybe there are parts they need to focus on 2) or others may want to do part of the concept
  - for the advanced case - update the goals and outline how we handle docs + setup details where we expect "conventions to apply"
  - top level must be simple
    - individual components are made to be accessible
- (Matt) PR for the goal/design update
  - <https://github.com/elisa-tech/wg-aerospace/tree/main/demos>
  - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/Readme.md>

Doc update (Martin) - <https://github.com/elisa-tech/wg-aerospace/pull/140>

- walked through register approach
- feed back was good
- solves the "where is the info problem" without grepping in a clone'd repo
- plan to merge current work and then we'll iterate on updates
  - ACTION: (weber plans a CI check for md update)
- Ivan had a reference for doc approach / structure
  - <https://github.com/nasa/ogma>
  - <https://github.com/ivanperez-keera/Yampa>
  - <https://github.com/ivanperez-keera/dunai/>
  - <https://github.com/Copilot-Language/copilot/>
  - Our landing pages in specific topics would follow a similar structures (suggested) ACTION: Martin said he'd take a look at example for next time

cFS (Ivan)

- topic of platforms to support at TSC this week
- need to get minimal kernel work and minimal dependency pieces aligned with SGL
- could help with getting it to fly and further NASA support
- ACTION: Matt will reach out to Ramon and Rob to see how we best coordinate this as it has been discussed before and building confidence for all stakeholders will only help SGL success and further round out the definition of our industry needs.

Nix PR - <https://github.com/elisa-tech/wg-aerospace/pull/115>

- `nix flake show` (outlines the system view of what all is assembled with versions)
- Is it worth building our stuff on RISC-v / polarfire for the demo? Could show a bridge to HPSC
  - <https://www.qemu.org/docs/master/system/riscv/microchip-icicle-kit.html>
- ACTION: merge after a couple minor fixes

---

## 20260213

**Attendance**

- Matt Weber (Boeing)
- Leonidas Kosmidis (Barcelona Supercomputing Center)
- Ivan Perez (KBR @ NASA ARC)
- Wanja Zaeske

**Discussion topics**

Testing ARM64 hosts

- [PR that automates host testing](https://github.com/elisa-tech/wg-aerospace/pull/137)
- [PR Docker only installs if not installed](https://github.com/elisa-tech/wg-aerospace/pull/136)
- Docs/tutorial step automation (keep docs relevant by executing the docs) - (Ivan shared a paper was written)
- Ivan R - ACTION Matt to check with him for retest

- Nix PR
  - ACTION: Matt to check his comments
  -

- Minimal kernel demos?
  - Last call
    - How minimal can we get and run parts of what we already did <<- Wanja has interest in this with the Nix work
    - Do we research beyond config?
    - Have a 5.15 now but would a newer be better?
    - Could lead to discussions on assurance of a configuration? (traditional methods / breaking subsets and parts to improve QA towards cert)
      - There are some efforts today upstream? Do those overlap?
    - Nvidia - where does their functional safety work fit? Do we try to fold in?

  - Do we start with minimizing and maintain basic demo?
    - Pick the specific architecture, targeted hardware, targeted IO
    - Find common components / IO?
    - Benefits of Linux: Clear user interface and suite of Drivers
    - Which direction do we start, super limited and work up or tiny down?
    - Where does this fit with ELISA Architecture / Linux Features for Safety WGs?
      - ELISA has a tool for safety config - <https://github.com/elisa-tech/kconfig-safety-check>
      - ACTION: find link to Features work on smaller then Tiny
    - Do we have users, do we run multicore, Ethernet in userspace,
      - Matt offered to share updated super minimal with research material
    - What is this if we minimalize to a point where it really isn't linux?
    - Leonidas will share a paper link to Metasat study on hypervisor+RTEMS for space (went through similar activity of what capability was needed)
      - paper is "Mixed-Criticality Flight Software Integration In a High Performance RISC-V Space Platform", but the proceedings of the SMC-IT 2025 is not yet published in ieeexplore
      - demo in RISC-V summit Europe 2025: <https://www.youtube.com/watch?v=0LleyXCZLjg&list=PL85jopFZCnbNG7C1gljj2JRocxwT3fNux&index=11>
  - Look for a platform (e.g. embedded sensor, something that flys) that others are advancing <-- we could contribute to the kernel side?
    - Is there a demo (at least for visibility) - Need to see how this ties into progress
  - User space items are not considered in the SLOC measurements (just limited by what Kernel can do)
  - Steps
    - Matt/Brian shares config + research on new ticket (minimal config ticket) and tag on Nix PR
      - Would be interested to recount the size of this with Wanja's tooling
    - Nix updated for a minimal config respectively from research or examples shared in minimal config ticket
    - Tailor - Disable multicore? Drivers enabled?
      - Networking - Raw Sockets / UDP (Look a size difference?)
      - Storage - MTD?
    - Nix cross toolchain build the copilot monitor C code (MUSL as libc for higher assurance, lower, GLIBC mostly for userspace compat reasons)
    - Package monitor C code into cpio for emulation
      - Prototype, could run monitor in background and echo strings to files it watches
    - Development
      - Run demo apps outside of emulation and talk to emulation with Raw sockets?
      - A version of the demo apps on target that isn't a interpreter (e.g., python)?

---

## 20260206

**Attendance**

- Matt Weber (Boeing)
- Brian Wood (Boeing)
- Martin Halle (Hamburg University of Technology)
- Ivan Perez (KBR @ NASA ARC)
- Ivan Rodriguez (Coros Space)

**Discussion topics**

Testing ARM64 hosts

- Ivan R tried the Basic demo on ARM64 and ran into a copilot import error
  - ACTION: Matt to open PR to help to drop xfs condition and fix to have the setup script only install docker if not present - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/env/setup-env.sh#L18>
  - ACTION: Ivan R checking on another machine as well. `docker run hello-world` similar error?
    - Looks like a docker.ce vs docker.io issue across ubuntu devices....

```bash
    Detected architecture: aarch64
    docker run --rm -it -e HOST_UID="1000" -e HOST_GID="1000" -v /home/irodrigu/wg-aerospace/demos/copilot/src/monitors/../:/demo registry.gitlab.com/elisa-tech/aero-wg/aero-wg-ci/copilot:2284164686 sh -c 'cat /.VERSION && bash'
    docker: Error response from daemon: failed to set up container networking: failed to create endpoint competent_black on network bridge: Unable to enable DIRECT ACCESS FILTERING - DROP rule:  (iptables failed: iptables --wait -t raw -A PREROUTING -d 172.17.0.2 ! -i docker0 -j DROP: iptables v1.8.7 (legacy): can't initialize iptables table `raw': Table does not exist (do you need to insmod?)
    Perhaps iptables or your kernel needs to be upgraded.
     (exit status 3))
    Run 'docker run --help' for more information
    make: *** [Makefile:68: dev] Error 125
```

Demo ideas

- (Ivan) Demos with FPGA doing monitoring of processor execution? Is this interesting as a demo?
  - primary processor doing work, secondary running monitoring pieces (could be logic, could be RT code)
  - <https://hacarus.com/wp-content/uploads/2021/05/Figure2_EN_Versal_Series_Overview_cropped_ano_%E9%BB%92%E6%9E%A0-1024x535.png>
    - Similar to this with processor doing workflow with firmware doing monitoring / checks on executing code with shared mem
    - There is a systemc TLM from AMD with A and R core ARMs could be used to simulate it - <https://xilinx-wiki.atlassian.net/wiki/spaces/A/pages/862421112/Co-simulation>
  - Martin - valid application within how Aerospace does IO / integrates devices
  - Matt - Suggested SGL topic? Maybe have hardware / others interested to build a scenario?
    - ACTION: Ask Manuel about cFS / copilot
  - Ivan - Intern did some work --> <https://github.com/Copilot-Language/copilot/tree/master/copilot/examples/fpga/HelloWorld>
    - <https://bluespec.com/> - language conversion to verilog (copilot->bluespec->verilog)
    - Thinking a cFS application that interfaces to FPGA

- Minimal kernel demos?
  - How minimal can we get and run parts of what we already did <<- Wanja has interest in this with the Nix work
  - Do we research beyond config?
  - Have a 5.15 now but would a newer be better?
  - Assurance of a configuration? (traditional methods / breaking subsets and parts to improve QA towards cert)
    - There are some efforts today upstream? Do those overlap?
  - Nvidia - where does their functional safety work fit? Do we try to fold in?

- Matt - interest in mixed functions and interference
  - interference study and tools
  - <https://www.manschula.dev/projects/seniord/>
  - <https://github.com/2Manchu/MOAT>

Docs are in progress (Martin)

- Move and clean/clarify material
- Registry/index of content to make it navigatable
- Make it easier for new users to navigate "Start"

- Testing of [WIP: cFS app demonstration](https://github.com/elisa-tech/wg-aerospace/pull/109)
  - Matt stopped and pulled Salim in to add the missing assumptions to docs / steps
  - Martin?
  - Salim?

**Next time**

- QEMU overview / examples (Martin)
  - Leonidas mentioned he could do some overview
  - ACTION: Leonidas, Feb 20th to present on Use case call(this call)
  - **Matt emailed Ramon** about March call to repeat presentation (no response so far)

- Matrix of apps vs env and what we want to show/support? (Martin)
  - How do we best document this with current work?
  - How do we breakout parts to make them usable?

PRs - <https://github.com/elisa-tech/wg-aerospace/pull/>

---

## 20260130

**Attendance**

- Matt Weber (Boeing)
- Brian Wood (Boeing)
- Martin Halle (Hamburg University of Technology)
- Ivan Perez (KBR @ NASA ARC)
- Ivan Rodriguez (Coros Space)
- Leonidas Kosmidis (Barcelona Supercomputing Center)

**Discussion topics**

- Copilot / ogma releases - mostly sequence diagram focused

- Contributing/license PR is merged and rebased [WIP: cFS app demonstration](https://github.com/elisa-tech/wg-aerospace/pull/109)
  - Other PRs are good for rebase
  - Wanja, you've been added to the project so if you want to branch on the project (vs fork) the workflows will run.

- Merged ARM64 Host support after testing with Martin
  - Wanja did you find that example of the binfmt approach for a CI runner build?

- Add notes to Contrib
  - Add a detail about blobs and formats that don't have commenting
  - e.g json? pdfs, etc
  - This command puts CC on the whole cfs folder, however you probably want to run a few commands at different subfolders to get most of the designations correct for Apache/ MIT . then fixup some manually where the files mix with different licenses.
  - docker run --rm --volume $(pwd):/data fsfe/reuse annotate --license CC-BY-SA-4.0 --recursive --fallback-dot-license demos/copilot/src/cfs/
  - docker run --rm --volume $(pwd):/data fsfe/reuse supported-licenses
  - Updates so all license descriptions are in the license folder.
  - docker run --rm --volume $(pwd):/data fsfe/reuse download

- QEMU overview / examples (Martin)
  - Leonidas mentioned he could do some overview
  - ACTION: Leonidas, Feb 20th to present on Use case call(this call)
  - ACTION: Matt mentioned to Ramon about March call to repeat presentation

- Docs ACTION: (Martin)
  - Move and clean/clarify material
  - Registry/index of content to make it navigatable
  - Make it easier for new users to navigate "Start"

- Testing of [WIP: cFS app demonstration](https://github.com/elisa-tech/wg-aerospace/pull/109)
  - Martin and Matt took an action
  - Bug in ubuntu PC 24.04 on setup.sh with needing containerd installed as well. Need to test on 22.04
  - Build-cfs.sh
    - fix step 5 to be clear about `cd /demo`
    - Needs a version reworked for the lights demo w/cfs
  - Spent remaining time walking steps
  - This needs fixed for the new lights demo apps and tables - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/src/cfs/scripts/load_cfs.sh#L27>
    - Something in 28-66 needs rework

**Next time**

- Matrix of apps vs env and what we want to show/support? (Martin)
  - How do we best document this with current work?
  - How do we breakout parts to make them usable?

- Like to go through next step for demos - (Ivan)

PRs - <https://github.com/elisa-tech/wg-aerospace/pull/>

---

## 20260123

**Attendance**

- Matt Weber (Boeing)
- Brian Wood (Boeing)
- Martin Halle (Hamburg University of Technology)
- Ivan Perez (KBR @ NASA ARC)
- Ivan Rodriguez (Coros Space)
- Wanja Zaeske (DLR)
- Leonidas Kosmidis (Barcelona Supercomputing Center)

**Discussion topics**

- License - <https://github.com/elisa-tech/wg-aerospace/pull/121>
  - Matt to rebase - [WIP: cFS app demonstration](https://github.com/elisa-tech/wg-aerospace/pull/109)
  - Work with Wanja after licensing is on main
  - ALL have action to review license PR for agreeing on file licenses

- cFS is working a new release (Ivan)

- Matt shared PR for HOST64 support
  - Wanja has an example of binfmt approach we could look at for the runner
  - [Cross platform tool env](https://github.com/elisa-tech/wg-aerospace/pull/117/files)
  - Matt and Martin testing after call

- FSW March 23-26th - Paper accepted for "Industry Safety Level(s) vs. Aerospace Use Cases"
  - Matt can't, but would others like to present?
    - Ivan offered, Matt will add him to the email thread
    - Will want to collaborate on the demo and the points we want this community to take away
  - Leonidas will be in person

- Annual slides
  - Contributors - 295 commits from 9 difference contributors
    - <https://github.com/elisa-tech/wg-aerospace/graphs/contributors?from=2%2F22%2F2024&to=1%2F17%2F2026>
  - Make a ref system line in 2026
    - target hw and define a use-case / system to work on
      - Example: RPi (easily available) and: <https://www.raspberrypi.com/for-industry/space/>
    - custom kernel and something we can benchmark against
    - hw what is relatable? Nvidia orin (Ivan R)?
    - solid emu target (qemu) that also covers peripherals (Wanja)
      - <https://qemu-project.gitlab.io/qemu/system/target-arm.html>

- <https://riscv-europe.org/summit/2026/> (Contact Leonidas if interested!)
  - RISC-V in space
  - Doesn't require full member (just registration)

**Next call**

- QEMU overview / examples (Martin)
  - Leonidas mentioned he could do some overview
  - Maybe a good general call topic? (call between SGL/Aero)
    - Feb 12 AeroWG or 19th SGL
    - ACTION: Matt to mention to Ramon. Leonidas to check on dates and update us at the next call

- Merged the cFS use case doc and re-organized the material
  - Move new cases to discussion ideas
  - Added landing page

PRs - <https://github.com/elisa-tech/wg-aerospace/pull/>

- [WIP: cFS app demonstration](https://github.com/elisa-tech/wg-aerospace/pull/109)
  - Work towards merge for next call?
- [feat: add Nix based ELISA demo framework](https://github.com/elisa-tech/wg-aerospace/pull/115)
  - Ivan had a follow on. Matt and Martin still to try it out
  - Work towards merge for next call?

---

## 20260116

**Attendance**

- Matt Weber (Boeing)
- Brian Wood (Boeing)
- Martin Halle (Hamburg University of Technology)
- Ivan Perez (KBR @ NASA ARC)
- Leonidas Kosmidis (Barcelona Supercomputing Center)
- Joshua Whitehead (Boeing)

**Discussion topics**

License - use of Apache is still ongoing with ELISA TSC (cFS and Nix work) - Wed Jan 21st agenda topic

FSW March 23-26th - Paper accepted for "Industry Safety Level(s) vs. Aerospace Use Cases"

- Matt will share a outline with some overview from ELISA annual call for review
- Will want to collaborate on the demo and the points we want this community to take away

QEMU overview / examples (Martin)

- Leonidas mentioned he could do some overview
- Maybe a good general call topic? (call between SGL/Aero)
  - Feb 12 AeroWG or 19th SGL
  - ACTION: Matt to mention to Ramon. Leonidas to check on dates and update us at the next call

PRs - <https://github.com/elisa-tech/wg-aerospace/pull/>

- [Cross platform tool env](https://github.com/elisa-tech/wg-aerospace/pull/117/files)
  - Added comments on upgrading parts which may remove source builds/shorten time
  - Doc source builds
- [feat: add Nix based ELISA demo framework](https://github.com/elisa-tech/wg-aerospace/pull/115)
  - Ivan had a follow on. Matt and Martin still to try it out
  - Pending licensing
- [WIP: cFS app demonstration](https://github.com/elisa-tech/wg-aerospace/pull/109)
  - Waiting on license
- [First step towards cFS-based use case](https://github.com/elisa-tech/wg-aerospace/pull/92)
  - ACTION: Ivan is rebase and rename
  - We did a cleanup in the call

Move new cases to discussion ideas (Matt)

- <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/Aerospace-Uses-Cases.md#new-use-cases>
  - Created - <https://github.com/elisa-tech/wg-aerospace/discussions/119#discussioncomment-15519062>
  - TODO: update Landing doc - Point them at discussions instead of listing in the case
  - Make this update after PR92

---

## 20260109

**Attendance**

- Matt Weber (Boeing)
- Brian Wood (Boeing)
- Salim Jalaleddine (Boeing)
- Ivan Perez (KBR @ NASA ARC)
- Ivan Rodriguez (Coros Software)
- Joshua Whitehead (Boeing)
- Martin Halle (Hamburg University of Technology)
- Leonidas Kosmidis (Barcelona Supercomputing Center)
- Wanja Zaeske (DLR)

**Discussion topics**

NASA vs DO-178C standards comparison (older action)

- Ivan discussed internally - feedback was that they are overlapping and 1:1
- Leonidas shared minor differences that could be mapped out (Action, sharing a link)
  - <https://flightsoftware.org/workshop/FSW2024> Andoni Arregui, Enhancing Safety-Critical Class-A FSW through MC/DC and Object-to-Source Traceability Verification Guidelines, tools, and examples <https://drive.google.com/drive/folders/1SNGQFT-EEIl_uJ282Apv3MtwJkjrURpC>
- Ivan - NPR7150 says: "If a project has safety-critical software, the project manager shall ensure that there is 100 percent code test coverage using the Modified Condition/Decision
  Coverage (MC/DC) criterion for all identified safety-critical software components." I would not consider that you've achieved coverage of the safety-crticial component if you don't
  do it on the object code unless your compiler is certified.
  - Added this to: <https://github.com/elisa-tech/wg-aerospace/discussions/102>

cFS demo

- ACTION: Ivan will clean up and get ready for merge - <https://github.com/elisa-tech/wg-aerospace/pull/109>
- Testing is still welcomed!

Formal verification copilot

- Analysis of specification at compile time based on property definition
- Formal verification ref links
  - <https://github.com/Copilot-Language/copilot/>
  - <https://github.com/Copilot-Language/copilot/tree/master/copilot-theorem>
  - <https://github.com/Copilot-Language/copilot/blob/master/copilot/examples/what4/Arithmetic.hs>
  - <https://github.com/Copilot-Language/copilot/tree/master/copilot-verifier>
- Discussion/links on verifier - <https://github.com/elisa-tech/wg-aerospace/issues/114#issuecomment-3725070025>
- Ogma generates tests based on specification

System / Xen demo

- Starting from <https://github.com/elisa-tech/wg-systems/blob/main/Documentation/xen-demo-zcu102/Readme.md> and making it emulated
- Basic xen based on this proposal - <https://github.com/elisa-tech/wg-aerospace/pull/113/files>
- HPSC could be a follow on demo
  - Leonidas offered to make a model
  - Action: Matt poke at Microchip again on this
  - People are using other boards for RISC-V to work around access
- ACTION: Josh - plans to present in main call on Xen and how system wg applies in a different way to Aerospace
- Make a couple diagrams to draw safety levels on concepts? Does this help outline the next step?
- What level of safety certs were being done in the past on Linux? How would this play in?

Cleanup of use case ideas

- <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/Aerospace-Uses-Cases.md#new-use-cases>
- Point them at discussions instead of listing in the case
- Rename the file

---

## 20251219

**Attendance**

- Matt Weber (Boeing)
- Salim Jalaleddine (Boeing)
- Martin Halle (Hamburg University of Technology)
- Rob Woolley (Wind River)
- Nagamahesh Gamidi (Timesys / Lynx)
- Leonida Kosmidis (Barcelona Supercomputing Center)
- Ivan Rodriguez (Coros Space)

**Discussion topics**

cFS demo work

- (Matt) Sent email to ELISA leadership about navigating demo licenses
- Action - sync license on main site

Checkout the PR of different environments

- What about Xen step one is emulated, but then on hw?????
  - How do we couple to hardware?(Martin)
  - low cost? what is enough to have HW that has the ISA hooks? RPI2/3 vs Ultrascale+ (Leonidas)
  - <https://www.amd.com/en/products/system-on-modules/kria/k26/kv260-vision-starter-kit.html>
- ACTION: (Matt talk with Peter) Static vs dynamic allocation - how do we align the common topics vs the items that are different

Developing on native ARM64

- [Section 9 has discussion](https://upcommons.upc.edu/entities/publication/f95e76b3-4571-48a4-b058-729cb5f50006) on targeting a native scenario
- Martin - starting a branch and we (Matt W) can start to look at the features
  - Possible team: Martin, Matt, Ivan Rodriguez (-> Experiences on ARM targets)

Fault injection / ARM reliabilty

- Ivan discussed concepts that could related to future use case demos
- (Matt) follow up on future call presentations

---

## 20251212

**Attendance**

- Matt Weber (Boeing)
- Salim Jalaleddine (Boeing)
- Leonida Kosmidis (Barcelona Supercomputing Center)
- Ivan Perez (KBR @ NASA Ames Research)
- Nagamahesh Gamidi
- Martin Halle (Hamburg University of Technology)
- Rob Woolley (Wind River)
- Michael Mahoney (Wind River)

**Discussion topics**

- [cFS app demo PR](https://github.com/elisa-tech/wg-aerospace/pull/109)
  - Live debug of Port to emulated
  - **ACTION:**(Matt) Ivan asked, how do we navigate Apache licensed code - cFS sample app and ogma code.

- Brainstormed on Xen deployment concepts
  - PR for comments on diagrams - <https://github.com/elisa-tech/wg-aerospace/pull/113/files>
    - [Rendered view](https://github.com/elisa-tech/wg-aerospace/blob/mlw/embedded-envs/demos/docs/embedded-environments/Readme.md)
  - I also tried to document our existing environment so we have pictures / text to support current demos.

---

## 20251205

**Attendance**

- Matt Weber (Boeing)
- Salim Jalaleddine (Boeing)
- Leonida Kosmidis (Barcelona Supercomputing Center)
- Shefali Sharma
- Ivan Perez (KBR @ NASA Ames Research)
- Martin Halle (Hamburg University of Technology)
- Rob Woolley (Wind River)

**Discussion topics**

- [cFS app demo PR](https://github.com/elisa-tech/wg-aerospace/pull/109)
  - (Native) Impl the diagram set of applications
  - Verified message flow and monitor behavior
  - Has example of adjusting the delay from switch app
  - Todo
    - Monitoring apps updated to use cpu clock to understand thresholds
      - Options of Global clock vs providing initial time
    - Port to emulated - ACTION: Salim's going to check it out
    - Switch application might be something ogma could generate
  - Need to consider QEMU time granularity and how we're measuring
    - e.g. time elapsing vs performance of main system
    - Ground station currently doesn't understand time
    - ACTION: <https://youtu.be/IuE99fzAC00?si=DOzjgl9kEQxHZSli>
      - Matt to ask around in our sim team
      - Rob willing to collaborate, Matt volunteered to help
  - ACTION:(Matt) Ivan asked, how do we navigate Apache licensed code - cFS sample app and ogma code.

- Workshop links
  - [Resource directory and YouTube channel link](https://elisa.tech/workshop-series/)
  - Similar mixed criticality with xen concepts kicking off in 2026 - <https://directory.elisa.tech/workshops/2025-11-Munich/2-4-Naoto_Yamaguchi_-_AGL_SDV_SoDeV_Insights.pdf>
  - [AeroWG talk on use cases](https://directory.elisa.tech/workshops/2025-11-Munich/2-9-Matt_Webber_-_Industry_Safety_Levels_vs_Aerospace_Use_Cases.pdf)

---

## 20251128

**Attendance**

No call.

**Discussion topics**

- Ivan shared via email the [cFS app demo PR](https://github.com/elisa-tech/wg-aerospace/pull/109)

---

## 20251121

**Attendance**

- Paul Mani (Collins)
- Rob Woolley (Wind River)
- Martin Halle (Hamburg University of Technology)
- Salim Jalaleddine (Boeing)
- Ivan Perez (KBR @ NASA Ames Research)
- Naga (Times / Lynx)

**Discussion topics**

- PRs
  - Merged: [Enhance Use-Case doc](https://github.com/elisa-tech/wg-aerospace/pull/106/)
  - On-going: [Split out product profiles](https://github.com/elisa-tech/wg-aerospace/pull/107)
    - shared product profiles
    - discussion around adding NASA "class" product examples
    - Suggestions: Merge and update later (and done by Ivan).
  - (Pending) Embedded demo updates (Martin), consider content of: <https://github.com/elisa-tech/wg-aerospace/issues/33>
  - cFS lights demo (Ivan)
    - referring to: demos/copilot, based on dev-newtemplate branch
    - Two apps: lights app, switch app
    - OGMA template to generate applications was updated
    - added elisa_use_case scripts
    - OGMA script generates application, generate apps, interfaces, test-cases and scitps etc.
    - Demoing to setup the CPU architecture pending (hasn't been tried to run in the emulator yet)
    - Automated process based on the setup
    - lights app receives 2 commands now: Command to switch and to adjust the delay
    - Default 400 ms delay, can be increased by this new command (e.g. to change the behaviour)
    - time-stamps need to be communicated to the monitors
    - Task to all: Please try!
    - Re-issue in the next meeting (Matt):
      - Open issue: Sample app from cFS is Apache license - how to cope with it? Clarify before applying PR.
      - Auto-generate code based on a tmeplate w/o Apache content/license?
- Workshop report (to be continued)
  - Discussion on papers
  - Discussion on target platforms
  - Relation to SGL group discussions: <https://hackmd.io/nx1iVbKxTB2f_0c05dbUxw>

## 20251114

**Attendance**

- Matt Weber (Boeing)
- Paul Mani (Collins)
- Rob Woolley (Wind River)
- Martin Halle (Hamburg University of Technology)
- Salim Jalaleddine (Boeing)
- Ivan Perez (KBR @ NASA Ames Research)

**Discussion topics**

- PRs
  - [Enhance Use-Case doc](https://github.com/elisa-tech/wg-aerospace/pull/106/)
  - [Split out product profiles](https://github.com/elisa-tech/wg-aerospace/pull/107)
    - shared product profiles
    - discussion around adding NASA "class" product examples
  - (Pending) Embedded demo updates (Martin)
  - (Pending) cFS lights demo (Ivan)
  - (Pending) Workshop slides - Matt&Martin
- Ivan shared
  - cFS demo / Ogma
    - Integration of switch and light app (Lights on! w/ fixed delay)
  - release of copilot but no impact to demos (fpga backend changes)
  - ogma will be released ~wk that we'd want to pull in
- Discussed Workshop slides

## 20251107

**Attendance**

- Matt Weber (Boeing)
- Paul Mani (Collins)
- Martin Halle (Hamburg University of Technology)
- Ivan Perez (KBR @ NASA Ames Research)
- Salim Jalaleddine (Boeing)
- David Graziano (Collins Aero)
- Shefali Sharma

**Discussion topics**

Ivan

- talking through Ogma generated apps and message formats for demo
- switch app - "a physical switch"
  - sends a msg id + payload of on/off
  - a notion of time, either cFS header driven or added to the payload
- lights app - "changes physical device state"
  - publishes a state change - another msg id + payload of on/off
  - a notion of time, either cFS header driven or added to the payload

- Writing a paper around this - FSW - add a discussion item for another paper?
  - QEMU / environment / examples / concepts / current state / experience report and vision

Matt

- Action to add cFS demo to slides
- next week workshop slides

Martin

- Update Use-Case doc : See PR106
- Update Embedded Demo doc : Open
- next week workshop slides

---

## 20251031

The group met and progress was shared on previous actions.

## 20251024

**Attendance**

- Matt Weber (Boeing)
- Paul Mani (Collins)
- Martin Halle (Hamburg University of Technology)
- Ivan Perez (KBR @ NASA Ames Research)
- Salim Jalaleddine (Boeing)

**Actions**

- Martin
  - Embedded demo documentation updates

- Emulation test wrapper PR - <https://github.com/elisa-tech/wg-aerospace/pull/95>
  - Paul plans to cleanup prints and look at some restructuring before merge

- Ivan - continue on ogma example for monitoring simple app (manual example)

- Matt
  - [DONE](https://github.com/elisa-tech/wg-aerospace/commit/b1fbbc47b8fdfb67deedb5f024474e9e1e64d4a7) Get our license files checked in based on SGL
    - The specific license choice was entertained in a combined Aero+SGL call with no feedback specific to Aerospace. SGL has already adopted.
    - Using <https://github.com/elisa-tech/meta-sgl> as the ref files to PR in
  - [DONE](https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/src/monitors/Dockerfile#L108) Container update for ogma-cli:ogma - <https://github.com/nasa/ogma/?tab=readme-ov-file#compilation>
    - **ANNOUNCEMENT** Image is pushed, update by doing a `make prep` and then `make dev` to get into the container to try the `ogma` command. The container prompt after `make dev` should now provide some version info to help us troubleshoot when things aren't working.
  - Review notes and put updates to proposal for review next week - <https://github.com/elisa-tech/wg-aerospace/pull/92>

- Salim / Matt work on adjust compile patch approach so we don't check in the pre-built but have instructions in the docs to build after the patch step

**Discussion topics**

- Discuss having Systems WG create a reference system (Kate/Min suggested)
  - Kate proposed - a thought activity for ELISA to compare to Medical & Auto
  - This group suggested, "invite some of the Sys people to our call to talk about it"
    - **ACTION** Next AeroWG call, share what they are doing today / what is a System look like?
    - Draft talking points / questions
      - How would we transition the work if start a collaboration with this group?
      - Ownership of a definition shifts?
      - What would Sys produce that we could use?
      - How would we manage having another WG call?

- Ivan ran through an overview of ogma for Martin and Paul
  - <https://github.com/nasa/ogma>
  - Next step - going through the app, cleaning up ?tests?

- Martin shared feedback from Wanja - Sending email with more details

---

## 20251017

- Discussed OGMA template. Ivan has [captured the template here](https://github.com/nasa/ogma/tree/develop-update-cfs-template/updated_template/%7B%7Bapp_name_lc%7D%7D).

- Calling Ogma with the following invocation generates an app that is the same as the sample app (under the directory output, the location can be adjusted), so it should just work in the emulator with the setup that Salim prepared.

```code
./.cabal-sandbox/bin/ogma cfs --condition-expr 'true'   --template-vars vars.json --app-template-dir updated_template --app-target-dir output


The contents of vars.json is:

$ cat vars.json
{ "app_name_lc": "sample_app"
, "app_name_uc": "SAMPLE_APP"
, "app_name_cc": "SampleApp"
}
```

- **Next step:** Now we need to remove the specificity of that app (anything that we don't want, like the dependency on sample_lib, or perhaps the unit tests) and add the hook to the monitors.

---

## 20251010

- Matt Weber (Boeing)
- Ivan Perez (KBR @ NASA Ames Research)
- Salim Jalaleddine (Boeing)
- Brian Wood (Boeing)
- Shefali Sharma

**Actions**

- Carry over actions
  - Martin
    - Embedded demo documentation updates
  - Paul
    - Debugging test execution wrapper - <https://github.com/elisa-tech/wg-aerospace/pull/95>
  - Matt
    - Review notes and put updates to proposal for review next week - <https://github.com/elisa-tech/wg-aerospace/pull/92>
  - Ivan - continue on ogma example for monitoring simple app (manual example)

- Matt - plans to review Paul's MR to see if there is anything needed to merge

**Discussion topics**

- Ivan updating ogma templates for copilot version updates (improvement to ogma project)
  - Flexibility in how ogma select the template to use
  - Did a walk through of the template approach

- Matt
  - Briefly touched on technology transition - distro vs requirements vs our own
    - Some conclusion that we can adapt how we do work but focus on transitioning a cFS example with minimal environment to meta-SGL

---

## 20251003

**Attendance**

- Matt Weber (Boeing)
- Ivan Perez (KBR @ NASA Ames Research)
- Salim Jalaleddine (Boeing)
- Brian Wood (Boeing)

**Actions**

- Carry over actions
  - Martin
    - Embedded demo documentation updates
  - Paul
    - Debugging test execution wrapper - <https://github.com/elisa-tech/wg-aerospace/pull/95>

- Matt
  - Review notes and put updates to proposal for review next week - <https://github.com/elisa-tech/wg-aerospace/pull/92>
  - Get example of qemu serial for Salim to use to drive example cmd msgs
  - Get example of qemu serial to Paul for capturing of test output vs current stdout for emulated test wrapper (may wait until we have some of the cfs example work already using serial)

- Ivan looking at building a ogma example

**Discussion topics**

Next step with getting a monitored event to work - building on simple cFS app

- Ivan
  - NASA/ogma to generate CFS applications - <https://github.com/nasa/ogma/blob/develop/.github/workflows/repo-ghc-8.6-cabal-2.4-cfs.yml#L49>
  - Database to code generator
  - Picture to monitor generation
  - Merged Salim's PR and ready to add step to show Ogma example

Fuzzing tests for a cFS deployment this week

- Is this something we want to demo? Random data injection / millions of test cases - could do a cabin lights cycle through states? how do you get full coverage?
- Moon collaborative robots/equipment scenario (cFS/ROS/multi-platform)
- unit tests to start but evolved to seed a random testing of data structures e.g., cFS data structure to json, is it correct.
- Ogma can generate most of the content / comparison
- QuickCheck (Haskell checker)
  - <https://dl.acm.org/doi/abs/10.1145/351240.351266>
  - <https://dl.acm.org/doi/abs/10.1145/3110246> (Could pre-record a trace of what we want to drive in the system. Then add random behaviors/msg against that.)

--

## 20250926

**Attendance**

- Matt Weber (Boeing)
- Shefali Sharma
- Salim Jalaleddine (Boeing)
- Martin Halle (Hamburg University of Technology)

**Actions**

- Carry over actions
  - Martin
    - Embedded demo documentation updates
  - Paul
    - Debugging test execution wrapper - <https://github.com/elisa-tech/wg-aerospace/pull/95>

- Matt
  - Review notes and put updates to proposal for review next week - <https://github.com/elisa-tech/wg-aerospace/pull/92>
  - Get example of qemu serial for Salim to use to drive example cmd msgs
  - Get example of qemu serial to Paul for capturing of test output vs current stdout for emulated test wrapper (may wait until we have some of the cfs example work already using serial)

- Salim
  - Getting cFS demo doc/steps into a PR - <https://github.com/elisa-tech/wg-aerospace/pull/98>

**Discussion topics**

- Salim presented the simple cFS demo and PR feedback is pending (ready next week for testing) - <https://github.com/elisa-tech/wg-aerospace/pull/98>

- Matt
  - Figured out emulation failure and sent Paul notes on his PR.
  - Merged a emulation test PR that verifies our images boot correctly - <https://github.com/elisa-tech/wg-aerospace/pull/99>

- Wanja feedback from Martin at DASC
  - Wants to target hardware and moving from wrapped emulation in our current environment makes this transition hard
  - Making our composition simiplier may fit better into his research (e.g., support a mixed based environment)
  - Matt suggested to Martin to mention to him that we should make this a agenda topic for the next AeroWG call
    - It may drive a new use case we could capture to drive the demo/dev work
    - It might also be a collaboration with SGL as maybe the workflows and automation they're establishing can provide this type of environment.

- Propsal for workshop
  - Research questions and papers - please join or upvote the ideas (Martin submitting)
    - slide on overview
    - break each out with qrcode
  - Walk through our use cases and general sense of rigor/level (Matt submitting)
  - Recorded use case demos video (Matt submitting)

- DASC (Martin) - More general call conversation
  - AI use case
    - validaing AI with AI talk
  - Maybe first spot to publish papers

---

## 20250919

**Attendance**

- Matt Weber (Boeing)
- Brian Wood (Boeing)
- Rob Woolley (Wind River Systems, Inc.)
- Salim Jalaleddine (Boeing)

**Actions**

- Carry over actions
  - Martin
    - Embedded demo documentation updates
  - Paul
    - Debugging test execution wrapper - <https://github.com/elisa-tech/wg-aerospace/pull/95>

- Matt
  - Figure out emulation CI failure that Paul is seeing in - <https://github.com/elisa-tech/wg-aerospace/pull/95>
  - Review notes and put updates to proposal for review next week - <https://github.com/elisa-tech/wg-aerospace/pull/92>
  - Get example of qemu serial for Salim to use to drive example cmd msgs

Salim

- Getting cFS demo doc/steps into a PR - <https://github.com/elisa-tech/wg-aerospace/pull/98>

**Discussion topics**

- Test execution wrapper - <https://github.com/elisa-tech/wg-aerospace/pull/95>

- Demo simple cFS app

- Rob
  - Described approaches to Yocto inclusion of cFS - Multi recipe vs.?????
  - Current meta-sgl work
    - 1. BSPs building with Kas
    - 2. Getting automated CI setup
    - 3. Starting to fold in spaceros, cfs, fprime
  - Use case testing of simple app could be a pattern used for a sgl CI test case (Matt suggested)

- Maybe could leverage test framework approaches meta-sgl takes if it's more streamlined then ours?

---

## 20250912

**Attendance**

- Matt Weber (Boeing)
- Paul Mani (Collins)
- Martin Halle (Hamburg University of Technology)
- Brian Wood (Boeing)
- Ivan Perez (KBR @ NASA Ames Research)
- Rob Woolley (Wind River Systems, Inc.)
- Salim Jalaleddine (Boeing)
- Shefali Sharma
- Wanja Zaeske (DLR)

**Actions**

- Paul
  - Debugging test execution wrapper - <https://github.com/elisa-tech/wg-aerospace/pull/95>

- Salim
  - Get sample application working in emulation - cmd from gnd to sample app in emulation (network stack based)
    - Done criteria - manual sequence we could later make into a test case and example
  - Additional ACTION: Create cFS build document from <https://github.com/elisa-tech/wg-aerospace/issues/52>

- Martin
  - Embedded demo documentation updates

- Matt
  - Review notes and put updates to proposal for review next week - <https://github.com/elisa-tech/wg-aerospace/pull/92>

**Discussion topics**

- Paul / Ivan - what is the next step on the Raw socket - <https://github.com/elisa-tech/wg-aerospace/pull/68>?
  - At least a rebase after 72 merges
  - I think doc updates are being handled by Martin's action from a few weeks back on adding the Embedded demo material (doesn't look like we have a ticket for it - <https://github.com/elisa-tech/wg-aerospace/issues/33#issuecomment-2992113155>)

- Salim
  - Progressing towards a build and currently building and running on QEMU

- Wanja - feedback on getting started / trying instructions
  - vendor free list of dependencies
    - two layers
      - higher level using dockerfile based environment
      - No container, makefile based with all dependencies setup on host
  - sudo-less (both setup and container) (maybe rootless solves part of it - <https://github.com/elisa-tech/wg-aerospace/discussions/80>)
  - <https://github.com/pengutronix/genimage>
  - The wrapper may have a corner case with the emulation output having mixed kernel output and print of the test report
    - Suggested serial port to command and get data so it's dedicated
    - Initially could set log level to prevent console output
  - 3 topics ongoing - can we make these more distinct activities?
    - app on linux relevant to use cases
    - testing harness (unit / remote) - (Needs more attention? Existing work / projects that could more generically to it)
      - Can existing solutions handle this, large assumptions but makes our example simpler?
      - <https://labgrid.readthedocs.io/en/latest/index.html> - embedded board control python library with a focus on testing, development and general automation. It includes a remote control layer to control boards connected to other hosts.
      - Noted some interest in this
    - bring infra for configuration / system image generation
      - Can existing solutions handle this, large assumptions but makes our example simpler?
      - Interested in system generation / image creation portion

- Future conflicts
  - DASC Next week Sept 19th
  - Ivan out for Sept 19th, 26th
  - German holiday on Oct 3rd

## 20250905

**Actions**

We did not take any actions around finishing out the use case doc (yet) - <https://github.com/elisa-tech/wg-aerospace/pull/92>

- Matt
  - Merge <https://github.com/elisa-tech/wg-aerospace/pull/72>
  - Create cFS build document from <https://github.com/elisa-tech/wg-aerospace/issues/52> (Salim to review and use for sample app)
- Salim
  - Get sample application working in emulation - cmd from gnd to sample app in emulation (network stack based)
    - Done criteria - manual sequence we could later make into a test case and example
- Paul - has a PR waiting with emulation wrapper once 72 merges
- Paul / Ivan - what is the next step on the Raw socket - <https://github.com/elisa-tech/wg-aerospace/pull/68>?
  - At least a rebase after 72 merges
  - I think doc updates are being handled by Martin's action from a few weeks back on adding the Embedded demo material (doesn't look like we have a ticket for it - <https://github.com/elisa-tech/wg-aerospace/issues/33#issuecomment-2992113155>)

**Discussion topics**

Goals of cFS demo

- Understand the minimal system components required
  - Ivan mentioned, cFS depends on <stdint.h>,<stdbool.h>,<string.h>,<stdlib.h>,<math.h>
  - Progress towards a Minimal kernel and libc from current emulation build
- Demo Apps 2.0
  - Conversion to C as part of cFS (copilot can generate part of the outline of the apps)
  - Switch app (e.g. how we control and configure what is observed)
    - Still want to support configuration input values
    - Get configuration from a virtual serial from outside emulation to drive config to switchapp (mimic's a comm link)
    - Switch app is a cFS app and uses serial info to drive cFS controls
  - Copilot runs as app monitoring commands/telemetry instead of logs
- Tests
  - Trying to mimic the output/inputs so testing approach doesn't change much

Steps

1. Get sample application working in emulation - cmd from gnd to sample app in emulation (network stack based)
2. Add Cabin Light instead of Sample App (driven by gnd command example)
3. Add Copilot to detect events, commands and monitor
4. Add Cabin Lights Application to drive Cabin Light by the Switch App
5. Move from networking to serial for gnd command
6. Update test cases

---

## 20250829

**Actions**

- Ivan
  - Opening a new PR marking up <https://github.com/elisa-tech/wg-aerospace/blob/main/docs/Aerospace-Uses-Cases.md> for a cFS light add use case
  - Trying the raw socket monitor PR with Paul’s raw update (<https://github.com/elisa-tech/wg-aerospace/pull/67>)
- Martin
  - PR for Embedded demo - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/EmbeddedDemo.md>
- Matt
  - Complete Dev notes PR - <https://github.com/elisa-tech/wg-aerospace/pull/72>
    - Debugging Paul's issue and see if we can resolve.
  - Convert some tickets to Github discussions
    - New discussions
      - We need docs updated for perspective of wsl vs linux for setup steps - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/docs/EnvSetup.md#start-here>
      - Makefile updated to understand when we're inside a container vs. uses Docker in the Make targets - could be part of rootkit work?
  - Create cFS build document from <https://github.com/elisa-tech/wg-aerospace/issues/52>
  - Add cFS use case discussion to next AeroWG call

**Discussion topics**

- Discuss how we organize work vs ticketing everything (a few ideas below)
  - Inbox doc we check-in where things are added to the list and could graduate when there is enough interest to an issue ticket.
  - Github feature to organize work with “team board” with priority backlog or filter by labels?
  - Other ideas? Github discussions (ACTION to try this)
- Continue cFS debug - <https://github.com/elisa-tech/wg-aerospace/issues/52>
  - Success!
  - Next step - add a new use case to show cFS plus lights app
    - [Command ingest and sample app](https://github.com/nasa/cFS/tree/main/apps)
    - (1) Ground station app would send the command into the cFS system. Then sample light app operates based on command request.
    - (2) cabin lights app and switch app - contained within cFS on SW bus. copilot as a 3rd app listens to the interactions. Ground station would still send the commands to control the state.
    - Talked about telemetry and copilot with respect to measurement - bus time vs processing

---

## 20250822

**Actions**

- Ivan
  - Trying the raw socket monitor PR with Paul’s raw update (<https://github.com/elisa-tech/wg-aerospace/pull/67>)
  - libexecinfo - tried new build with cFS - <https://github.com/elisa-tech/wg-aerospace/issues/52#issuecomment-3237123694>
- Martin
  - Trying the Dev notes PR - <https://github.com/elisa-tech/wg-aerospace/pull/72>
  - PR for Embedded demo - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/copilot/EmbeddedDemo.md>
- Matt
  - Share qemu launch wrapper script – tag @Mani, Paul (IND) in <https://github.com/elisa-tech/wg-aerospace/issues/48>
  - Add libexecinfo to build for cFS cross build
  - Complete Dev notes PR - <https://github.com/elisa-tech/wg-aerospace/pull/72>
    - Doc the bug from Paul and see if we can resolve.

**Next time**

- Discuss how we organize work vs ticketing everything (a few ideas below)
  - Inbox doc we check-in where things are added to the list and could graduate when there is enough interest to an issue ticket.
  - Github feature to organize work with “team board” with priority backlog or filter by labels?
  - Other ideas?
- Continue cFS debug - <https://github.com/elisa-tech/wg-aerospace/issues/52>
- New items
  - We need docs updated for perspective of wsl vs linux for setup steps - <https://github.com/elisa-tech/wg-aerospace/blob/main/demos/docs/EnvSetup.md#start-here>
  - Makefile updated to understand when we're inside a container vs. uses Docker in the Make targets
  - Wrap running emulation
    - pkt injection, parse output, (this is an area ivan wants to improve - if we do a PR to the tools, maybe easier on NASA process to get it open)
    - <https://github.com/nasa/CTF> - This is the tool (testing framework) we would use to read telemetry from the software bus. Not sure if we will be using this since were using copilot? (should we do a use case to get people's feedback?)
    - Could improve test to include a cFS test - monitor check plus the basics of cFS

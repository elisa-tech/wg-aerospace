<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->
<!-- markdownlint-disable MD013 -->

# Software Minimization for Aerospace

This repository applies the kernel minimization and workload tracing methodologies
developed for the upstream Linux kernel to safety-critical aerospace systems.

## The Workflow at a Glance

Each worked example here is one pass through the same loop. The loop takes a
pinned kernel source and a target workload, changes the kernel configuration,
builds and boots it, measures what is present and what runs, and records the
result in tables a reviewer can re-derive. What leaves the loop is evidence for
a downstream assurance project, not a certification claim.

```mermaid
flowchart TB
    subgraph REF["Method and assurance references"]
        UP["kernel.org draft guides<br/>kernel-minimization,<br/>workload-tracing"]
        AERO["Aerospace framing<br/>DO-178C, DO-297,<br/>AMC 20-193"]
    end

    subgraph IN["Inputs to one experiment"]
        WL["Target workload<br/>static PID 1 binary"]
        SRC["Pinned Linux source<br/>and starting Kconfig"]
    end

    subgraph LOOP["Experiment loop (one Docker image per step)"]
        direction LR
        chg["Change<br/>Kconfig delta"] --> bld["Build<br/>kernel + initramfs"]
        bld --> tst["Test<br/>boot in QEMU,<br/>feature probe"]
        tst --> msr["Measure<br/>SLOC, image size,<br/>KCOV, GCOV"]
        msr --> rec["Record<br/>observation tables"]
        rec -. "next iteration" .-> chg
    end

    subgraph OUT["Produced in this repository"]
        EV["Evidence files<br/>metrics, line lists,<br/>GCOV inventories"]
        TB["Reviewable tables<br/>and recorded findings"]
    end

    subgraph DOWN["Outside this repository"]
        ASSUR["Project-specific requirements,<br/>reachability analysis,<br/>certification evidence"]
    end

    UP --> LOOP
    IN --> LOOP
    LOOP --> OUT
    AERO -. "bounds what the results may claim" .-> OUT
    OUT -- "input to, not proof of" --> DOWN
```

- **Inside the loop,** every step is a Dockerfile, so the toolchain, kernel tag,
  and measurement helper are pinned and the same step can be rebuilt by a
  reviewer.
- **At the boundary,** the tables state what was measured and with which
  denominator. Unobserved execution is not proof that code is dead (see
  [Aerospace Framing & Assurance Boundaries](#aerospace-framing--assurance-boundaries)).
- **Outside,** mapping the results to requirements and a certification basis
  belongs to the project that consumes them.

## The Upstream kernel.org Foundation

The foundational approaches for trimming and analyzing a Linux kernel for a single,
known workload are documented in the upstream kernel guides:

- [Kernel Tailoring Guide](https://matthew-l-weber.github.io/linux/admin-guide/kernel-tailoring.html)
  (`Documentation/admin-guide/kernel-tailoring.rst`)
  — Covers the core mechanics of top-down and bottom-up Kconfig trimming, monolithic builds,
  cross-compilation for QEMU, feature probing, and SLOC/image size measurement.
- [Workload Tracing Guide](https://matthew-l-weber.github.io/linux/admin-guide/workload-tracing.html)
  (`Documentation/admin-guide/workload-tracing.rst`)
  — Covers discovering kernel subsystems and tracing syscalls/functions exercised
  by a target application using tools like `strace`, `cscope`, and `ftrace`.

_(Note: These links reflect the latest review previews hosted on GitHub Pages;
see the [upstream PR for comments](https://github.com/matthew-l-weber/linux/pull/1/changes).)_

These upstream guides intentionally stay with general software engineering
mechanics and omit domain-specific compliance standards (such as RTCA DO-178C,
DO-297, or AMC 20-193).

## Aerospace Framing & Assurance Boundaries

In high-assurance aerospace systems, smaller kernels reduce the scope of code
that must be reviewed, analyzed, and justified. However, minimization metrics
(such as unobserved execution in a trace) do not constitute certification evidence
by themselves. Under DO-178C:

- An absence of observed execution does not prove code is dead or deactivated.
- Boot paths, interrupt handlers, background tasks, and error recovery routines
  must be accounted for through explicit requirements and reachability analysis.

## The Reviewable Experiment Discipline

To bridge upstream practice with aerospace engineering rigor, the Aerospace Working
Group applies a structured **Change → Build → Test → Measure → Record** discipline.

Every scenario in this repository follows this exact structure:

1. **Change:** Define or adjust kernel options and configuration deltas (e.g. top-down
   pruning or bottom-up addition).
2. **Build:** Compile a monolithic kernel image and target user-space payload.
3. **Test:** Execute the workload under QEMU emulation and verify functional behavior
   via subsystem feature probing.
4. **Measure:** Collect image sizes, DWARF and compiled source SLOC counts, and task-scoped
   runtime coverage (KCOV).
5. **Record:** Log observations in standardized multi-axis tables for reviewable comparisons.

## Example Scenarios

We provide three concrete scenarios executing this discipline:

New contributors and reviewers should follow the scenarios in order:

- **[Hello Init (Practice Baseline)](./minimal-linux/HelloInit.md)** — Foundational
  practice baseline booting a static binary as PID 1 under QEMU `arm64`.
  Provides an end-to-end sandbox for team members to practice the mechanics
  and record baseline metrics.
- **[Hello cFS (Flight Application Workload)](./minimal-linux/HelloCFS.md)** — Flight application
  scenario applying the same structure and observation tables to the NASA
  Core Flight System (cFS) and its OS Abstraction Layer (OSAL).
- **[Maximizing Kernel Coverage with Open-Source Test Suites](./minimal-linux/MaxCoverageMultiSuite.md)**
  — a worked example of applying these concepts to maximize whole-kernel
  structural coverage: it drives stress-ng, Syzkaller, and GCOV against a
  GCOV-instrumented `tinyconfig` kernel, then audits and prunes the code that
  remains unreached.

```mermaid
flowchart LR
    HI["Hello Init<br/>practice baseline,<br/>task-scoped KCOV<br/>for one syscall"] --> HC["Hello cFS<br/>flight workload,<br/>same loop on a real<br/>PID 1 application"]
    HC --> MC["Maximizing Kernel Coverage<br/>whole-kernel GCOV<br/>across test suites"]
    MC -. "Section 11: the same method<br/>while cFS runs" .-> HC
```

## How this maps to the kernel.org draft guides

| Draft (practice-only)                                      | Aerospace-specific here                                                                                                           |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Application as PID 1, no init system                       | Same proposed launch model for [Hello Init (Practice)](./minimal-linux/HelloInit.md) and [Hello cFS](./minimal-linux/HelloCFS.md) |
| Rebuild and check the workload after configuration changes | Apply our change → build → test → measure → record loop                                                                           |
| Trace workload → map to Kconfig → prune → re-test          | Investigate failed removals as possible dependencies                                                                              |
| Present-vs-observed code (gcov/kcov)                       | Focus requirements and reachability analysis, not code classification                                                             |
| SLOC / image metrics                                       | Compare configurations with consistent measurement scope                                                                          |

## Related aerospace work

- [Kernel Complexity](./minimal-linux/KernelComplexity.md) — complexity and
  verification effort, distinct from size.
- [Certification progression](./minimal-linux/CertificationProgression.md) —
  the separate assurance track.
- [Nix-based kernel configuration](../demos/AvioNix-demo/NixBasedKernelConfig.md) —
  reproducible configuration using the same iterate-and-measure loop.
- [AI Testing Steering Notes](./minimal-linux/TestingSteeringNotes.md) — reviewer /
  agent checklist for re-running and validating the measured claims in these
  walkthroughs and this page.

## References

- [Kernel-tailoring [DRAFT] (docs.kernel.org)](https://matthew-l-weber.github.io/linux/admin-guide/kernel-tailoring.html)
- ELISA [Discovering Linux kernel subsystems used by a workload](https://github.com/elisa-tech/ELISA-White-Papers/blob/master/Processes/Discovering_Linux_kernel_subsystems_used_by_a_workload.md).
- ELISA LFSCS [minimal-application ftrace study](https://github.com/elisa-tech/wg-lfscs/blob/main/min_prog_trace/README.md)
  and [configuration](https://github.com/elisa-tech/wg-lfscs/tree/main/min_prog_trace).
- [Kernel Size Reduction Work](https://elinux.org/Kernel_Size_Reduction_Work) —
  earlier upstream tinification work.
- ELISA [kconfig-safety-check](https://github.com/elisa-tech/kconfig-safety-check) —
  cyber/quality hardening, not DO-178C minimization.
- Prior measurements and configuration research:
  [Config Analysis](./minimal-linux/KernelConfigAnalysis.md).

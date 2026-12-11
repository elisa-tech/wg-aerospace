<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->

Link to contribute live to the Meeting Minutes:

- <https://hackmd.io/@AS9atTJpQgeXj_ICWAprZw/By850egu1g/edit>

Link to the Meeting's Zoom event:

- <https://zoom-lfx.platform.linuxfoundation.org/meeting/93217874199?password=0305e3a3-21c3-43a1-8369-d24c39334eec>

![logo](https://github.com/elisa-tech/wg-aerospace/blob/main/meeting-minutes/logo_elisa_small.png?raw=true)

## ELISA Aerospace Working Group

The Aerospace Working Group shall develop use cases to inform and influence Linux architecture and related tools, work to derive technical requirements for avionics operating systems, and seek to enhance and expand avionics software lifecycle processes, practices, and tools to enable use of Linux in avionics systems that are certified to high design assurance levels. (<https://lists.elisa.tech/g/aerospace>)

# Agenda / Minutes

## Old topics

**Carry-over ACTIONs & Status Updates**

- SpaceROS real-time capabilities
  - ROS2 RT WG is open to the idea of doing a talk, it was suggested for them to present in a future AeroWG monthly call
  - ACTION: Rob - ping Andre to nail down a date for a 15-20 minute talk on Space ROS and real-time capabilities, after the New Year ([ROS 2 Real-Time Working Group](https://ros-realtime.github.io/))
  - Related: ros2_control is adding Zephyr <-> zenoh-pico support ([zenbedded](https://github.com/ros-controls/zenbedded))
  - Related: discussion on the RTEMS server about a HPSC-RT/RH BSP, relevant if running RTEMS next to the kernel via OpenAMP

- Hypervisor talk (Raphael) - (Email started with Min + Martin + Raphael) - Raphael, attended today and provided an intro + concept overview
  - PhD work: Presented "Mixed critical virtualization in self-adaptive avionics platforms"
    - Self-adaptive avionics platform on Xen. A MAPE-K loop with a model-based editor reconfigures the system and allocates functions across domains, including creating new Xen domains at runtime
    - Cache coloring of Xen domains preserves worst-case execution time bounds when new VMs are added dynamically; the demo showed domains being added and managed while the bounds held
    - Topology/peripheral monitoring module: device trees must be generated before the module is used
  - Raphael can give a longer presentation (monthly call or Friday engineering call)
  - ACTION: Matt to help setup a seminar for ELISA overall, presented from a system perspective (planning and deployment management for the avionics case)
  - Stefano's Xen Summit talk [(humanoid robots, ARM/x86 QoS, cache coloring)](https://www.linkedin.com/posts/stabellini_xen-humanoid-robots-xen-summit-2026-activity-7507908818027147264-G7Hs)
  - Refs:
    - [Hypervisors and Plug & Fly in a new Space Launcher. A scalable approach to enhance Space Launcher development](https://ieeexplore.ieee.org/document/10749521)
    - [Investigation of Cache Coloring for mitigation of interference effects of dynamic virtualization in the context of safety-critical avionics](https://ieeexplore.ieee.org/document/11788019)

- SGL SDK -> cFS build instructions - [MERGED: meta-aerospace PR #6](https://github.com/elisa-tech/meta-aerospace/pull/6)
  - [cFS with Yocto SDK instructions](https://github.com/elisa-tech/meta-aerospace/blob/main/docs/README.sdk.md)
  - ACTION: Matthias - open a meta-aerospace ticket to migrate to released SGL builds and SDKs, and split the documentation into two parts to be more user-friendly

- Kernel minimization effort
  - [PR #257](https://github.com/elisa-tech/wg-aerospace/pull/257) merged 11/13 ([HelloInit](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/HelloInit.md) docs + containerized QEMU workflow)
  - [HelloCFS](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/minimal-linux/HelloCFS.md): cFS launched statically as init (musl toolchain, `STATIC_APPLIST`, no dynamic loader); initial kernel size ~203k SLOC
    - Question about build-time issue running cFS with musl: shared our helloCFS example of mocked-up `libexecinfo` header resolving it
    - [**Contribution Welcome:** Next steps (TASK A-G)](https://github.com/elisa-tech/wg-aerospace/blob/main/meeting-minutes/ELISA-AeroWG-Usecase-Testing-minutes.md#20261204)
      - Goal is to shrink further by analyzing syscall traces and identifying unused kernel components
      - Seeking contributions to build a toolbox of methods for listing enabled syscalls and mapping them to Kconfig options
  - Linux kernel-doc patches are under review on mailing list ([staging PR](https://github.com/matthew-l-weber/linux/pull/1) -- [published](https://matthew-l-weber.github.io/linux/admin-guide/kernel-tailoring.html))

## New topics

- Space Grade Linux (SGL) founding announced at Open Source Summit Japan: [spacelinux.org](https://spacelinux.org), [Founding announcement](https://www.linkedin.com/posts/the-linux-foundation_opensourcesummit-activity-7536218309000609792-ph_f?utm_source=share&utm_medium=member_desktop&rcm=ACoAAAFEZDMBZEK7gU2dEggM0NjZralDloqTYzM), [Slashdot coverage](https://linux.slashdot.org/story/26/12/09/0715229/linux-reaches-for-the-stars-with-a-new-operating-system-for-spacecraft)
  - Question: what is the impact on the AeroWG scope? No definitive answer yet

- Registered `meta-aerospace` in the [OpenEmbedded Layer Index](https://layers.openembedded.org/layerindex/branch/master/layer/meta-aerospace/)
  - This is your layer to [contribute](https://github.com/elisa-tech/meta-aerospace/blob/main/Contributing.md) Aerospace related recipes and demo concepts!

- NASA publication: [Challenges Using Linux as a Real-Time Operating System](https://ntrs.nasa.gov/citations/20200002390)
  - Opportunity for future presentations and demos addressing the identified challenges

- Flight Software Workshop (extended due Dec 18th) and NASA cFS Symposium (due Dec 11th) abstract
  - AeroWG submitted a talk based on our kernel minimization work
  - **Title:** Right-Sizing Linux for a cFS Flight Workload
  - **Abstract:** Linux is increasingly considered for spacecraft flight software, but a default kernel brings millions of lines of code that a flight project must review, analyze, and justify. This demo shows a reproducible, open-source method for shrinking a Linux kernel around a known workload and characterizing what remains, using NASA's Core Flight System (cFS) as the workload. The presentation begins with a short code walkthrough, then runs the workflow live in a container on a laptop, with no flight hardware needed. Starting from a minimal kernel configuration, we add only what cFS needs, with cFS launched directly as the init process. We boot the result under QEMU on arm64 and measure each step the same way: compiled source lines and source lines actually linked into the kernel binary. In our baseline measurements, a full-featured default kernel links about 2.07 million source lines, while a minimal configuration that runs a simple workload links about 125 thousand. We then show runtime coverage tracing and syscall tracing to see which kernel code the workload actually reaches, and how that can guide further trimming. The demo is candid about limits. A smaller kernel is not a certified kernel, absence of observed execution is not proof that code is dead, and size is not complexity. Boot paths, interrupt handlers, and error recovery still need requirements and reachability analysis, and the evidence supports a safety case rather than replacing one. We also show how the same discipline (change, build, test, measure, record) keeps results reviewable and repeatable across teams. The work comes from the ELISA (Enabling Linux in Safety Applications) Aerospace Working Group, which develops use cases to inform and influence Linux architecture and tools, and seeks to enable Linux in systems certified to high design assurance levels. Everything shown is public and attendees can replicate it afterward from the working group repository.

- Conversation on ELISA safety approach (Victor Lu)
  - Victor asked how effective the ELISA safety process is compared with security-focused approaches
  - Matt: the approach works well for automotive systems but may not fully cover the comprehensive testing needed for aerospace; discussed the differences between automotive and aerospace safety standards

- Conversation on safety vs security
  - There are plenty of safety and security hardening options in the Linux kernel. [kconfig-safety-check](https://github.com/elisa-tech/kconfig-safety-check) tool helps with checking Linux Configurations.
  - Raphael shared MACSFIRE, an open source tool for analyzing attack paths, and his cache-coloring interference management work for real-time systems
    - [Model-Based Avionics Cybersecurity Framework](https://pypi.org/project/macsfire/) - This repository houses the mathematical and logical core of the MACSFIRE Security Risk Assessment (SRA) engine. Designed as a modular, domain-driven standalone library, it processes complex architectural topologies, calculates threat propagation vectors, and evaluates residual risk for avionics architectures aligned with RTCA DO-326A / ED-202A and DO-356A / ED-203A standards.
  - [CWE-1446 Grouping: Weaknesses That are Specific to AI/ML Technology](https://cwe.mitre.org/data/definitions/1446.html)

- Engagement with RISC-V functional safety group?

**GitHub PRs** - <https://github.com/elisa-tech/wg-aerospace/pulls>

- [#267](https://github.com/elisa-tech/wg-aerospace/pull/267) **Document the automated AArch64/QEMU cabin lights demo**
- [#237](https://github.com/elisa-tech/wg-aerospace/pull/237) Update cFS demo to use Ogma 1.15.0 (DRAFT)
- [#231](https://github.com/elisa-tech/wg-aerospace/pull/231) feat: add ARINC 615A Tool Suite
- [#148](https://github.com/elisa-tech/wg-aerospace/pull/148) docs: add GodelEDGE onboard satellite AI inference product profile
- Merged since last call: [#257](https://github.com/elisa-tech/wg-aerospace/pull/257), [#269](https://github.com/elisa-tech/wg-aerospace/pull/269), [#177](https://github.com/elisa-tech/wg-aerospace/pull/177) (Mixed crit workshop)

**Parking lot**

- Radiation testing - <https://github.com/elisa-tech/wg-aerospace/issues/151>
- Clean up landing page structure - <https://github.com/elisa-tech/wg-aerospace/issues/159>
- Further NASA flight support - <https://github.com/elisa-tech/wg-aerospace/issues/158>
- Python and Makefile structure - <https://github.com/elisa-tech/wg-aerospace/issues/157>
- [Mixed criticality discussions](https://terminplaner6.dfn.de/en/p/a56b64ee888e0c0f528fc4aaa86ba5e7-1835668)
- NASA Datacenter hosting for OSS (RTEMS & Space Grade Linux)
- seL4 on HPSC - discussion on a presentation in early Q1

## Tasks until next meeting

---

# Roll Call

## Attended this meeting

- Matt Weber - Boeing
- Matthias Schmitz
- Raphael Rohrmüller
- Victor Lu
- Rob Woolley - Wind River
- Sheldon Gabriel - Sagrada Engineering Group
- Ivan Perez - KBR @ NASA Ames Research Center
- Michael Monaghan - NASA Goddard
- Yassine Cherni - GoMyRobot
- Rafael Diaz Cruz
- Richard Gudino

## Attended recently in the past

- [Attended recently in the past list](https://github.com/elisa-tech/wg-aerospace/blob/main/meeting-minutes/ELISA-AeroWG-Meeting-DATE_template.md)

---

# Announcements

- [Events](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/events.md)

- [Resources](https://github.com/elisa-tech/wg-aerospace/blob/main/docs/resources.md)

- [Action Items](https://github.com/elisa-tech/wg-aerospace/discussions)

## Code of Conduct and Legal Notices

- ELISA Project meetings involve participation by industry competitors, and it is the intention of the Linux Foundation to conduct all of its activities in accordance with applicable antitrust and competition laws. It is therefore extremely important that attendees adhere to meeting agendas, and be aware of, and not participate in, any activities that are prohibited under applicable US state, federal, or foreign antitrust and competition laws.
  - [Linux Foundation Antitrust Policy](http://www.linuxfoundation.org/antitrust-policy)
- Email communication will be treated as documentation and be received and made available by the Project under the [Creative Commons Attribution 4.0 International License](http://creativecommons.org/licenses/by/4.0). Please refer to the ELISA Technical Charter section 7 subsection iv. for details.
- The discussions in these meetings are exploratory. The opinions expressed by participants are not necessarily the policy of the companies.
- No recordings of working group meetings are permitted. Special provisions may be arranged for recording in advance with explicit consent of the participants.
- The kernel and LF Code of Conduct applies to all communication with this project
  - [Linux Foundation Code of Conduct](https://www.linuxfoundation.org/code-of-conduct/)
  - Linux [Contributor Covenant Code of Conduct](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/Documentation/process/code-of-conduct.rst)
  - Linux Kernel Contributor Covenant [Code of Conduct Interpretation](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/Documentation/process/code-of-conduct-interpretation.rst)

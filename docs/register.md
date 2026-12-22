<!--
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Document and information register

This document register shall help to find the information you are looking for. Documents are stored underneath the respective sub-project / folder. This gives an overview about all of them:

## Resources and papers

[AI agent guidance (AGENTS.md)](./../AGENTS.md)

[Resources about ELISA, journals and articles / publications](./resources.md)
[Landing page for various paper ideas](./survey/README.md)

- [Paper ideas in discussions](https://github.com/elisa-tech/wg-aerospace/discussions?discussions_q=is%3Aopen%20label%3Apublications)

## Events

[Upcoming/Recent Events](./events.md)

## Product profiles

[Envisioned product profiles from space and aerospace](./product-profiles.md)

- [GodelEDGE - Onboard Satellite AI Inference](./godeledge-product-profile.md)

## Aerospace Use Cases

[Aerospace Use Cases landing page](./Aerospace-Uses-Cases.md)

- [Aerospace Use Cases - Cabin Lights](./use-cases/use-case-cabin-lights.md)
- [Aerospace Use Cases - Cabin Lights using NASA cFS](./use-cases/use-case-cabin-lights-cfs.md)
- [Use-case related items in discussions](https://github.com/elisa-tech/wg-aerospace/discussions?discussions_q=is%3Aopen%20label%3Ause-case)

[Mixed Criticality](./mixed-criticality/xen-mixed-criticality-workshop.md)

- [Requirements](./mixed-criticality/xen-fusa-requirements.md)

## Demos (with respect to use-cases)

[Demos landing page](./../demos/Readme.md)

- [For users: Demo environment and dependencies](./../demos/docs/EnvSetup.md)
- [For developers: Environment setup](./../demos/docs/Development.md)
  - [Specific: Build The Core Flight System (cFS)](./../demos/docs/Build-cFS.md)
  - [Specific: Modify Root-FS CPIO](./../demos/docs/ModifyRootfsCpio.md)
  - [Specific: Environment building notes](./../demos/env/Readme.md)

[Copilot landing page](./../demos/copilot/Readme.md)

- [Copilot native test app and Copilot walk through](./../demos/copilot/BasicDemo.md)
- [Copilot embedded demo](./../demos/copilot/EmbeddedDemo.md)

[AvioNix Demo](./../demos/AvioNix-demo/README.md)

- [How to measure Kernel SLoC impact of Kernel config changes](./../demos/AvioNix-demo/NixBasedKernelConfig.md)
- ELISA Seminar: [AvioNix - Infrastructure as Code for Linux in Avionics](https://elisa.tech/event/elisa-seminar-avionix-infrastructure-as-code-for-linux-in-avionics/) (Erin + Wanja, June 23 2026)
  - [Video recording](https://youtu.be/D8H4dBtKCYM)

## Software minimization

[Software Minimization walkthrough](./SoftwareMinimization.md)

- [Hello Init (Practice)](./minimal-linux/HelloInit.md)
  - [Hello Init Artifacts & Dockerfiles](./minimal-linux/hello-init/README.md)
- [Hello cFS (minimization applied to NASA cFS) (ARM64)](./minimal-linux/HelloCFS.md)
  - [Hello cFS Artifacts & Dockerfiles (ARM64)](./minimal-linux/hello-cfs/README.md)
- [Hello cFS (minimization applied to NASA cFS) (RV64)](./minimal-linux/HelloCFS-RV64.md)
  - [Hello cFS Artifacts & Dockerfiles (RV64)](./minimal-linux/hello-cfs/rv64/README.md)
- [Hello cFS architecture comparison](./minimal-linux/HelloCFS-ArchitectureComparison.md)
- [Minimal Kernel Config Analysis (vs Boeing/LFSCS configs)](./minimal-linux/KernelConfigAnalysis.md)
- [Measuring Linux Kernel Complexity](./minimal-linux/KernelComplexity.md)
- [Certification Progression](./minimal-linux/CertificationProgression.md)

## Seminars, talks, and blog posts

- ELISA Seminar: [AvioNix - Infrastructure as Code for Linux in Avionics](https://elisa.tech/event/elisa-seminar-avionix-infrastructure-as-code-for-linux-in-avionics/) (June 23 2026) -> [recording](https://youtu.be/D8H4dBtKCYM)
- ELISA Seminar: [Functional safety with Xen, Zephyr and Linux for avionics, automotive and industrial](https://elisa.tech/event/elisa-seminar-functional-safety-with-xen-zephyr-and-linux-for-avionics-automotive-and-industrial/)
- ELISA Seminar: [Xen Safety Certification: progress so far and plans for the future](https://elisa.tech/event/elisa-seminar-xen-safety-certification-progress-so-far-and-plans-for-the-future/)
- ELISA Blog: [Letting Linux Fly: First Steps Towards Using Linux in Flight](https://elisa.tech/blog/2026/08/12/letting-linux-fly-first-steps-towards-using-linux-in-flight/) (Aug 12 2026)
- Tutorial: [Creating a cFS Yocto Recipe](https://zoom.us/rec/share/8oE0FJthqmxsqYm4khGJdDX269hsvoM4LfVuL_A9U2iS1LMAxyOdwBY360F4OVtY.-JLKFbH7SVXogUv-)
- Tutorial: [Building a Space-Grade Linux Yocto SDK to build the NASA core Flight System (cFS)](https://zoom.us/rec/share/B-nLzfFuneYYuMLMwOlYF_OXa-i3en601sSZECiwKgX3kuEjHuubYJFyUYkmOU2U.EOiGmp0fSV-Tsd_W) (Aug 24 2026)
- Tutorial: [Running the basic demo on the devcontainer environment (x86 and ARM) as a new working group user](https://zoom.us/rec/share/jxXBRJHcQS7li5R4HlNIGs8dW3z3RMTuHRdShJPXdSqZEdHtFohPr2Rmfh0ZcZHw.wvKog8hNVoWxjLPI) (Sep 4 2026)

## Embedded environments (with respect to use-cases)

[Embedded environments landing page](./../demos/docs/embedded-environments/Readme.md)

- [Stand-alone embedded environments](./../demos/docs/embedded-environments/Standalone.md)
- [Mixed functions embedded environments](./../demos/docs/embedded-environments/MixedFunctions.md)
- Host Dependencies (e.g., environment demos run on)
  - [Container building](./../demos/env/Readme.md)
  - [Host system testing](./../demos/env/test/host-ubuntu/README.md)

# Context: MaxCoverageMultiSuite.md Dockerfile conversion and verification

Date: 2026-11-12. Repo: `/home/vy183f/build/wg-aerospace`.
Work branch: `mlw/sort-kernel-min-work`. As of 2026-11-15 the changes are in the
working tree, uncommitted (the 2026-11-12 stash was popped; `git stash list` now
shows two unrelated entries, `pr-257` and `mlw/minutes`). Nothing is committed.

## Request

Verify `docs/minimal-linux/MaxCoverageMultiSuite.md` by editing instructions and
related files, using `TestingSteeringNotes.md`. First convert it to the
Dockerfile approach used by `HelloInit.md` on `develop-kernel-minimization`.

## Files changed (all under docs/minimal-linux/)

- `MaxCoverageMultiSuite.md` - restructured: Prerequisites and Environment
  (build-args table, debug shell, bind mount); Sections 3-5 became Build/Test/Measure
  (3 = GCOV kernel build, 4 = rootfs + multi-stage boot, 5 = checkpoint
  extraction + differential analysis); inline init.c / reconstruct / diff / audit
  code replaced by links to `max-coverage/` files; new "8.0 Step 1 Build, Test,
  Measure"; tables in Sections 6, 7.3, 8, 8.1, 9.2, 10 re-recorded from Docker runs.
- `TestingSteeringNotes.md` - Section 4 anchors updated, new pass-criteria
  table for the Dockerized run, timings, Section 8 retitled "for by-hand".
- `max-coverage/Dockerfile.step0-gcov-baseline`, `Dockerfile.step1-gcov-pruned`:
  - `SHELL ["/bin/bash","-o","pipefail","-c"]` (pipes into `tee` had masked
    diff_gcov.py / reconstruct failures)
  - `find | grep -q` library check replaced by `[ -n "$(find ... -print -quit)" ]`
  - `COPY docs/minimal-linux/max-coverage /workspace/src` moved after kernel build
    (script edits no longer invalidate kernel layers)
  - QEMU run now stops at the final harness line (poll log), 20 min `timeout`
    backstop, wall time in `/workspace/qemu-seconds.txt`, "Guest run time" in metrics
  - runs `subsystem_table.py` -> `/workspace/subsystem-table.md`
- `max-coverage/subsystem_table.py` (new) - per-subsystem partition of the
  cumulative stage coverage; raises if rows do not sum to totals.
- `max-coverage/README.md` - lists the new script.

## Verification results (Docker, base ubuntu:24.04, GCC 13.3.0, QEMU 8.2.2, Go 1.26.0)

Run 1: `--no-cache`, both steps in parallel, old 20-min guest: 27 min each.
Run 2: after Dockerfile edits, warm kernel layers: 11.5 min (step 0), 10.7 min (step 1);
guest run 531 s / 475 s.

Exact (reproducible) quantities:

- Step 0: DWARF SLOC 164,992; Image 7,596,040 B; denominator 205,463; 609 gcov units per stage.
- Step 1: DWARF SLOC 146,810; Image 6,756,360 B; denominator 183,582.

Run-to-run varying (workload timing): Step 0 final numerator 92,861-93,104 across four
runs (about 45.2%); Step 1 final coverage 49.91-49.97%. Run 2 stage numerators
(step 0): 67,150 / 74,792 / 92,800 / 92,861.

Harness outcome: HARNESS INCOMPLETE. traversal and Syzkaller `status=0`; stress-ng
classes os/scheduler/filesystem/interrupt exit 2 (status 512), memory exit 3 (768).
Syzkaller trace all `errno=0` except call 10 (mlock, ENOMEM=12) and call 15
(malformed execveat, ENOEXEC=8).

## Defects found in the original doc/Dockerfiles

1. No `pipefail`: failing `diff_gcov.py | tee` did not fail the build.
2. `COPY` before kernel build invalidated kernel cache on any script edit.
3. Guest never exits (init idles), so every build burned the full 20 min.
4. Section 8 pruned figures (149,102 SLOC / 6,901,768 B) were hand-run values;
   Dockerfile gives 146,810 / 6,756,360 B.
5. `-d RT_MUTEXES` is ignored because `config FUTEX` has `imply RT_MUTEXES`
   (not "another symbol selects"); `-d FUTEX` is the only way to drop PI futex.
6. Locking self-test prints `239 out of 359 testcases failed, as expected`
   (DEBUG_LOCKING_API_SELFTESTS=y with PROVE_LOCKING=n); not a regression.
7. `INPUT_MOUSE` and `HID_SUPPORT` print `undef` (not `n`) after the prune.
8. Section 6 per-subsystem table was not reproducible by any shipped script.
9. `run_maxcoverage.sh` is an unpinned duplicate pipeline; not re-run.

## Lint

super-linter v8.7.0 on a throwaway clone (per TestingSteeringNotes Section 1):
clean (exit 0). Prettier and black reformatting from fix mode was copied back.

## Not verified / caveats

- Cold-build time with the early-stop change (about 16-17 min) is an estimate.
- Interactive `docker run -it ... qemu` commands tested only non-interactively.
- `run_maxcoverage.sh` not re-run. Section 9.1 recipe remains unmeasured.

## Leftovers

- Local images: `maxcov-step0`, `maxcov-step1` (~4.5 GB each); also existing
  `kminreview/maxcov-step*`. Remove with `docker rmi maxcov-step0 maxcov-step1`.
- Temporary dirs under ~/build (maxcov-run\*, lint-scratch) were removed.

## Follow-up: HelloCFS.md verification on develop-kernel-minimization (2026-11-12)

Branch checked out: `develop-kernel-minimization` (801c75d), clean tree; work branch changes remain in stash@{0}.
`--no-cache` builds of `Dockerfile.step0-cfs-baseline` and `Dockerfile.step1-cfs-prune` (hellocfs-step0/1):
both exit 0 in 260 s (parallel). Every recorded number reproduced: kernel DWARF 203,682; compiled 538,768
(801 files); Image 4,562,952 B; cFS DWARF 31,342; compiled 74,480 (434 files); static ELF 2,696,256 B;
stripped 911,232 B. Only differences: Image.gz 1,865,174 vs 1,865,171 and initramfs 1,018,586 vs 1,018,578
(timestamps in gzip). 60 s QEMU boot: Run /init, 12/12 expected log items, OPERATIONAL, `Stop FLYWHEEL`, no panic.
Findings: Step 1 Dockerfile is an unpruned copy of Step 0 (identical metrics), so HelloCFS 4.x and the
5.2 "Record" row are placeholders; HelloCFS bind-mount example lacks `--user` (HelloInit has it).
mlw/sort-kernel-min-work's HelloCFS.md/hello-cfs Dockerfiles are a scaffold (core-cfs.c banner, no real cFS
build) and regress vs the develop branch's real static cFS build.
Leftover images: hellocfs-step0, hellocfs-step1.

## Follow-up: gaps closed so the method applies to Hello cFS (2026-11-15)

Goal: whole-kernel GCOV coverage while cFS runs, using the max-coverage method.
"kcov" in the request was read as whole-kernel coverage (GCOV, as in
MaxCoverageMultiSuite.md), not per-task KCOV.

Gaps that blocked reuse, and what was done (all under `max-coverage/`):

- Checkpoint needed a shell, `find`, `tar`, `gzip`, `base64` in the rootfs. New
  `gcov_checkpoint.h` emits the same marker-framed base64 using only
  open/read/write. Verified on the existing GCOV kernel: 609 units, valid tar,
  5 s dump, and a synthetic 134-character path (ustar prefix split) read by GNU
  tar and Python.
- Stage names were hard-coded. `diff_gcov.py` and `subsystem_table.py` now read
  `MAXCOV_STAGES`. Default output verified identical to the recorded
  `maxcov-step0` run (`coverage-progression.txt`, `subsystem-table.md`).
- No way to say which kernel code a phase adds. New `stage_delta.py` (per-file
  new lines between two stages; also compares one stage across two runs).
- Harness lifecycle cost was attributed to the workload. `init-cfs-gcov.c`
  adds a process-control stage (`cmdUtil --help` through a pipe) before cFS.
  Effect: `kernel/exit.c` 375, `fs/pipe.c` 369 and `fs/exec.c` 104 lines land in
  stage 1, not in the cFS startup delta (confirmed absent from stage 1 to 2).
  A first run without the control stage attributed 7,266 lines to startup;
  with it, 4,726.
- No pass gate for a flight workload. `cfs-expected-log.txt` (fixed strings)
  fails the build; commands are confirmed by application events and by finding
  `es_apps.dat` / `sb_route.dat` after the last checkpoint.
- Two guessed command codes were wrong on the first run (ES Query All is 9, not
  8; ES rejected it with "Invalid msg length"). Fixed from
  `default_cfe_es_fcncode_values.h`. Query All and SB routing events are DEBUG
  type and not printed, which is why the output files are the check.

New: `Dockerfile.cfs-gcov` (image `maxcov-cfs`, `maxcov-cfs-r2`), `init-cfs-gcov.c`,
`gcov_checkpoint.h`, `cfs-expected-log.txt`, `stage_delta.py`. Docs: new
MaxCoverageMultiSuite.md Section 11 (References is now Section 12), new
TestingSteeringNotes.md Section 4.1, `max-coverage/README.md`.

Results (Docker, same toolchain as above; Section 11.3 has the full tables):

- DWARF 248,641; Image 10,248,200 B; denominator 310,619; guest run 65-70 s;
  whole build with warm kernel and cFS layers about 2 min.
- Cumulative, run 1: 61,737 / 65,389 / 70,115 / 70,116 / 73,528 (19.88% to
  23.67%). cFS over the control stage: 8,139 lines in 217 files, led by
  `net/ipv4/udp.c` 615, `net/core/dev.c` 373, `ipc/mqueue.c` 327.
- Run-to-run noise: runs 1 and 2 (same binary) differ by at most 57 lines
  gained and 39 lost per stage, in 6 to 11 files (workqueue, timekeeping,
  rhashtable, sched/core). Run 3 (final rebuild) is 172 to 218 lines higher in
  every stage, with 132 of the difference in `kernel/locking/mutex.c` (contended-mutex path).
  An early two-run "noise floor of 60 lines" was too tight; 200 lines or any
  locking/sched/time-only difference should be treated as noise.

Not done or not verified:

- Per-application attribution (needs one boot per `cfe_es_startup.scr` variant,
  or KCOV in app threads). Only `sch_lab`, `ci_lab`, `to_lab`, `sample_app` and
  two libraries are started; `cf`, `hs`, `md`, `cs`, `fm`, `lc`, `sc`, `ds`,
  `hk` are linked but not run.
- cFS runs as a child here, not PID 1 as in HelloCFS.md; not compared.
- Consumer mapping in Section 11.3 (which cFS feature caused which file) is
  inferred, not traced. The `icmp.c` cause (telemetry to a port with no
  listener) is a hypothesis.
- `init-maxcoverage.c` (Alpine harness) still uses the shell emitter; not
  switched, to keep its recorded tables valid.
- Still open from the first pass: cold-build time with early stop, interactive
  `docker run -it` commands, `run_maxcoverage.sh` (unpinned duplicate pipeline),
  Section 9.1 recipe, and the HelloCFS Step 1 prune Dockerfile that is an
  unpruned copy of Step 0.
- HelloCFS.md on `develop-kernel-minimization` is where the real cFS build lives;
  this branch's `hello-cfs/` is a scaffold. `Dockerfile.cfs-gcov` carries its own
  copy of the cFS build recipe (from develop `Dockerfile.step0-cfs-baseline`) so
  it does not depend on that branch. Reconcile when the branches merge.
- Leftover images: `maxcov-cfs`, `maxcov-cfs-r2` (4.3 GB each).

## Rebase onto origin/main (2026-11-15)

`mlw/sort-kernel-min-work` was rebuilt on `origin/main` (14d8030) as two commits:
the max-coverage walkthrough and cFS GCOV workload, then the Mermaid diagrams.
A history replay conflicted on every early commit, because upstream squash-merged
the earlier drafts in #168, so the 17 old commits were squashed. They are kept on
`mlw/sort-kernel-min-work-pre-rebase` (tip febc2d1). Upstream's hello-init,
hello-cfs and HelloCFS.md were kept as they are on main; only link edits in
HelloInit.md, SoftwareMinimization.md and register.md were carried over.
TestingSteeringNotes.md Section 3 was rewritten for the real cFS build, with
criteria checked against `--no-cache` builds of main (hellocfs images rebuilt
2026-11-15; the older local `hellocfs-step0` image did not match the doc).

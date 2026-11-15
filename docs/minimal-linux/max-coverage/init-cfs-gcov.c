/* SPDX-License-Identifier: CC-BY-SA-4.0 */
/*
 * PID 1 harness that measures whole-kernel GCOV coverage while NASA cFS runs.
 *
 * It is the cFS counterpart of init-maxcoverage.c. cFS runs as a child instead
 * of as PID 1 so the harness can take GCOV checkpoints between workload
 * phases; the phase boundaries are the stages that diff_gcov.py reports:
 *
 *   STAGE0_HARNESS         mounts and loopback bring-up only (no cFS yet)
 *   STAGE1_PROCESS_CONTROL fork, exec, pipe, exit and wait of a trivial child
 *   STAGE2_CFE_STARTUP     cFE core services and apps started, OPERATIONAL
 *   STAGE3_STEADY_STATE    scheduler-driven periodic traffic, no commands
 *   STAGE4_GROUND_COMMANDS UDP commands to the cFE services and apps
 *
 * Stages 0 and 1 are the harness footprint. Stage 1 is a control: it runs
 * `cmdUtil --help` the same way the harness later runs cFS (fork, exec,
 * stdout through a pipe, drain, wait), so kernel lines reached only because
 * the harness launches and reaps processes are already counted before cFS
 * exists. The deltas of stages 2 to 4 over stage 1 are then cFS (and, in
 * stage 4, the UDP send side of the ground client). cFS stdout goes through a
 * pipe so the harness can wait for log lines instead of sleeping blindly.
 *
 * The checkpoint emitter is shell-free (gcov_checkpoint.h), so the rootfs
 * needs only /init (this program), /core-cpu1, /cf, /bin/cmdUtil, /tmp and
 * /dev/shm.
 */
#define _GNU_SOURCE /* F_SETPIPE_SZ, nftw */
#include <errno.h>
#include <fcntl.h>
#include <ftw.h>
#include <net/if.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

/* cpplint wants two spaces before a trailing comment and clang-format one;
   clang-format is switched off for the lines that need a trailing comment. */
// clang-format off
#include "gcov_checkpoint.h"  // NOLINT(build/include_subdir): same directory
// clang-format on

#define CFS_BINARY "/core-cpu1"
#define CMDUTIL_BINARY "/bin/cmdUtil"
#define STARTUP_TIMEOUT_MS 120000
#define STARTUP_SETTLE_MS 5000
#define STEADY_STATE_MS 10000
#define COMMAND_TIMEOUT_S 20
#define COMMAND_SETTLE_MS 3000
#define CONTROL_TIMEOUT_MS 10000
#define SCAN_WINDOW 4096

/* A child whose stdout and stderr are read through a pipe. */
struct piped {
  pid_t pid;
  int fd;
};

static struct piped cfs; /* the running cFS process */
static char scan[SCAN_WINDOW + 1];
static size_t scan_len;

static long now_ms(void) {
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return ts.tv_sec * 1000L + ts.tv_nsec / 1000000L;
}

/*
 * Echo a child's output to the console for up to timeout_ms. Returns 1 as soon
 * as the pattern appears (if one is given), 0 when the time elapses, -1 if the
 * child closed its output (it exited).
 */
static int pump(const struct piped *child, int timeout_ms,
                const char *pattern) {
  long deadline = now_ms() + timeout_ms;
  for (;;) {
    long left = deadline - now_ms();
    struct pollfd pfd = {.fd = child->fd, .events = POLLIN};
    char chunk[1024];
    ssize_t n;
    if (left <= 0)
      return 0;
    if (poll(&pfd, 1, left > 200 ? 200 : (int)left) < 0 && errno != EINTR)
      return -1;
    if (!(pfd.revents & (POLLIN | POLLHUP)))
      continue;
    n = read(child->fd, chunk, sizeof(chunk));
    if (n == 0)
      return -1;
    if (n < 0) {
      if (errno == EAGAIN || errno == EINTR)
        continue;
      return -1;
    }
    (void)!write(STDOUT_FILENO, chunk, (size_t)n);
    if (scan_len + (size_t)n > SCAN_WINDOW) {
      size_t keep = SCAN_WINDOW / 2;
      memmove(scan, scan + scan_len - keep, keep);
      scan_len = keep;
    }
    memcpy(scan + scan_len, chunk, (size_t)n);
    scan_len += (size_t)n;
    scan[scan_len] = '\0';
    if (pattern && strstr(scan, pattern))
      return 1;
  }
}

static int bring_up_loopback(void) {
  struct ifreq ifr;
  int sock = socket(AF_INET, SOCK_DGRAM, 0);
  if (sock < 0) {
    perror("socket");
    return 1;
  }
  memset(&ifr, 0, sizeof(ifr));
  strncpy(ifr.ifr_name, "lo", IFNAMSIZ - 1);
  if (ioctl(sock, SIOCGIFFLAGS, &ifr) != 0) {
    perror("SIOCGIFFLAGS lo");
    close(sock);
    return 1;
  }
  ifr.ifr_flags |= IFF_UP | IFF_RUNNING;
  if (ioctl(sock, SIOCSIFFLAGS, &ifr) != 0) {
    perror("SIOCSIFFLAGS lo");
    close(sock);
    return 1;
  }
  close(sock);
  return 0;
}

static int spawn_piped(struct piped *child, char *const argv[]) {
  int fds[2];
  if (pipe(fds) != 0) {
    perror("pipe");
    return 1;
  }
  /* Keep the child from blocking on a full pipe while a checkpoint is emitted.
   */
  (void)fcntl(fds[0], F_SETPIPE_SZ, 1 << 20);
  scan_len = 0;
  scan[0] = '\0';
  child->pid = fork();
  if (child->pid < 0) {
    perror("fork");
    return 1;
  }
  if (child->pid == 0) {
    close(fds[0]);
    dup2(fds[1], STDOUT_FILENO);
    dup2(fds[1], STDERR_FILENO);
    close(fds[1]);
    if (chdir("/") != 0)
      _exit(127);
    execv(argv[0], argv);
    perror(argv[0]);
    _exit(127);
  }
  close(fds[1]);
  child->fd = fds[0];
  return 0;
}

/* Stage 1 control: a trivial child run exactly like cFS is run later. */
static int run_process_control(void) {
  char *argv[] = {CMDUTIL_BINARY, "--help", NULL};
  struct piped child;
  int status = 0;
  if (spawn_piped(&child, argv) != 0)
    return 1;
  /* The child prints a short usage text and exits; EOF ends the drain. */
  if (pump(&child, CONTROL_TIMEOUT_MS, NULL) == 0) {
    fprintf(stderr, "WATCHDOG: process control exceeded %d ms\n",
            CONTROL_TIMEOUT_MS);
    kill(child.pid, SIGKILL);
  }
  close(child.fd);
  if (waitpid(child.pid, &status, 0) < 0 || !WIFEXITED(status) ||
      WEXITSTATUS(status) != 0) {
    fprintf(stderr, "CHILD process control: status=%d FAILED\n", status);
    return 1;
  }
  fprintf(stderr, "CHILD process control: status=%d OK\n", status);
  return 0;
}

struct ground_cmd {
  const char *label;
  const char *pktid;
  const char *cmdcode;
  const char *extra; /* one optional cmdUtil payload argument */
};

/* cFS Draco default message IDs (CPU1 command base 0x1800) and function codes.
 */
static const struct ground_cmd ground_cmds[] = {
    {"ES NOOP", "0x1806", "0", NULL},
    {"EVS NOOP", "0x1801", "0", NULL},
    {"SB NOOP", "0x1803", "0", NULL},
    {"TBL NOOP", "0x1804", "0", NULL},
    {"TIME NOOP", "0x1805", "0", NULL},
    {"ES Query All Apps", "0x1806", "9", "--string=64:/ram/es_apps.dat"},
    {"SB Send Stats", "0x1803", "2", NULL},
    {"SB Write Routing Info", "0x1803", "3", "--string=64:/ram/sb_route.dat"},
    {"CI_LAB NOOP", "0x1884", "0", NULL},
    {"SAMPLE_APP NOOP", "0x1882", "0", NULL},
    {"TO_LAB NOOP", "0x1880", "0", NULL},
    {"TO_LAB Enable Output", "0x1880", "6", "--string=17:127.0.0.1"},
};

static int send_command(const struct ground_cmd *cmd) {
  char pktid[64], code[64];
  char *argv[8];
  int argc = 0;
  pid_t pid;
  long deadline;
  snprintf(pktid, sizeof(pktid), "--pktid=%s", cmd->pktid);
  snprintf(code, sizeof(code), "--cmdcode=%s", cmd->cmdcode);
  argv[argc++] = CMDUTIL_BINARY;
  argv[argc++] = "--host=127.0.0.1";
  argv[argc++] = "--port=1234";
  argv[argc++] = pktid;
  argv[argc++] = code;
  if (cmd->extra)
    argv[argc++] = (char *)cmd->extra;
  argv[argc] = NULL;
  printf("HARNESS COMMAND: %s\n", cmd->label);
  pid = fork();
  if (pid < 0) {
    perror("fork");
    return 1;
  }
  if (pid == 0) {
    execv(argv[0], argv);
    perror(argv[0]);
    _exit(127);
  }
  deadline = now_ms() + COMMAND_TIMEOUT_S * 1000L;
  for (;;) {
    int status;
    pid_t done = waitpid(pid, &status, WNOHANG);
    if (done == pid) {
      int ok = WIFEXITED(status) && WEXITSTATUS(status) == 0;
      fprintf(stderr, "CHILD %s: status=%d %s\n", cmd->label, status,
              ok ? "OK" : "FAILED");
      return !ok;
    }
    if (done < 0 && errno != EINTR) {
      perror("waitpid");
      return 1;
    }
    if (now_ms() > deadline) {
      fprintf(stderr, "WATCHDOG: %s exceeded %d seconds\n", cmd->label,
              COMMAND_TIMEOUT_S);
      kill(pid, SIGKILL);
      waitpid(pid, &status, 0);
      return 1;
    }
    if (pump(&cfs, 100, NULL) < 0)
      return 1;
  }
}

/*
 * Confirm the file-writing ground commands produced their output. The checks
 * run after the last checkpoint, so they are not part of any stage.
 */
static int report_file(const char *path, const struct stat *st, int type,
                       struct FTW *ftw) {
  static const char *const wanted[] = {"es_apps.dat", "sb_route.dat"};
  size_t i;
  (void)ftw;
  if (type != FTW_F)
    return 0;
  for (i = 0; i < sizeof(wanted) / sizeof(wanted[0]); i++) {
    size_t plen = strlen(path), wlen = strlen(wanted[i]);
    if (plen >= wlen && !strcmp(path + plen - wlen, wanted[i]))
      printf("HARNESS FILE: %s %lld bytes\n", wanted[i],
             (long long)st->st_size);
  }
  return 0;
}

static void verify_outputs(void) {
  /* OSAL backs the volatile /ram volume with the first of these directories. */
  nftw("/dev/shm", report_file, 8, FTW_PHYS);
  nftw("/tmp", report_file, 8, FTW_PHYS);
}

static void attach_console(void) {
  int fd = open("/dev/console", O_RDWR);
  if (fd < 0)
    return;
  dup2(fd, STDIN_FILENO);
  dup2(fd, STDOUT_FILENO);
  dup2(fd, STDERR_FILENO);
  if (fd > STDERR_FILENO)
    close(fd);
}

int main(void) {
  int failures = 0;
  int rc;
  size_t i;

  if (mount("devtmpfs", "/dev", "devtmpfs", 0, NULL) != 0)
    perror("mount /dev"), failures++;
  attach_console();
  setvbuf(stdout, NULL, _IONBF, 0);
  if (mount("proc", "/proc", "proc", 0, NULL) != 0)
    perror("mount /proc"), failures++;
  if (mount("sysfs", "/sys", "sysfs", 0, NULL) != 0)
    perror("mount /sys"), failures++;
  if (mount("debugfs", "/sys/kernel/debug", "debugfs", 0, NULL) != 0)
    perror("mount /sys/kernel/debug"), failures++;
  failures += bring_up_loopback();

  /* Stage 0: harness only, before any child exists. */
  puts("=== Stage 0: harness footprint (no cFS) ===");
  failures += gcov_checkpoint("STAGE0_HARNESS");

  /* Stage 1: control for process lifecycle and pipe use, still no cFS. */
  puts("=== Stage 1: process control (cmdUtil --help through a pipe) ===");
  failures += run_process_control();
  failures += gcov_checkpoint("STAGE1_PROCESS_CONTROL");

  /* Stage 2: cFE core services and applications up to OPERATIONAL. */
  puts("=== Stage 2: starting cFS ===");
  {
    char *cfs_argv[] = {CFS_BINARY, NULL};
    if (spawn_piped(&cfs, cfs_argv) != 0)
      return 1;
  }
  rc = pump(&cfs, STARTUP_TIMEOUT_MS, "OPERATIONAL state");
  if (rc != 1) {
    fprintf(stderr, "FAILED: cFS did not reach OPERATIONAL (rc=%d)\n", rc);
    failures++;
  }
  if (pump(&cfs, STARTUP_SETTLE_MS, NULL) < 0) {
    fprintf(stderr, "FAILED: cFS exited during startup\n");
    failures++;
  }
  failures += gcov_checkpoint("STAGE2_CFE_STARTUP");

  /* Stage 3: scheduler-driven periodic traffic with no ground commands. */
  puts("=== Stage 3: steady state, no commands ===");
  if (pump(&cfs, STEADY_STATE_MS, NULL) < 0) {
    fprintf(stderr, "FAILED: cFS exited in steady state\n");
    failures++;
  }
  failures += gcov_checkpoint("STAGE3_STEADY_STATE");

  /* Stage 4: ground commands over UDP to CI_LAB. */
  puts("=== Stage 4: ground commands over UDP ===");
  for (i = 0; i < sizeof(ground_cmds) / sizeof(ground_cmds[0]); i++)
    failures += send_command(&ground_cmds[i]);
  if (pump(&cfs, COMMAND_SETTLE_MS, NULL) < 0) {
    fprintf(stderr, "FAILED: cFS exited after commands\n");
    failures++;
  }
  failures += gcov_checkpoint("STAGE4_GROUND_COMMANDS");
  verify_outputs();

  puts(failures ? "=== CFS HARNESS INCOMPLETE ==="
                : "=== All cFS stages complete ===");
  for (;;) {
    if (pump(&cfs, 1000, NULL) < 0)
      pause(); /* cFS output closed; nothing left to drain */
  }
  return 0;
}

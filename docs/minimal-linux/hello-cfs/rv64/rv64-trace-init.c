/*
 * SPDX-License-Identifier: MIT
 *
 * RV64 initramfs launcher for cFS syscall discovery.
 *
 * The launcher mounts tracefs, forks a collector before enabling event-fork,
 * filters raw_syscalls:sys_enter to PID 1 and descendants, then execs the
 * original /init cFS executable. The collector is outside the event PID set.
 */
#define _GNU_SOURCE

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

extern char **environ;

#ifndef TRACE_GUEST_SECONDS
#define TRACE_GUEST_SECONDS 30
#endif

#define TRACEFS_PATH "/sys/kernel/tracing"
#define TRACE_BEGIN "\n========== FTRACE SYSCALL TRACE BEGIN ==========\n"
#define TRACE_END "\n========== TRACEPOINT_DUMP_COMPLETE ==========\n"

static int write_all(int fd, const void *buffer, size_t length)
{
    const char *cursor = buffer;

    while (length > 0) {
        ssize_t written = write(fd, cursor, length);

        if (written < 0 && errno == EINTR)
            continue;
        if (written <= 0)
            return -1;

        cursor += written;
        length -= (size_t)written;
    }

    return 0;
}

static int write_trace_control(const char *relative_path, const char *value)
{
    char path[256];
    int fd;
    int result;
    int saved_errno;

    if (snprintf(path, sizeof(path), "%s/%s", TRACEFS_PATH,
                 relative_path) >= (int)sizeof(path)) {
        errno = ENAMETOOLONG;
        return -1;
    }

    fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0)
        return -1;

    result = write_all(fd, value, strlen(value));
    saved_errno = errno;
    (void)close(fd);
    errno = saved_errno;

    return result;
}

/* Clear the trace ring buffer using tracefs O_TRUNC. */
static int clear_trace_buffer(void)
{
    int fd = open(TRACEFS_PATH "/trace", O_WRONLY | O_TRUNC | O_CLOEXEC);

    if (fd < 0)
        return -1;

    return close(fd);
}

/*
 * Open tracing_on before enabling it. O_CLOEXEC ensures the descriptor is
 * closed by execve without adding a userspace close() syscall to the trace.
 */
static int enable_tracing_for_exec(void)
{
    int fd = open(TRACEFS_PATH "/tracing_on", O_WRONLY | O_CLOEXEC);

    if (fd < 0)
        return -1;

    if (write_all(fd, "1\n", 2) < 0) {
        int saved_errno = errno;
        (void)close(fd);
        errno = saved_errno;
        return -1;
    }

    return 0;
}

static void collector_child(void)
{
    struct timespec remaining = {
        .tv_sec = TRACE_GUEST_SECONDS,
        .tv_nsec = 0
    };
    int trace_fd;
    char buffer[16384];
    ssize_t bytes_read;

    while (nanosleep(&remaining, &remaining) < 0) {
        if (errno == EINTR)
            continue;
        perror("trace collector: nanosleep");
        _exit(2);
    }

    /* This task is excluded from set_event_pid, so its control syscalls are
     * not part of the cFS workload trace. */
    if (write_trace_control("tracing_on", "0\n") < 0) {
        perror("trace collector: disable tracing");
        _exit(3);
    }

    trace_fd = open(TRACEFS_PATH "/trace", O_RDONLY | O_CLOEXEC);
    if (trace_fd < 0) {
        perror("trace collector: open trace");
        _exit(4);
    }

    if (write_all(STDOUT_FILENO, TRACE_BEGIN, sizeof(TRACE_BEGIN) - 1) < 0) {
        perror("trace collector: write begin marker");
        close(trace_fd);
        _exit(5);
    }

    while ((bytes_read = read(trace_fd, buffer, sizeof(buffer))) > 0) {
        if (write_all(STDOUT_FILENO, buffer, (size_t)bytes_read) < 0) {
            perror("trace collector: write trace data");
            close(trace_fd);
            _exit(6);
        }
    }

    if (bytes_read < 0) {
        perror("trace collector: read trace");
        close(trace_fd);
        _exit(7);
    }

    close(trace_fd);

    if (write_all(STDOUT_FILENO, TRACE_END, sizeof(TRACE_END) - 1) < 0)
        _exit(8);

    _exit(0);
}

int main(void)
{
    pid_t collector;

    if (mkdir("/sys", 0755) < 0 && errno != EEXIST) {
        perror("trace launcher: mkdir /sys");
        return 1;
    }
    if (mkdir("/sys/kernel", 0755) < 0 && errno != EEXIST) {
        perror("trace launcher: mkdir /sys/kernel");
        return 1;
    }
    if (mkdir(TRACEFS_PATH, 0755) < 0 && errno != EEXIST) {
        perror("trace launcher: mkdir tracefs mountpoint");
        return 1;
    }

    if (mount("tracefs", TRACEFS_PATH, "tracefs", 0, NULL) < 0 &&
        errno != EBUSY) {
        perror("trace launcher: mount tracefs");
        return 1;
    }

    /* Stop tracing explicitly before configuring filters/events. This avoids
     * recording tracefs setup syscalls even if the kernel's initial tracing_on
     * state is enabled. Clear any stale records from the ring buffer as well. */
    if (write_trace_control("tracing_on", "0\n") < 0) {
        perror("trace launcher: disable tracing before setup");
        return 1;
    }
    if (clear_trace_buffer() < 0) {
        perror("trace launcher: clear trace buffer");
        return 1;
    }

    /* Fork before enabling event-fork so the collector is never added to the
     * PID filter. PID 1 remains this process and becomes cFS after execve. */
    collector = fork();
    if (collector < 0) {
        perror("trace launcher: fork collector");
        return 1;
    }

    if (collector == 0)
        collector_child();

    /* Mark the pre-exec PID 1 identity. The execve tracepoint should therefore
     * be attributable to cfs-launch-1; after exec, the task comm becomes init. */
    if (prctl(PR_SET_NAME, "cfs-launch", 0, 0, 0) < 0) {
        perror("trace launcher: prctl PR_SET_NAME");
        (void)kill(collector, SIGTERM);
        (void)waitpid(collector, NULL, 0);
        return 1;
    }

    if (write_trace_control("set_event_pid", "1\n") < 0 ||
        write_trace_control("options/event-fork", "1\n") < 0 ||
        write_trace_control("events/raw_syscalls/sys_enter/enable", "1\n") < 0) {
        perror("trace launcher: configure syscall tracing");
        (void)kill(collector, SIGTERM);
        (void)waitpid(collector, NULL, 0);
        return 1;
    }

    if (enable_tracing_for_exec() < 0) {
        perror("trace launcher: enable tracing");
        (void)kill(collector, SIGTERM);
        (void)waitpid(collector, NULL, 0);
        return 1;
    }

    /* Preserve PID 1 and the original static cFS executable. */
    {
        char *const argv[] = { "/init", NULL };
        execve("/init", argv, environ);
    }

    perror("trace launcher: execve /init");
    (void)kill(collector, SIGTERM);
    (void)waitpid(collector, NULL, 0);
    return 127;
}

/* SPDX-License-Identifier: CC-BY-SA-4.0 */
/*
 * Shell-free GCOV checkpoint emitter for a PID 1 test harness.
 *
 * gcov_checkpoint("NAME") walks /sys/kernel/debug/gcov, packs every *.gcda
 * counter file into an uncompressed ustar stream, and writes it to stdout as
 * base64 between ===GCOV_NAME_START=== and ===GCOV_NAME_END=== marker lines.
 * reconstruct_stage.py reads the decoded archive (tarfile detects the missing
 * compression), so the host-side pipeline is identical to the shell-based
 * emitter in init-maxcoverage.c.
 *
 * Why this exists: the original emitter shells out to find, tar, gzip and
 * base64, so the rootfs must carry a shell and BusyBox. A flight-style rootfs
 * (for example a static cFS binary) has none of those, and every fork, exec
 * and pipe the shell would perform lands in the coverage being measured. This
 * emitter only uses open, read, getdents and write.
 *
 * Include from one translation unit only; the functions are static.
 */
#ifndef DOCS_MINIMAL_LINUX_MAX_COVERAGE_GCOV_CHECKPOINT_H_
#define DOCS_MINIMAL_LINUX_MAX_COVERAGE_GCOV_CHECKPOINT_H_

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define GCOV_ROOT "/sys/kernel/debug/gcov"
#define GCOV_TAR_ROOT "sys/kernel/debug/gcov"
#define GCOV_PATH_MAX 1024
#define GCOV_OUT_BUF (1 << 16)

struct gcov_emit {
  unsigned char tail[3]; /* bytes not yet forming a base64 quantum */
  size_t tail_len;
  unsigned column; /* output characters on the current base64 line */
  char buf[GCOV_OUT_BUF];
  size_t len;
  uint64_t tar_bytes;
  unsigned units;
  int error;
};

static unsigned char *gcov_file_buf;
static size_t gcov_file_cap;

static void gcov_out_flush(struct gcov_emit *e) {
  size_t done = 0;
  while (done < e->len) {
    ssize_t n = write(STDOUT_FILENO, e->buf + done, e->len - done);
    if (n < 0) {
      if (errno == EINTR || errno == EAGAIN)
        continue;
      e->error = 1;
      break;
    }
    done += n;
  }
  e->len = 0;
}

static void gcov_out_char(struct gcov_emit *e, char c) {
  if (e->len == sizeof(e->buf))
    gcov_out_flush(e);
  e->buf[e->len++] = c;
}

static void gcov_b64_quantum(struct gcov_emit *e, const unsigned char *in,
                             size_t n) {
  static const char tbl[] =
      "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  uint32_t v = in[0];
  v <<= 16;
  if (n > 1)
    v |= in[1] << 8;
  if (n > 2)
    v |= in[2];
  gcov_out_char(e, tbl[(v >> 18) & 63]);
  gcov_out_char(e, tbl[(v >> 12) & 63]);
  gcov_out_char(e, n > 1 ? tbl[(v >> 6) & 63] : '=');
  gcov_out_char(e, n > 2 ? tbl[v & 63] : '=');
  e->column += 4;
  if (e->column >= 76) { /* same wrap as coreutils base64 */
    gcov_out_char(e, '\n');
    e->column = 0;
  }
}

static void gcov_emit_bytes(struct gcov_emit *e, const void *data, size_t n) {
  const unsigned char *p = data;
  e->tar_bytes += n;
  while (n > 0) {
    if (e->tail_len == 0 && n >= 3) {
      gcov_b64_quantum(e, p, 3);
      p += 3;
      n -= 3;
      continue;
    }
    e->tail[e->tail_len++] = *p++;
    n--;
    if (e->tail_len == 3) {
      gcov_b64_quantum(e, e->tail, 3);
      e->tail_len = 0;
    }
  }
}

static void gcov_emit_finish(struct gcov_emit *e) {
  if (e->tail_len > 0)
    gcov_b64_quantum(e, e->tail, e->tail_len);
  e->tail_len = 0;
  if (e->column != 0)
    gcov_out_char(e, '\n');
  e->column = 0;
  gcov_out_flush(e);
}

static void gcov_octal(unsigned char *dst, size_t width, uint64_t value) {
  /* width includes the trailing NUL */
  for (size_t i = width - 1; i-- > 0;) {
    dst[i] = '0' + (value & 7);
    value >>= 3;
  }
  dst[width - 1] = '\0';
}

static int gcov_tar_header(struct gcov_emit *e, const char *path,
                           uint64_t size) {
  unsigned char h[512];
  size_t len = strlen(path);
  const char *name = path;
  size_t prefix_len = 0;
  memset(h, 0, sizeof(h));
  if (len > 100) {
    /* ustar splits a long path at a '/' into prefix (<=155) and name (<=100) */
    size_t i = len;
    while (i-- > 0) {
      if (path[i] == '/' && i <= 155 && len - i - 1 <= 100) {
        prefix_len = i;
        name = path + i + 1;
        break;
      }
    }
    if (prefix_len == 0)
      return -1;
  }
  memcpy(h, name, strlen(name));
  gcov_octal(h + 100, 8, 0644);
  gcov_octal(h + 108, 8, 0);
  gcov_octal(h + 116, 8, 0);
  gcov_octal(h + 124, 12, size);
  gcov_octal(h + 136, 12, 0);
  memset(h + 148, ' ', 8);
  h[156] = '0';
  memcpy(h + 257, "ustar", 6);
  memcpy(h + 263, "00", 2);
  if (prefix_len > 0)
    memcpy(h + 345, path, prefix_len);
  unsigned sum = 0;
  for (size_t i = 0; i < sizeof(h); i++)
    sum += h[i];
  gcov_octal(h + 148, 7, sum);
  h[155] = ' ';
  gcov_emit_bytes(e, h, sizeof(h));
  return 0;
}

/* Read a whole debugfs file; its stat size is 0, so read until EOF. */
static int gcov_read_file(const char *path, size_t *out_len) {
  int fd = open(path, O_RDONLY);
  size_t len = 0;
  if (fd < 0)
    return -1;
  for (;;) {
    if (gcov_file_cap - len < 4096) {
      size_t cap = gcov_file_cap ? gcov_file_cap * 2 : 65536;
      unsigned char *grown = realloc(gcov_file_buf, cap);
      if (!grown) {
        close(fd);
        return -1;
      }
      gcov_file_buf = grown;
      gcov_file_cap = cap;
    }
    ssize_t n = read(fd, gcov_file_buf + len, gcov_file_cap - len);
    if (n < 0) {
      if (errno == EINTR)
        continue;
      close(fd);
      return -1;
    }
    if (n == 0)
      break;
    len += n;
  }
  close(fd);
  *out_len = len;
  return 0;
}

static int gcov_add_file(struct gcov_emit *e, const char *abs_path,
                         const char *tar_path) {
  static const unsigned char zeros[512];
  size_t len;
  if (gcov_read_file(abs_path, &len) != 0)
    return -1;
  if (gcov_tar_header(e, tar_path, len) != 0)
    return -1;
  gcov_emit_bytes(e, gcov_file_buf, len);
  if (len % 512)
    gcov_emit_bytes(e, zeros, 512 - len % 512);
  e->units++;
  return 0;
}

static int gcov_walk(struct gcov_emit *e, const char *abs_dir,
                     const char *tar_dir) {
  DIR *dir = opendir(abs_dir);
  struct dirent *ent;
  int failures = 0;
  if (!dir)
    return 1;
  while ((ent = readdir(dir)) != NULL) {
    char abs_path[GCOV_PATH_MAX], tar_path[GCOV_PATH_MAX];
    unsigned char type = ent->d_type;
    size_t nlen = strlen(ent->d_name);
    if (!strcmp(ent->d_name, ".") || !strcmp(ent->d_name, ".."))
      continue;
    if (snprintf(abs_path, GCOV_PATH_MAX, "%s/%s", abs_dir, ent->d_name) >=
            GCOV_PATH_MAX ||
        snprintf(tar_path, GCOV_PATH_MAX, "%s/%s", tar_dir, ent->d_name) >=
            GCOV_PATH_MAX) {
      failures++;
      continue;
    }
    if (type == DT_UNKNOWN) {
      struct stat st;
      if (lstat(abs_path, &st) == 0)
        type = S_ISDIR(st.st_mode) ? DT_DIR : S_ISREG(st.st_mode) ? DT_REG : 0;
    }
    if (type == DT_DIR) {
      failures += gcov_walk(e, abs_path, tar_path);
    } else if (type == DT_REG && nlen > 5 &&
               !strcmp(ent->d_name + nlen - 5, ".gcda")) {
      if (gcov_add_file(e, abs_path, tar_path) != 0)
        failures++;
    }
  }
  closedir(dir);
  return failures;
}

/* Returns 0 on success, nonzero if any unit could not be read or written. */
static int gcov_checkpoint(const char *stage) {
  static struct gcov_emit e;
  static const unsigned char zeros[1024];
  int failures;
  memset(&e, 0, sizeof(e));
  fflush(stdout);
  /* Marker lines start on a fresh line even if the console was mid-line. */
  dprintf(STDOUT_FILENO, "\n===GCOV_%s_START===\n", stage);
  failures = gcov_walk(&e, GCOV_ROOT, GCOV_TAR_ROOT);
  gcov_emit_bytes(&e, zeros, sizeof(zeros)); /* ustar end-of-archive */
  gcov_emit_finish(&e);
  dprintf(STDOUT_FILENO, "===GCOV_%s_END===\n", stage);
  dprintf(STDERR_FILENO, "GCOV checkpoint %s: %u units, %llu tar bytes%s\n",
          stage, e.units, (unsigned long long)e.tar_bytes,
          failures || e.error || e.units == 0 ? " FAILED" : "");
  return failures || e.error || e.units == 0;
}

// clang-format off
#endif  // DOCS_MINIMAL_LINUX_MAX_COVERAGE_GCOV_CHECKPOINT_H_
// clang-format on

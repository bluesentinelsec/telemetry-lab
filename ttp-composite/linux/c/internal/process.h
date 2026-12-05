#pragma once
#include "common.h"
static inline void copy_helper(int dst) {
    int src = open("/opt/coverage/helper", O_RDONLY); CHECK(src >= 0);
    char buf[16384]; ssize_t n;
    while ((n=read(src, buf, sizeof(buf))) > 0) write_all(dst, buf, (size_t)n);
    CHECK(n == 0); CHECK(close(src) == 0); CHECK(fchmod(dst, 0700) == 0);
}
static inline void execute_helper(const char *path, int memfd) {
    int fd = memfd ? memfd_create("lab-helper", 0) :
        open(path, O_WRONLY | O_CREAT | O_TRUNC, 0700);
    CHECK(fd >= 0); copy_helper(fd);
    if (!memfd) CHECK(close(fd) == 0);
    int pipefd[2]; CHECK(pipe(pipefd) == 0);
    pid_t pid = fork(); CHECK(pid >= 0);
    if (pid == 0) {
        close(pipefd[0]); CHECK(dup2(pipefd[1], STDOUT_FILENO) >= 0); close(pipefd[1]);
        char *args[] = {memfd ? "lab-helper" : (char *)path, NULL};
        if (memfd) fexecve(fd, args, environ); else execve(path, args, environ);
        _exit(127);
    }
    CHECK(close(pipefd[1]) == 0);
    char buf[64] = {0}; ssize_t n = read(pipefd[0], buf, sizeof(buf)-1);
    CHECK(n > 0 && strstr(buf, "HELPER_OK\n") != NULL);
    CHECK(close(pipefd[0]) == 0); child_ok(pid);
    if (memfd) CHECK(close(fd) == 0); else CHECK(unlink(path) == 0);
}
static inline void trace_child(void) {
    pid_t pid=fork(); CHECK(pid >= 0);
    if (!pid) { for (;;) pause(); }
    CHECK(ptrace(PTRACE_ATTACH,pid,NULL,NULL) == 0);
    int status; CHECK(waitpid(pid,&status,0) == pid && WIFSTOPPED(status));
    CHECK(ptrace(PTRACE_DETACH,pid,NULL,NULL) == 0);
    CHECK(kill(pid,SIGTERM) == 0);
    CHECK(waitpid(pid,&status,0) == pid && WIFSIGNALED(status) && WTERMSIG(status) == SIGTERM);
}

/* Start a program as a child, optionally under another user and group ID (-1 keeps the
   caller's). stdin is /dev/null; stdout is captured into out. A close-on-exec pipe reports
   a failed exec, so a successful return proves the program image was executed. Returns
   the child's exit status; termination by a signal fails the case. */
static inline int spawn_program(const char *path, char *const argv[], int id, char *out, size_t outlen) {
    int err[2], o[2]; CHECK(pipe2(err, O_CLOEXEC) == 0); CHECK(pipe(o) == 0);
    pid_t pid = fork(); CHECK(pid >= 0);
    if (pid == 0) {
        close(err[0]); close(o[0]);
        int null = open("/dev/null", O_RDONLY), e;
        if (null < 0 || dup2(null, STDIN_FILENO) < 0 || dup2(o[1], STDOUT_FILENO) < 0) _exit(126);
        if (id >= 0 && (setgid((gid_t)id) != 0 || setuid((uid_t)id) != 0)) { e = errno; (void)!write(err[1], &e, sizeof e); _exit(126); }
        execve(path, argv, environ);
        e = errno; (void)!write(err[1], &e, sizeof e); _exit(127);
    }
    CHECK(close(err[1]) == 0); CHECK(close(o[1]) == 0);
    int e; CHECK(read(err[0], &e, sizeof e) == 0); CHECK(close(err[0]) == 0);
    size_t used = 0; ssize_t n;
    while (used + 1 < outlen && (n = read(o[0], out + used, outlen - 1 - used)) > 0) used += (size_t)n;
    out[used] = 0; CHECK(close(o[0]) == 0);
    int status; CHECK(waitpid(pid, &status, 0) == pid); CHECK(WIFEXITED(status));
    return WEXITSTATUS(status);
}
/* Run the fixed benign helper (or a runtime-staged copy of it) and require its output. */
static inline void run_helper(const char *path, char *const argv[]) {
    char out[64];
    CHECK(spawn_program(path, argv, -1, out, sizeof out) == 0);
    CHECK(strcmp(out, "HELPER_OK\n") == 0);
}

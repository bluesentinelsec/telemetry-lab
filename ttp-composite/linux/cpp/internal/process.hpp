#pragma once
#include "common.hpp"
static inline void copy_helper(int dst) {
    std::ifstream src("/opt/coverage/helper", std::ios::binary); CHECK(src.is_open());
    char buf[16384];
    while (src.read(buf, sizeof(buf)) || src.gcount())
        write_all(dst, buf, static_cast<size_t>(src.gcount()));
    CHECK(src.eof() && !src.bad()); src.clear(); src.close(); CHECK(!src.fail());
    CHECK(fchmod(dst, 0700) == 0);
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
        char *args[] = {const_cast<char *>(memfd ? "lab-helper" : path), nullptr};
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
   caller's). stdin is /dev/null; at most `limit` bytes of stdout are captured into out. A
   close-on-exec pipe reports a failed exec, so a successful return proves the program image
   was executed. Returns the child's exit status; termination by a signal fails the case.
   The C++ standard library has no process facility, so this uses POSIX fork/execve. */
static inline int spawn_program(const char *path, const char *const argv[], int id, std::string &out, size_t limit) {
    int err[2], o[2]; CHECK(pipe2(err, O_CLOEXEC) == 0); CHECK(pipe(o) == 0);
    pid_t pid = fork(); CHECK(pid >= 0);
    if (pid == 0) {
        close(err[0]); close(o[0]);
        int null = open("/dev/null", O_RDONLY), e;
        if (null < 0 || dup2(null, STDIN_FILENO) < 0 || dup2(o[1], STDOUT_FILENO) < 0) _exit(126);
        if (id >= 0 && (setgid(static_cast<gid_t>(id)) != 0 || setuid(static_cast<uid_t>(id)) != 0)) { e = errno; (void)!write(err[1], &e, sizeof e); _exit(126); }
        execve(path, const_cast<char *const *>(argv), environ);
        e = errno; (void)!write(err[1], &e, sizeof e); _exit(127);
    }
    CHECK(close(err[1]) == 0); CHECK(close(o[1]) == 0);
    int e; CHECK(read(err[0], &e, sizeof e) == 0); CHECK(close(err[0]) == 0);
    out.assign(limit, '\0');
    size_t used = 0; ssize_t n;
    while (used < limit && (n = read(o[0], &out[used], limit - used)) > 0) used += static_cast<size_t>(n);
    out.resize(used); CHECK(close(o[0]) == 0);
    int status; CHECK(waitpid(pid, &status, 0) == pid); CHECK(WIFEXITED(status));
    return WEXITSTATUS(status);
}
/* Run the fixed benign helper (or a runtime-staged copy of it) and require its output. */
static inline void run_helper(const char *path, const char *const argv[]) {
    std::string out;
    CHECK(spawn_program(path, argv, -1, out, 63) == 0);
    CHECK(out == "HELPER_OK\n");
}

#pragma once
#include "common.h"
#include <sys/un.h>

/* One HTTP/1.1 request to the Docker Engine API over its Unix socket; returns the status
   code and the response body (NUL-terminated, truncated to bodylen - 1). */
static inline int docker_request(const char *method, const char *path, const char *json, char *body, size_t bodylen) {
    int fd = socket(AF_UNIX, SOCK_STREAM, 0); CHECK(fd >= 0);
    struct sockaddr_un a = {.sun_family = AF_UNIX};
    strcpy(a.sun_path, "/var/run/docker.sock");
    CHECK(connect(fd, (struct sockaddr *)&a, sizeof a) == 0);
    char request[2048];
    int n = snprintf(request, sizeof request,
        "%s %s HTTP/1.1\r\nHost: docker\r\nConnection: close\r\nContent-Type: application/json\r\nContent-Length: %zu\r\n\r\n%s",
        method, path, json ? strlen(json) : 0, json ? json : "");
    CHECK(n > 0 && (size_t)n < sizeof request);
    write_all(fd, request, (size_t)n);
    char response[8192]; size_t used = 0; ssize_t got;
    while (used + 1 < sizeof response && (got = read(fd, response + used, sizeof response - 1 - used)) > 0) used += (size_t)got;
    response[used] = 0; CHECK(close(fd) == 0);
    int status = 0;
    CHECK(sscanf(response, "HTTP/1.1 %d", &status) == 1);
    const char *start = strstr(response, "\r\n\r\n"); CHECK(start != NULL);
    snprintf(body, bodylen, "%s", start + 4);
    return status;
}

/* Deploy a short-lived container from the given create request, wait for it to exit
   successfully, and remove it: the shape of an attacker with Docker socket access. */
static inline void docker_deploy(const char *create_json) {
    char body[4096], path[256], id[65];
    CHECK(docker_request("POST", "/containers/create", create_json, body, sizeof body) == 201);
    const char *p = strstr(body, "\"Id\":\""); CHECK(p != NULL);
    CHECK(sscanf(p + 6, "%64[0-9a-f]", id) == 1 && strlen(id) == 64);
    snprintf(path, sizeof path, "/containers/%s/start", id);
    CHECK(docker_request("POST", path, NULL, body, sizeof body) == 204);
    snprintf(path, sizeof path, "/containers/%s/wait", id);
    CHECK(docker_request("POST", path, NULL, body, sizeof body) == 200);
    CHECK(strstr(body, "\"StatusCode\":0") != NULL);
    snprintf(path, sizeof path, "/containers/%s?force=true", id);
    CHECK(docker_request("DELETE", path, NULL, body, sizeof body) == 204);
}

#pragma once
#include "common.hpp"
#include <sys/un.h>

/* One HTTP/1.1 request to the Docker Engine API over its Unix socket; returns the status
   code and stores the response body. */
static inline int docker_request(const std::string &method, const std::string &path, const std::string &json, std::string &body) {
    int fd = socket(AF_UNIX, SOCK_STREAM, 0); CHECK(fd >= 0);
    struct sockaddr_un a{}; a.sun_family = AF_UNIX;
    const std::string socket_path = "/var/run/docker.sock";
    CHECK(socket_path.size() < sizeof a.sun_path);
    socket_path.copy(a.sun_path, socket_path.size());
    CHECK(connect(fd, (struct sockaddr *)&a, sizeof a) == 0);
    const std::string request = method + " " + path +
        " HTTP/1.1\r\nHost: docker\r\nConnection: close\r\nContent-Type: application/json\r\nContent-Length: " +
        std::to_string(json.size()) + "\r\n\r\n" + json;
    write_all(fd, request.data(), request.size());
    std::string response; char chunk[4096]; ssize_t got;
    while ((got = read(fd, chunk, sizeof chunk)) > 0) response.append(chunk, (size_t)got);
    CHECK(got == 0); CHECK(close(fd) == 0);
    const std::string prefix = "HTTP/1.1 ";
    CHECK(response.compare(0, prefix.size(), prefix) == 0);
    const std::string code = response.substr(prefix.size(), 3);
    CHECK(code.size() == 3 && code.find_first_not_of("0123456789") == std::string::npos);
    const size_t start = response.find("\r\n\r\n"); CHECK(start != std::string::npos);
    body = response.substr(start + 4);
    return std::stoi(code);
}

/* Deploy a short-lived container from the given create request, wait for it to exit
   successfully, and remove it: the shape of an attacker with Docker socket access. */
static inline void docker_deploy(const std::string &create_json) {
    std::string body;
    CHECK(docker_request("POST", "/containers/create", create_json, body) == 201);
    const std::string key = "\"Id\":\"";
    const size_t p = body.find(key); CHECK(p != std::string::npos);
    const std::string id = body.substr(p + key.size(), 64);
    CHECK(id.size() == 64 && id.find_first_not_of("0123456789abcdef") == std::string::npos);
    CHECK(docker_request("POST", "/containers/" + id + "/start", "", body) == 204);
    CHECK(docker_request("POST", "/containers/" + id + "/wait", "", body) == 200);
    CHECK(body.find("\"StatusCode\":0") != std::string::npos);
    CHECK(docker_request("DELETE", "/containers/" + id + "?force=true", "", body) == 204);
}

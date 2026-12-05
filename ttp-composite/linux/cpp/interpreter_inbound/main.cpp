// Target rule: Interpreted procs inbound network activity
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/process.hpp"

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"interpreter_inbound")) return 0;
    /* Start the Python interpreter to listen on and accept a TCP connection. */
    const char *args[] = {"python3", "-c",
        "import socket\n"
        "s=socket.socket();s.bind(('198.18.0.1',4450));s.listen(1)\n"
        "c=socket.create_connection(('198.18.0.1',4450),timeout=5);a,_=s.accept()\n"
        "c.sendall(b'telemetry-lab-fixture\\n');d=a.recv(64)\n"
        "print('INTERPRETER_OK' if d==b'telemetry-lab-fixture\\n' else 'BAD')\n", nullptr};
    std::string out;
    CHECK(spawn_program("/usr/bin/python3", args, -1, out, 63) == 0);
    CHECK(out == "INTERPRETER_OK\n");
    std::cout << "CASE_OK interpreter_inbound\n";
    return 0;
}

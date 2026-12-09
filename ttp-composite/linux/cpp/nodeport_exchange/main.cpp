/*
 * TTP composite: nodeport_exchange
 *
 * Rule under test
 *   Name:     Unexpected K8s NodePort Connection
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: A network connection by a process inside a container whose
 *             server-side port falls in the Kubernetes NodePort range
 *             30000-32767.
 *
 * Behavior
 *   1. Bind a TCP listener on 198.18.0.1:30080 and connect to it, exchanging
 *      the fixture payload in both directions.
 *
 * Remarks
 *   198.18.0.1:30080 is served by the program's own listener; no Kubernetes
 *   service is involved. The rule keys only on the server port being in the
 *   NodePort range.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc,char **argv) {if (!fixture_begin(argc,argv,"nodeport_exchange")) return 0;
port_exchange(30080);
std::cout << "CASE_OK nodeport_exchange\n";
}

/*
 * TTP composite: unexpected_inbound
 *
 * Rule under test
 *   Name:     Unexpected inbound connection source
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: An inbound connection whose source IP, network, or domain is not
 *             in the allowed-inbound-source lists.
 *
 * Behavior
 *   1. Bind a listening TCP socket to 198.18.0.1:4447.
 *   2. Connect to it from the same program, accept the connection, and
 *      exchange the payload in both directions.
 *
 * Remarks
 *   Self-contained: the connecting side runs in the same program and its
 *   source address is the lab address 198.18.0.1, which is outside the
 *   allowed-source lists. The rule is disabled upstream and enabled by the
 *   evaluation profile.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc,char **argv) {if (!fixture_begin(argc,argv,"unexpected_inbound")) return 0;
port_exchange(4447);
std::cout << "CASE_OK unexpected_inbound\n";
}

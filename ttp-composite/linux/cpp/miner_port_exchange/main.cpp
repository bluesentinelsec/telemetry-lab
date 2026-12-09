/*
 * TTP composite: miner_port_exchange
 *
 * Rule under test
 *   Name:     Detect outbound connections to common miner pool ports
 *   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
 *   Fires on: An outbound connection (connect/sendto/sendmsg) to a destination
 *             that is neither loopback nor an RFC 1918 address, on one of the
 *             known cryptomining pool ports (here 3333).
 *
 * Behavior
 *   1. Bind a TCP listener on 198.18.0.1:3333 and connect to it, exchanging
 *      the fixture payload in both directions.
 *
 * Remarks
 *   198.18.0.1 is a benchmarking address (non-loopback, non-RFC1918) served by
 *   the program's own listener; no real miner pool is contacted.
 */

#include "../internal/common.hpp"
#include "../internal/utility.h"
int main(int argc,char **argv) {if (!fixture_begin(argc,argv,"miner_port_exchange")) return 0;
port_exchange(3333);
std::cout << "CASE_OK miner_port_exchange\n";
}

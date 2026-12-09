/*
 * TTP composite: uncommon_port
 *
 * Rule under test
 *   Name:     Communication To Uncommon Destination Ports
 *   Rule ID:  77ba2a0c-c77c-84b2-e3f8-3a223ed04686
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 3 (initiated network connection) to destination
 *             port 8080 or 8888 where the destination IP is outside the
 *             private and loopback ranges and the process image is not under
 *             Program Files.
 *
 * Behavior
 *   1. Open a TCP connection to 198.18.0.42:8080.
 *   2. Send a 24-hex-character challenge and read the same bytes back.
 *
 * Remarks
 *   The harness runs the on-host listener at 198.18.0.42:8080 and supplies the
 *   per-attempt challenge.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"uncommon_port", L"echo8080");
}

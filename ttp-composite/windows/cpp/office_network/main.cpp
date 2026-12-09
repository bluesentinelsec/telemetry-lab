/*
 * TTP composite: office_network
 *
 * Rule under test
 *   Name:     Office Application Initiated Network Connection To Non-Local IP
 *   Rule ID:  97ba1a2d-776f-ce9c-7573-ca9ae9d0dcb5
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 3 (network connection, Initiated=true) from a
 *             process whose image ends in \excel.exe, \outlook.exe,
 *             \powerpnt.exe, \winword.exe or \wordview.exe to a destination IP
 *             outside the private, loopback, Microsoft and Akamai ranges.
 *
 * Behavior
 *   1. Start the lab fixture C:\lab\fixtures\excel-mock\Excel.exe, passing it
 *      the per-attempt 24-hex-character nonce.
 *   2. The Excel.exe fixture opens a TCP connection to 198.18.0.42:8080 and
 *      echoes the nonce.
 *
 * Remarks
 *   The lab-provisioned Excel.exe fixture is what makes the connection and
 *   whose image name matches the rule; the composite is only the launcher. The
 *   harness runs the on-host listener at 198.18.0.42:8080 and supplies the
 *   nonce.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"office_network", L"office_echo");
}

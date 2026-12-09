/*
 * TTP composite: azure_hostname
 *
 * Rule under test
 *   Name:     Network Connection Initiated To AzureWebsites.NET By Non-Browser
 *             Process
 *   Rule ID:  b58a610f-ba04-d91c-719b-9221c96501fe
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 3 (network connection) with Initiated true and a
 *             DestinationHostname that ends with azurewebsites.net, where the
 *             connecting process is not one of the listed browsers or
 *             monitoring tools.
 *
 * Behavior
 *   1. Open a TCP connection to 198.18.0.43 on port 8080.
 *   2. Send a 24-character hexadecimal nonce and read back 24 bytes,
 *      confirming the echo matches.
 *
 * Remarks
 *   The harness runs a loopback listener on 198.18.0.43:8080 and installs a
 *   local hosts mapping so the destination reverse-resolves to
 *   telemetry-fixture.azurewebsites.net; the azurewebsites.net
 *   DestinationHostname the rule keys on comes from that mapping, not a real
 *   Azure host.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"azure_hostname", L"echo8080");
}

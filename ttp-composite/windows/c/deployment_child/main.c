/*
 * TTP composite: deployment_child
 *
 * Rule under test
 *   Name:     Execute Files with Msdeploy.exe
 *   Rule ID:  8942a0b9-1353-b295-02ed-3660caeae9fe
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 (process creation) where Image ends with
 *             \msdeploy.exe and the command line contains all of verb:sync,
 *             -source:RunCommand and -dest:runCommand.
 *
 * Behavior
 *   1. Run under the command line -verb:sync -source:RunCommand=hostname
 *      -dest:runCommand=local-fixture.
 *   2. Start System32\hostname.exe and emit the computer name.
 *
 * Remarks
 *   The harness copies the measured program to the name msdeploy.exe and
 *   supplies the three command-line tokens; the matching Event 1 is the
 *   measured msdeploy.exe process's own creation. There is no real deployment
 *   capability.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    if (argc == 4 && wcscmp(argv[1], L"control") != 0) {
        if (wcscmp(argv[1], L"-verb:sync") || wcscmp(argv[2], L"-source:RunCommand=hostname") ||
            wcscmp(argv[3], L"-dest:runCommand=local-fixture")) return 2;
        return system_operation(L"hostname", argv[2], argv[3]);
    }
    return run_case(argc, argv, L"deployment_child", L"hostname");
}

/*
 * TTP composite: teams_storage_marker
 *
 * Rule under test
 *   Name:     Potentially Suspicious Command Targeting Teams Sensitive Files
 *   Rule ID:  667777ac-31ae-30d8-67a9-d89195393282
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 where the command line contains
 *             \Microsoft\Teams\Local Storage\leveldb (or
 *             \Microsoft\Teams\Cookies), excluding the legitimate
 *             \Microsoft\Teams\current\Teams.exe image.
 *
 * Behavior
 *   1. Start a child process using the program's own image with the
 *      command-line arguments --read-marker "fixture\Microsoft\Teams\Local
 *      Storage\leveldb\telemetry-marker.txt".
 *   2. The child reads telemetry-marker.txt under that Teams storage path and
 *      writes its 32-byte contents to stdout.
 *
 * Remarks
 *   The harness creates the marker file under a test-owned
 *   fixture\Microsoft\Teams\Local Storage\leveldb directory in the working
 *   directory; only the child process receives the Teams path, and the rule
 *   matches that child's command line.
 */

#include "../../common/teams_marker_child.h"
#include <stdio.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        puts("teams_storage_marker");
        return 0;
    }
    if (argc == 3 && wcscmp(argv[1], L"--read-marker") == 0 && wcscmp(argv[2], TEAMS_MARKER) == 0) {
        FILE *input = _wfopen(TEAMS_MARKER, L"rb");
        if (!input) return 1;
        char marker[32];
        int valid = fread(marker, 1, sizeof marker, input) == sizeof marker && fgetc(input) == EOF && !ferror(input);
        fclose(input);
        return !(valid && fwrite(marker, 1, sizeof marker, stdout) == sizeof marker);
    }
    if (argc != 4) return 2;
    if (wcscmp(argv[1], L"control") == 0) return 0;
    return wcscmp(argv[1], L"active") == 0 ? launch_marker_reader() : 2;
}

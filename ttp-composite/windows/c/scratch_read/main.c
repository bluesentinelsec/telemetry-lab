/*
 * TTP composite: scratch_read
 *
 * Rule under test
 *   Name:     Potential Defense Evasion Via Raw Disk Access By Uncommon Tools
 *   Rule ID:  f4ca1a32-116e-1b6b-6d74-233983928c00
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 9 (raw access read) where the reading process image
 *             is not on the allow-list of system, Defender and update paths
 *             and the device is not a floppy.
 *
 * Behavior
 *   1. Open the raw device \\.\TelemetryLabReadProbe for read.
 *   2. Read one 4096-byte sector and compare it to a reference page.
 *
 * Remarks
 *   The harness mounts a lab-owned read-only 8 MiB VHD exposed as
 *   \\.\TelemetryLabReadProbe and provides the reference page at C:\Program
 *   Files\TelemetryLabReadProbe\reference.bin.
 */

#include "../../common/scratch_read.h"
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) {
        puts("scratch_read");
        return 0;
    }
    if (argc != 4 || (wcscmp(argv[1], L"active") && wcscmp(argv[1], L"control"))) return 2;
    return compare_scratch_sector(wcscmp(argv[1], L"active") == 0);
}

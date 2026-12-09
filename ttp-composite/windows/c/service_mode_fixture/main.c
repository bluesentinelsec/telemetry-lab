/*
 * TTP composite: service_mode_fixture
 *
 * Rule under test
 *   Name:     Service Startup Type Change Via Wmic.EXE
 *   Rule ID:  22af60d5-e1a2-bc7d-0217-f1b824c64cd4
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 1 where the image ends in \WMIC.exe (or
 *             OriginalFileName is wmic.exe) and the command line contains '
 *             service ', ChangeStartMode and either Manual or Disabled.
 *
 * Behavior
 *   1. Write Manual\n to a file named TelemetryLabFixture.start-mode in the
 *      working directory, recording the requested startup mode.
 *
 * Remarks
 *   The harness stages the program under the name wmic.exe and launches it
 *   with the command line service where Name='TelemetryLabFixture' call
 *   ChangeStartMode Manual; the matched process-creation event is this
 *   program's own launch, so the renamed image and that command line are what
 *   satisfy the rule. No real service is touched.
 */

#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && wcscmp(argv[1], L"--id") == 0) { puts("service_mode_fixture"); return 0; }
    if (argc == 4 && wcscmp(argv[1], L"control") == 0) return 0;
    const wchar_t *request[] = {L"service", L"where", L"Name='TelemetryLabFixture'", L"call", L"ChangeStartMode", L"Manual"};
    if (argc != 7) return 2;
    for (int i = 0; i < 6; i++) if (wcscmp(argv[i + 1], request[i])) return 2;
    FILE *file = fopen("TelemetryLabFixture.start-mode", "wb");
    if (!file) return 1;
    int failed = fputs("Manual\n", file) == EOF;
    return fclose(file) != 0 || failed;
}

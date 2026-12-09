/*
 * TTP composite: wmi_log_encoded
 *
 * Rule under test
 *   Name:     Suspicious Encoded Scripts in a WMI Consumer
 *   Rule ID:  18aa5578-4930-e3f7-01d6-49277db69f4f
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 19, 20 or 21 (WMI subscription) where the
 *             Destination field, decoded with base64offset, contains 'This
 *             program cannot be run in DOS mode' (or WriteProcessMemory, or
 *             'This program must be run under Win32').
 *
 * Behavior
 *   1. Read the template C:\lab\study-probes\log-consumer.mof, substituting
 *      the attempt token and the marker (the base64 text of a DOS-stub phrase)
 *      into it, and write consumer.mof.
 *   2. Compile consumer.mof with C:\Windows\System32\wbem\mofcomp.exe,
 *      registering a log-only WMI event consumer, filter and binding whose
 *      output file path includes that marker.
 *
 * Remarks
 *   The harness supplies the log-consumer.mof template and the 32-hex attempt
 *   token, then registers, inspects and releases the subscription and confirms
 *   the Event 20 destination; the subscription only writes a log file and runs
 *   no code.
 */

#include "../../common/log_consumer.h"
#include <iostream>
#include <string_view>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && std::wstring_view(argv[1]) == L"--id") {
        std::cout << "wmi_log_encoded\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;
    return register_log_consumer(argv[2], mode == L"active" ? "VGhpcyBwcm9ncmFtIGNhbm5vdCBiZSBydW4gaW4gRE9TIG1vZGU=" : "neutral");
}

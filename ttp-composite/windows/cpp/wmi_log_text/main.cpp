/*
 * TTP composite: wmi_log_text
 *
 * Rule under test
 *   Name:     Suspicious Scripting in a WMI Consumer
 *   Rule ID:  56bbb635-99ed-e718-f300-582130579092
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 19, 20 or 21 (WMI subscription) where the
 *             Destination field contains a scripting indicator such as
 *             WScript.Shell (or the new-object + net.webclient +
 *             downloadstring/downloadfile combinations, or ' iex(', ' -nop ',
 *             ' -enc ', etc.).
 *
 * Behavior
 *   1. Read the template C:\lab\study-probes\log-consumer.mof, substituting
 *      the attempt token and the marker WScript.Shell into it, and write
 *      consumer.mof.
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
        std::cout << "wmi_log_text\n";
        return 0;
    }
    if (argc != 4) return 2;
    const std::wstring_view mode(argv[1]);
    if (mode != L"active" && mode != L"control") return 2;
    return register_log_consumer(argv[2], mode == L"active" ? "WScript.Shell" : "neutral");
}

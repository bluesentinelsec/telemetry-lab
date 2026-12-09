/*
 * TTP composite: stream_provenance
 *
 * Rule under test
 *   Name:     Unusual File Download From File Sharing Websites - File Stream
 *   Rule ID:  75138d9b-4f78-c928-ba2b-2f39c83b292a
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 15 (file stream created) where the stream Contents
 *             contain a file-sharing domain such as github.com and
 *             TargetFilename contains .ps1:Zone (or .bat:Zone / .cmd:Zone).
 *
 * Behavior
 *   1. Copy provenance text into the alternate data stream
 *      carrier.ps1:Zone.Identifier.
 *   2. The copied bytes are a [ZoneTransfer] block containing HostUrl
 *      https://github.com/telemetry-fixture.
 *
 * Remarks
 *   The harness creates the empty carrier.ps1, supplies the source file whose
 *   bytes include the github.com URL, and reads the stream back independently.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"stream_provenance", L"copy");
}

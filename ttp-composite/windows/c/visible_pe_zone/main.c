/*
 * TTP composite: visible_pe_zone
 *
 * Rule under test
 *   Name:     Hidden Executable In NTFS Alternate Data Stream
 *   Rule ID:  e5cca2eb-74d0-c45b-ec14-3c09f568f8c0
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 15 (alternate data stream created) where the Hash
 *             field contains a non-zero IMPHASH, i.e. the file carrying the
 *             new stream is a real PE with a computable import hash.
 *
 * Behavior
 *   1. Write the fixed text [ZoneTransfer]\r\nZoneId=3\r\n into the
 *      carrier.exe:Zone.Identifier alternate data stream.
 *
 * Remarks
 *   The harness first copies the Windows System32\hostname.exe to carrier.exe
 *   so the stream lands on a genuine PE, producing the non-zero IMPHASH the
 *   rule needs; the program writes only the Zone.Identifier stream and never
 *   alters the executable's primary data.
 */

#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t **argv) {
    if (argc == 2 && !wcscmp(argv[1], L"--id")) { puts("visible_pe_zone"); return 0; }
    if (argc != 4) return 2;
    if (!wcscmp(argv[1], L"control")) return 0;
    if (wcscmp(argv[1], L"active")) return 2;
    FILE *stream = fopen("carrier.exe:Zone.Identifier", "wb");
    if (!stream) return 1;
    int failed = fputs("[ZoneTransfer]\r\nZoneId=3\r\n", stream) == EOF;
    return fclose(stream) != 0 || failed;
}

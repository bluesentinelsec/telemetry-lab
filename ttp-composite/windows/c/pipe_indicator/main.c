/*
 * TTP composite: pipe_indicator
 *
 * Rule under test
 *   Name:     RedSun - Named Pipe Created
 *   Rule ID:  b9911007-039a-4ec4-e8b2-eb5af8094ef4
 *   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
 *   Fires on: Sysmon Event 17 or 18 (named pipe created or connected) where
 *             PipeName is \REDSUN.
 *
 * Behavior
 *   1. Create the named pipe \\.\pipe\REDSUN as the first instance (outbound,
 *      byte type, remote clients rejected).
 *   2. Write a ready file, wait for a client to connect, and send the
 *      per-attempt challenge over the pipe as UTF-16.
 *
 * Remarks
 *   The harness supplies the pipe name and connects a separate client that
 *   reads the challenge back.
 */

#include "../operations.h"

int wmain(int argc, wchar_t **argv) {
    return run_case(argc, argv, L"pipe_indicator", L"pipe");
}

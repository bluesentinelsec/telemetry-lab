//! TTP composite: service_mode_fixture
//!
//! Rule under test
//!   Name:     Service Startup Type Change Via Wmic.EXE
//!   Rule ID:  22af60d5-e1a2-bc7d-0217-f1b824c64cd4
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 1 where the image ends in \WMIC.exe (or
//!             OriginalFileName is wmic.exe) and the command line contains '
//!             service ', ChangeStartMode and either Manual or Disabled.
//!
//! Behavior
//!   1. Write Manual\n to a file named TelemetryLabFixture.start-mode in the
//!      working directory, recording the requested startup mode.
//!
//! Remarks
//!   The harness stages the program under the name wmic.exe and launches it
//!   with the command line service where Name='TelemetryLabFixture' call
//!   ChangeStartMode Manual; the matched process-creation event is this
//!   program's own launch, so the renamed image and that command line are what
//!   satisfy the rule. No real service is touched.

use std::{env, fs, process};

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("service_mode_fixture");
        return;
    }
    if args.len() == 3 && args[0] == "control" {
        return;
    }
    if args
        != [
            "service",
            "where",
            "Name='TelemetryLabFixture'",
            "call",
            "ChangeStartMode",
            "Manual",
        ]
    {
        process::exit(2);
    }
    if let Err(error) = fs::write("TelemetryLabFixture.start-mode", b"Manual\n") {
        eprintln!("{error}");
        process::exit(1);
    }
}

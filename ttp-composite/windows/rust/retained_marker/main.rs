//! TTP composite: retained_marker
//!
//! Rule under test
//!   Name:     Process Deletion of Its Own Executable
//!   Rule ID:  766801b0-43ea-0fe5-ea5c-5a63415dceea
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 23 or 26 (file delete) where the deleted
//!             TargetFilename equals the deleting process's own Image path.
//!
//! Behavior
//!   1. Start the fixture C:\lab\study-probes\DailyMarker.exe.
//!   2. The DailyMarker.exe fixture deletes its own executable file, releasing
//!      one of the two hard links to its backing image.
//!
//! Remarks
//!   The harness stages DailyMarker.exe and RetainedMarker.exe as two hard
//!   links to one backing image; the marker-maintenance fixture, not the
//!   composite, performs the self-deletion, and the harness confirms the
//!   backing image and its SHA-256 survive.

use std::{
    env,
    process::{self, Command},
};
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("retained_marker");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    let actor = if args[0] == "active" {
        r"C:\lab\study-probes\DailyMarker.exe"
    } else {
        r"C:\lab\study-probes\RetainedMarker.exe"
    };
    match Command::new(actor).status() {
        Ok(status) if status.success() => (),
        result => {
            eprintln!("fixture: {result:?}");
            process::exit(1);
        }
    }
}

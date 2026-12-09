//! TTP composite: registry_actor
//!
//! Rule under test
//!   Name:     Suspicious Rundll32 Invoking Inline VBScript
//!   Rule ID:  dae9779c-fe12-38e4-9c6f-efeca1022e9f
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 1 where the command line contains all of
//!             rundll32.exe, Execute, RegRead and window.close.
//!
//! Behavior
//!   1. Start C:\lab\fixtures\command-actors\rundll32.exe with the command-line
//!      arguments Execute RegRead window.close.
//!   2. The rundll32 fixture reads a provisioned registry marker value and
//!      prints it.
//!
//! Remarks
//!   rundll32.exe is a lab mock, not the real rundll32; the harness provisions
//!   HKLM\SOFTWARE\TelemetryLab\CommandActor\Marker for it to read.

use std::{
    env,
    process::{self, Command},
};
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("registry_actor");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    let mut options = ["Execute", "RegRead", "window.close"];
    if args[0] == "control" {
        options[1] = "ReadValue";
    }
    match Command::new("C:\\lab\\fixtures\\command-actors\\rundll32.exe")
        .args(options)
        .status()
    {
        Ok(status) if status.success() => (),
        result => {
            eprintln!("fixture: {result:?}");
            process::exit(1);
        }
    }
}

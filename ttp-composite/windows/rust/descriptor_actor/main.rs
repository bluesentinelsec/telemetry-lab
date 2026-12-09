//! TTP composite: descriptor_actor
//!
//! Rule under test
//!   Name:     Deny Service Access Using Security Descriptor Tampering Via
//!             Sc.EXE
//!   Rule ID:  6cf82df3-3be9-1771-479c-ba6808f6cc96
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 1 (process creation) for an image ending in \sc.exe
//!             (or OriginalFileName sc.exe) whose command line contains sdset
//!             together with a deny ACE (D;) and an interactive-user trustee
//!             (;IU).
//!
//! Behavior
//!   1. Launch C:\lab\fixtures\command-actors\sc.exe with arguments: sdset
//!      TelemetryMock D:(D;;RP;;;IU).
//!
//! Remarks
//!   sc.exe is a lab mock that serializes the DACL into a private
//!   mock-service.sd file rather than touching a real service; the deny ACE
//!   string D:(D;;RP;;;IU) is what satisfies the rule.

use std::{
    env,
    process::{self, Command},
};
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("descriptor_actor");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    let mut options = ["sdset", "TelemetryMock", "D:(D;;RP;;;IU)"];
    if args[0] == "control" {
        options[2] = "D:(A;;RP;;;IU)";
    }
    match Command::new("C:\\lab\\fixtures\\command-actors\\sc.exe")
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

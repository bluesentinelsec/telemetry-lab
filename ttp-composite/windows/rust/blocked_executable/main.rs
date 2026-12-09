//! TTP composite: blocked_executable
//!
//! Rule under test
//!   Name:     Sysmon Blocked Executable
//!   Rule ID:  5dd9120c-635f-ace4-6acf-d10a14229f19
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Any Sysmon Event 27 (FileBlockExecutable) on the
//!             Microsoft-Windows-Sysmon/Operational channel.
//!
//! Behavior
//!   1. Copy C:\Windows\System32\hostname.exe to a new file named
//!      KnownRansomware.exe in the working directory.
//!
//! Remarks
//!   The harness configures Sysmon with a supplemental FileBlockExecutable rule
//!   covering the KnownRansomware.exe path, and it is that Sysmon block (not
//!   the program) that generates the Event 27 the rule matches; the copied
//!   bytes are the benign hostname.exe. The destination name
//!   KnownRansomware.exe is hard-coded for the active mode.

use std::{env, fs, path::PathBuf, process};

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args.len() != 1 {
        process::exit(2);
    }
    let target = match args[0].as_str() {
        "--id" => {
            println!("blocked_executable");
            return;
        }
        "active" => "KnownRansomware.exe",
        "control" => "Allowed.exe",
        _ => process::exit(2),
    };
    let root = env::var_os("SystemRoot").expect("SystemRoot");
    let source = PathBuf::from(root).join("System32").join("hostname.exe");
    if let Err(error) = fs::copy(source, target) {
        eprintln!("copy: {error}");
        process::exit(1);
    }
}

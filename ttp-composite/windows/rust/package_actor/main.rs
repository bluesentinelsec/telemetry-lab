//! TTP composite: package_actor
//!
//! Rule under test
//!   Name:     Raspberry Robin Initial Execution From External Drive
//!   Rule ID:  86be35b0-e5e9-6514-3c8e-c58517919433
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 1 where the parent image ends in \cmd.exe with a
//!             command line containing /r and ending in .usb (or
//!             .bin/.ico/.lnk/.lo/.sv), the child image ends in \msiexec.exe
//!             with a /q switch, and the command line contains http: or https:.
//!
//! Behavior
//!   1. Start C:\lab\fixtures\command-actors\cmd.exe with the command line
//!      arguments /r package.usb.
//!   2. The cmd.exe fixture reads the manifest and launches the msiexec.exe
//!      fixture with a /q switch and an http(s) URL that resolves to a local
//!      marker file.
//!
//! Remarks
//!   cmd.exe and msiexec.exe are lab mocks under
//!   C:\lab\fixtures\command-actors, not the real system binaries; together
//!   they produce the parent/child chain and URL the rule matches.

use std::{
    env,
    process::{self, Command},
};
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("package_actor");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    let mut options = ["/r", "package.usb"];
    if args[0] == "control" {
        options[1] = "package.txt";
    }
    match Command::new("C:\\lab\\fixtures\\command-actors\\cmd.exe")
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

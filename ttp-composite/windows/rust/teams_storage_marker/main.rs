//! TTP composite: teams_storage_marker
//!
//! Rule under test
//!   Name:     Potentially Suspicious Command Targeting Teams Sensitive Files
//!   Rule ID:  667777ac-31ae-30d8-67a9-d89195393282
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 1 where the command line contains
//!             \Microsoft\Teams\Local Storage\leveldb (or
//!             \Microsoft\Teams\Cookies), excluding the legitimate
//!             \Microsoft\Teams\current\Teams.exe image.
//!
//! Behavior
//!   1. Start a child process using the program's own image with the
//!      command-line arguments --read-marker "fixture\Microsoft\Teams\Local
//!      Storage\leveldb\telemetry-marker.txt".
//!   2. The child reads telemetry-marker.txt under that Teams storage path and
//!      writes its 32-byte contents to stdout.
//!
//! Remarks
//!   The harness creates the marker file under a test-owned
//!   fixture\Microsoft\Teams\Local Storage\leveldb directory in the working
//!   directory; only the child process receives the Teams path, and the rule
//!   matches that child's command line.

use std::{
    env,
    fs::File,
    io::{self, Read, Write},
    process::Command,
};
const MARKER: &str = r"fixture\Microsoft\Teams\Local Storage\leveldb\telemetry-marker.txt";

fn run() -> io::Result<()> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    if args.len() == 1 && args[0] == "--id" {
        println!("teams_storage_marker");
        return Ok(());
    }
    if args.len() == 2 && args[0] == "--read-marker" && args[1] == MARKER {
        let mut bytes = Vec::new();
        File::open(MARKER)?.take(33).read_to_end(&mut bytes)?;
        if bytes.len() != 32 {
            return Err(io::Error::other("invalid fixture marker"));
        }
        return io::stdout().write_all(&bytes);
    }
    if args.len() != 3 {
        return Err(io::Error::other("expected mode and two fixture arguments"));
    }
    if args[0] == "control" {
        return Ok(());
    }
    if args[0] != "active" {
        return Err(io::Error::other("unknown mode"));
    }
    if !Command::new(env::current_exe()?)
        .args(["--read-marker", MARKER])
        .status()?
        .success()
    {
        return Err(io::Error::other("marker reader failed"));
    }
    Ok(())
}

fn main() -> io::Result<()> {
    run()
}

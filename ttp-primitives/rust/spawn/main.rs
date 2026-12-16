//! TTP primitive: spawn
//!
//!   Create one child process and wait for it to exit, exercising the
//!   process-lifecycle telemetry family.
//!   On Windows the child runs a command interpreter. process_exec instead
//!   runs a fixed executable directly. On Linux spawn creates a child while
//!   process_exec replaces the current image and keeps its PID.
//!
//! Behavior
//!   1. Start a child process that runs a no-op command (true on Linux, cmd /c
//!      exit on Windows).
//!   2. Wait for the child to exit.
//!   3. Exit 0 if the child exits with status 0, nonzero otherwise.
//!
//! Remarks
//!   Uses std::process::Command to start the program directly, with no
//!   intermediate shell: true on Linux, cmd with arguments /c exit on Windows.

use std::process::Command;

fn main() {
    let status = if cfg!(windows) {
        Command::new("cmd").args(["/c", "exit"]).status()
    } else {
        Command::new("true").status()
    }
    .expect("failed to spawn child process");

    std::process::exit(status.code().unwrap_or(1));
}

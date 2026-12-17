//! TTP primitive: spawn
//!
//!   Start one shell child and wait for it. process_exec runs an executable
//!   without a shell and on Linux replaces the current image in place.
//!
//! Behavior
//!   1. Launch /bin/sh -c true on Linux or cmd.exe /d /c exit 0 on Windows.
//!      The shell runs a builtin and starts no further processes.
//!   2. Wait for the shell to exit.
//!   3. Return zero only if the shell launched and exited successfully.
//!
//! Remarks
//!   Command starts the shell directly. Windows ComSpec identifies cmd.exe
//!   and /d disables AutoRun commands.


use std::process::Command;

fn main() {
    let status = if cfg!(windows) {
        let shell = std::env::var_os("ComSpec").unwrap_or_default();
        Command::new(shell).args(["/d", "/c", "exit", "0"]).status()
    } else {
        Command::new("/bin/sh").args(["-c", "true"]).status()
    };

    if !status.is_ok_and(|s| s.success()) {
        std::process::exit(1);
    }
}

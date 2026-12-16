//! TTP primitive: process_exec
//!
//!   Run a no-op executable directly, without a shell. spawn always creates
//!   a child and on Windows runs a command through the interpreter.
//!
//! Behavior
//!   1. Linux: resolve true on PATH and replace this process image with it.
//!      The PID stays the same and no child is created.
//!   2. Windows: launch the supplied absolute path to the fixed C UCRT empty.exe
//!      as one child and wait for it. Windows creates a new PID.
//!   3. Exit zero on success and nonzero on launch or target failure.
//!
//! Remarks
//!   Uses CommandExt::exec on Linux and Command::status on Windows.

use std::process::Command;

#[cfg(windows)]
fn main() {
    let mut args = std::env::args_os().skip(1);
    if let (Some(target), None) = (args.next(), args.next()) {
        if Command::new(target).status().is_ok_and(|s| s.success()) {
            return;
        }
    }
    std::process::exit(1);
}

#[cfg(unix)]
fn main() {
    use std::os::unix::process::CommandExt;
    // exec never returns on success; the returned Error means the exec failed.
    let _err = Command::new("true").exec();
    std::process::exit(1);
}

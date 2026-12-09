//! TTP primitive: process_exec
//!
//!   Replace the current process image with a no-op program, exercising the
//!   execve telemetry path without process creation.
//!
//! Behavior
//!   1. Locate the program true through the PATH environment variable.
//!   2. Replace the current process image with it by execve, passing the single
//!      argument "true"; no new process is created.
//!   3. Exit with the status of true (0), or exit 1 if the exec fails.
//!
//! Remarks
//!   Linux only: Windows has no operation that replaces a process image in
//!   place, so the primitive is not built there. Uses
//!   std::os::unix::process::CommandExt::exec on Command::new("true"), which
//!   searches PATH.

use std::os::unix::process::CommandExt;
use std::process::Command;

fn main() {
    // exec never returns on success; the returned Error means the exec failed.
    let _err = Command::new("true").exec();
    std::process::exit(1);
}

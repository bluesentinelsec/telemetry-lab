//! TTP composite: terminal_shell
//!
//! Rule under test
//!   Name:     Terminal shell in container
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A shell process with an attached terminal (tty != 0) is the
//!             entrypoint of a container (its parent is a container runtime or
//!             does not exist).
//!
//! Behavior
//!   1. Open a pseudo-terminal master (/dev/ptmx) and create a new session.
//!   2. Open the pseudo-terminal slave (/dev/pts/N), set it as the controlling
//!      terminal, and duplicate it onto stdin.
//!   3. Replace the process image with /bin/sh running printf of the success
//!      marker.

use std::ffi::{CStr, OsStr};
use std::os::fd::AsRawFd;
use std::os::unix::ffi::OsStrExt;
use std::os::unix::process::CommandExt;
fn main() {
    if !coverage_suite::begin("terminal_shell") {
        return;
    }
    // Acquire a pseudo-terminal as the session's controlling terminal, then become an
    // interactive shell in place, as `docker exec -it CONTAINER sh` does. std has no
    // pseudo-terminal, session, or controlling-terminal interface, so these use libc.
    // The master is opened without close-on-exec: closing it would hang up the shell.
    let master = unsafe { libc::posix_openpt(libc::O_RDWR | libc::O_NOCTTY) };
    assert!(master >= 0, "{}", std::io::Error::last_os_error());
    assert_eq!(unsafe { libc::grantpt(master) }, 0);
    assert_eq!(unsafe { libc::unlockpt(master) }, 0);
    let mut name = [0 as libc::c_char; 128];
    assert_eq!(unsafe { libc::ptsname_r(master, name.as_mut_ptr(), name.len()) }, 0);
    let name = unsafe { CStr::from_ptr(name.as_ptr()) };
    if unsafe { libc::getsid(0) } != std::process::id() as libc::pid_t {
        assert!(unsafe { libc::setsid() } >= 0, "{}", std::io::Error::last_os_error());
    }
    let tty = std::fs::OpenOptions::new()
        .read(true)
        .write(true)
        .open(OsStr::from_bytes(name.to_bytes()))
        .unwrap();
    assert_eq!(unsafe { libc::ioctl(tty.as_raw_fd(), libc::TIOCSCTTY, 0) }, 0);
    assert!(unsafe { libc::dup2(tty.as_raw_fd(), libc::STDIN_FILENO) } >= 0);
    drop(tty);
    // The marker is NUL-terminated in the binary, as the C string argument is.
    let marker = OsStr::from_bytes(c"CASE_OK terminal_shell".to_bytes());
    let err = std::process::Command::new("/bin/sh")
        .arg0("sh")
        .args(["-c", "printf '%s\\n' \"$1\"", "sh"])
        .arg(marker)
        .exec();
    panic!("{err}");
}

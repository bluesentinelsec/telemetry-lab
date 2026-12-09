//! TTP composite: keepass_console
//!
//! Rule under test
//!   Name:     Remote Thread Created In KeePass.EXE
//!   Rule ID:  530de1f5-9a4f-de84-01fd-77d76d53e31e
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 8 (create remote thread) where TargetImage ends
//!             with \KeePass.exe.
//!
//! Behavior
//!   1. Start C:\lab\fixtures\keepass-mock\KeePass.exe with command line
//!      KeePass.exe --console-shutdown in a new process group and wait for it
//!      to drop a ready marker.
//!   2. Send a Ctrl+Break console control event to the child and wait for it to
//!      exit.
//!
//! Remarks
//!   The remote thread into KeePass.exe is the control-handler thread Windows
//!   injects to deliver the console event, not a thread the program creates
//!   explicitly. KeePass.exe is a lab fixture.

use std::os::windows::process::CommandExt;
use std::{
    env, fs, io,
    path::Path,
    process::Command,
    thread,
    time::{Duration, Instant},
};

const CREATE_NEW_PROCESS_GROUP: u32 = 0x200;
const CTRL_BREAK_EVENT: u32 = 1;
#[link(name = "kernel32")]
extern "system" {
    fn GenerateConsoleCtrlEvent(event: u32, group: u32) -> i32;
}

fn request_shutdown(active: bool, pid: u32) -> io::Result<()> {
    let deadline = Instant::now() + Duration::from_secs(6);
    while !Path::new("ready").try_exists()? {
        if Instant::now() >= deadline {
            return Err(io::Error::new(
                io::ErrorKind::TimedOut,
                "fixture did not become ready",
            ));
        }
        thread::sleep(Duration::from_millis(20));
    }
    if !active {
        return fs::write("finish", b"");
    }
    // The child was launched as leader of its own console process group.
    if unsafe { GenerateConsoleCtrlEvent(CTRL_BREAK_EVENT, pid) } == 0 {
        return Err(io::Error::last_os_error());
    }
    Ok(())
}

fn run(active: bool) -> io::Result<()> {
    let mut child = Command::new(r"C:\lab\fixtures\keepass-mock\KeePass.exe")
        .arg("--console-shutdown")
        .creation_flags(CREATE_NEW_PROCESS_GROUP)
        .spawn()?;
    let pid = child.id();
    let request = request_shutdown(active, pid);
    let status = child.wait()?;
    request?;
    if !status.success() {
        return Err(io::Error::other("fixture failed"));
    }
    println!("{pid}");
    Ok(())
}

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args.as_slice() == ["--id"] {
        println!("keepass_console");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        std::process::exit(2);
    }
    if let Err(error) = run(args[0] == "active") {
        eprintln!("{error}");
        std::process::exit(1);
    }
}

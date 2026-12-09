//! TTP composite: debugger_attach
//!
//! Rule under test
//!   Name:     Remote Thread Creation In Uncommon Target Image
//!   Rule ID:  43e75355-271c-2069-4eca-cc2e117f8510
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 8 (create remote thread) where TargetImage ends
//!             with \spoolsv.exe (among other listed images) and the source
//!             image is not one of the filtered legitimate processes.
//!
//! Behavior
//!   1. Start C:\lab\fixtures\print-worker-mock\spoolsv.exe with command line
//!      spoolsv.exe --worker-session and wait for it to drop a ready marker.
//!   2. Attach to the worker as a debugger with DebugActiveProcess and continue
//!      debug events until the worker's initial breakpoint exception is
//!      observed, then detach.
//!   3. Write a finish marker and wait for the worker to exit.
//!
//! Remarks
//!   The remote thread into spoolsv.exe is the break-in thread Windows injects
//!   when a debugger attaches, not a thread the program creates explicitly. The
//!   mock print worker is a lab fixture at a fixed path.

use std::ffi::c_void;
use std::path::Path;
use std::process::{Child, Command};
use std::time::{Duration, Instant};
use std::{env, fs, io, thread};

#[repr(C)]
#[derive(Copy, Clone)]
struct ExceptionInfo {
    code: u32,
    flags: u32,
    record: usize,
    address: usize,
    count: u32,
    parameters: [usize; 15],
    first_chance: u32,
}
#[repr(C)]
union EventData {
    exception: ExceptionInfo,
    image_file: *mut c_void,
    storage: [u64; 20],
}
#[repr(C)]
struct DebugEvent {
    kind: u32,
    process: u32,
    thread: u32,
    data: EventData,
}
const _: () = assert!(std::mem::size_of::<DebugEvent>() == 176);
#[link(name = "kernel32")]
extern "system" {
    fn DebugActiveProcess(pid: u32) -> i32;
    fn DebugActiveProcessStop(pid: u32) -> i32;
    fn WaitForDebugEvent(event: *mut DebugEvent, millis: u32) -> i32;
    fn ContinueDebugEvent(pid: u32, tid: u32, disposition: u32) -> i32;
    fn CloseHandle(handle: *mut c_void) -> i32;
}

fn await_breakpoint(child: &Child) -> io::Result<()> {
    let deadline = Instant::now() + Duration::from_secs(5);
    while Instant::now() < deadline {
        let mut event = std::mem::MaybeUninit::<DebugEvent>::zeroed();
        if unsafe { WaitForDebugEvent(event.as_mut_ptr(), 250) } == 0 {
            let error = io::Error::last_os_error();
            if error.raw_os_error() == Some(121) {
                continue;
            }
            return Err(error);
        }
        // Windows initializes the member identified by dwDebugEventCode.
        let event = unsafe { event.assume_init() };
        let mut observed = false;
        let mut disposition = 0x00010002; // DBG_CONTINUE
        match event.kind {
            3 | 6 => {
                // CREATE_PROCESS_DEBUG_EVENT / LOAD_DLL_DEBUG_EVENT
                let file = unsafe { event.data.image_file };
                if !file.is_null() {
                    unsafe {
                        CloseHandle(file);
                    }
                }
            }
            1 => {
                // EXCEPTION_DEBUG_EVENT
                let info = unsafe { event.data.exception };
                observed = event.process == child.id()
                    && info.first_chance != 0
                    && info.code == 0x80000003;
                if !observed {
                    disposition = 0x80010001;
                }
            }
            _ => {}
        }
        if unsafe { ContinueDebugEvent(event.process, event.thread, disposition) } == 0 {
            return Err(io::Error::last_os_error());
        }
        if observed {
            return Ok(());
        }
    }
    Err(io::Error::new(
        io::ErrorKind::TimedOut,
        "initial breakpoint timed out",
    ))
}

fn session(child: &Child, active: bool) -> io::Result<()> {
    let deadline = Instant::now() + Duration::from_secs(5);
    while !Path::new("ready").try_exists()? {
        if Instant::now() >= deadline {
            return Err(io::Error::new(
                io::ErrorKind::TimedOut,
                "worker readiness timed out",
            ));
        }
        thread::sleep(Duration::from_millis(20));
    }
    if active {
        if unsafe { DebugActiveProcess(child.id()) } == 0 {
            return Err(io::Error::last_os_error());
        }
        let observed = await_breakpoint(child);
        if unsafe { DebugActiveProcessStop(child.id()) } == 0 {
            return Err(io::Error::last_os_error());
        }
        observed?;
    }
    Ok(())
}

fn run(active: bool) -> io::Result<()> {
    let mut child = Command::new(r"C:\lab\fixtures\print-worker-mock\spoolsv.exe")
        .arg("--worker-session")
        .spawn()?;
    let observed = session(&child, active);
    let finish = fs::write("finish", b"");
    let status = child.wait()?;
    observed?;
    finish?;
    if !status.success() {
        return Err(io::Error::other("worker did not close normally"));
    }
    println!(
        "{} {}",
        child.id(),
        if active { "breakpoint" } else { "control" }
    );
    Ok(())
}

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args.as_slice() == ["--id"] {
        println!("debugger_attach");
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

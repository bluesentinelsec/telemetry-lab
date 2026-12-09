//! TTP composite: local_image_query
//!
//! Rule under test
//!   Name:     Potential Exploitation of RCE Vulnerability CVE-2025-33053 -
//!             Process Access
//!   Rule ID:  a326b83d-b560-be08-8200-0f2cd7ab7ac7
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 10 (process access) where SourceImage is
//!             iediagcmd.exe or CustomShellHost.exe and TargetImage is on a
//!             UNC/DavWWWRoot path and ends with one of the listed tools such
//!             as \route.exe.
//!
//! Behavior
//!   1. Start C:\lab\fixtures\access120\DavWWWRoot\route.exe with command line
//!      route.exe --fixture.
//!   2. Open that child with PROCESS_QUERY_LIMITED_INFORMATION and read back
//!      its full image path.
//!
//! Remarks
//!   The harness copies the measured program to
//!   C:\Windows\System32\CustomShellHost.exe and runs that copy, and also
//!   copies it to C:\lab\fixtures\access120\DavWWWRoot\route.exe as the target;
//!   both the matching SourceImage name and the DavWWWRoot target path are
//!   supplied by the harness. This case is driven by the process-access-120
//!   PowerShell harness, not run_native.py.

use std::os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle};
use std::{
    env,
    ffi::c_void,
    io,
    process::{self, Command},
    thread,
    time::Duration,
};

#[link(name = "kernel32")]
extern "system" {
    fn OpenProcess(rights: u32, inherit: i32, pid: u32) -> *mut c_void;
    fn QueryFullProcessImageNameW(
        process: *mut c_void,
        flags: u32,
        image: *mut u16,
        length: *mut u32,
    ) -> i32;
}

fn query(pid: u32, expected: &str) -> io::Result<()> {
    const PROCESS_QUERY_LIMITED_INFORMATION: u32 = 0x1000;
    let raw = unsafe { OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid) };
    if raw.is_null() {
        return Err(io::Error::last_os_error());
    }
    let handle = unsafe { OwnedHandle::from_raw_handle(raw) };
    let mut image = [0u16; 260];
    let mut length = image.len() as u32;
    if unsafe {
        QueryFullProcessImageNameW(handle.as_raw_handle(), 0, image.as_mut_ptr(), &mut length)
    } == 0
    {
        return Err(io::Error::last_os_error());
    }
    if !String::from_utf16_lossy(&image[..length as usize]).eq_ignore_ascii_case(expected) {
        return Err(io::Error::other("unexpected child image"));
    }
    Ok(())
}

fn run(active: bool) -> io::Result<()> {
    let path = if active {
        r"C:\lab\fixtures\access120\DavWWWRoot\route.exe"
    } else {
        r"C:\lab\fixtures\access120\control\route.exe"
    };
    let mut child = Command::new(path).arg("--fixture").spawn()?;
    let pid = child.id();
    let result = query(pid, path);
    if !child.wait()?.success() {
        return Err(io::Error::other("child failed"));
    }
    result?;
    println!("{pid}");
    Ok(())
}

fn main() {
    let args: Vec<_> = env::args_os().skip(1).collect();
    if args.len() != 1 {
        process::exit(2);
    }
    match args[0].to_str() {
        Some("--id") => println!("local_image_query"),
        Some("--fixture") => thread::sleep(Duration::from_secs(2)),
        Some(mode @ ("active" | "control")) => {
            if let Err(error) = run(mode == "active") {
                eprintln!("{error}");
                process::exit(1);
            }
        }
        _ => process::exit(2),
    }
}

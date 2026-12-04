// Potential Exploitation of RCE Vulnerability CVE-2025-33053 - Process Access (a326b83d-b560-be08-8200-0f2cd7ab7ac7)
// #120, local process image query.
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

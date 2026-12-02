// Uncommon Process Access Rights For Target Image (0d9cc92d-3ed8-beeb-dea9-8447f14fc31e)
use std::{
    env, io,
    process::{self, Command},
};
type Handle = *mut std::ffi::c_void;
#[link(name = "kernel32")]
extern "system" {
    fn OpenProcess(access: u32, inherit: i32, pid: u32) -> Handle;
    fn GetProcessId(handle: Handle) -> u32;
    fn CloseHandle(handle: Handle) -> i32;
}
fn inspect(active: bool) -> io::Result<()> {
    let image = if active {
        r"C:\lab\fixtures\command-actors\calc.exe"
    } else {
        r"C:\lab\fixtures\command-actors\TelemetryCalculator.exe"
    };
    let mut child = Command::new(image).spawn()?;
    let pid = child.id();
    let observed = unsafe {
        let handle = OpenProcess(0x1fffff, 0, pid);
        if handle.is_null() {
            0
        } else {
            let id = GetProcessId(handle);
            CloseHandle(handle);
            id
        }
    };
    if !child.wait()?.success() || observed != pid {
        return Err(io::Error::other("child identity mismatch"));
    }
    println!("{pid}");
    Ok(())
}
fn main() {
    let a: Vec<_> = env::args().skip(1).collect();
    if a == ["--id"] {
        println!("owned_process");
        return;
    }
    if a.len() != 3 || !matches!(a[0].as_str(), "active" | "control") {
        process::exit(2)
    }
    if let Err(e) = inspect(a[0] == "active") {
        eprintln!("{e}");
        process::exit(1)
    }
}

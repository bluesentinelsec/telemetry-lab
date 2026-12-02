// Driver Load From A Temporary Directory (6e113a88-e5eb-817d-0a60-60378ae464b9)
use std::{env, io, process, ptr};

type Handle = *mut std::ffi::c_void;

#[link(name = "advapi32")]
extern "system" {
    fn OpenSCManagerW(machine: *const u16, database: *const u16, access: u32) -> Handle;
    fn OpenServiceW(manager: Handle, name: *const u16, access: u32) -> Handle;
    fn StartServiceW(driver: Handle, count: u32, args: *const *const u16) -> i32;
    fn CloseServiceHandle(handle: Handle) -> i32;
}

struct Service(Handle);
impl Drop for Service {
    fn drop(&mut self) {
        unsafe {
            CloseServiceHandle(self.0);
        }
    }
}

fn start_fixture_driver() -> io::Result<()> {
    let name: Vec<u16> = "TelemetryLabDriver93\0".encode_utf16().collect();
    unsafe {
        let manager = OpenSCManagerW(ptr::null(), ptr::null(), 1); // SC_MANAGER_CONNECT
        if manager.is_null() {
            return Err(io::Error::last_os_error());
        }
        let manager = Service(manager);
        let driver = OpenServiceW(manager.0, name.as_ptr(), 0x10); // SERVICE_START
        if driver.is_null() {
            return Err(io::Error::last_os_error());
        }
        let driver = Service(driver);
        if StartServiceW(driver.0, 0, ptr::null()) == 0 {
            return Err(io::Error::last_os_error());
        }
    }
    Ok(())
}

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("driver_temp");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    if let Err(error) = start_fixture_driver() {
        eprintln!("{error}");
        process::exit(1);
    }
}

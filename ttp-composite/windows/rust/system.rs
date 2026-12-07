use std::ffi::c_void;
use std::{ffi::OsStr, fs, io, net::ToSocketAddrs, os::windows::ffi::OsStrExt, ptr};

type Handle = *mut c_void;
const INVALID_HANDLE_VALUE: Handle = -1isize as Handle;
const HKEY_CURRENT_USER: Handle = -2147483647isize as Handle;
const PIPE_ACCESS_OUTBOUND: u32 = 2;
const FILE_FLAG_FIRST_PIPE_INSTANCE: u32 = 0x80000;
const PIPE_TYPE_BYTE: u32 = 0;
const PIPE_REJECT_REMOTE_CLIENTS: u32 = 8;
const ERROR_PIPE_CONNECTED: u32 = 535;
const KEY_SET_VALUE: u32 = 2;
const REG_DWORD: u32 = 4;
const REG_SZ: u32 = 1;
const LOAD_LIBRARY_SEARCH_SYSTEM32: u32 = 0x800;

#[link(name = "kernel32")]
extern "system" {
    fn LoadLibraryExW(name: *const u16, file: Handle, flags: u32) -> Handle;
    fn GetModuleFileNameW(module: Handle, path: *mut u16, size: u32) -> u32;
    fn FreeLibrary(module: Handle) -> i32;
    fn CreateNamedPipeW(
        name: *const u16,
        access: u32,
        mode: u32,
        instances: u32,
        output_size: u32,
        input_size: u32,
        timeout: u32,
        security: *const c_void,
    ) -> Handle;
    fn ConnectNamedPipe(pipe: Handle, overlapped: Handle) -> i32;
    fn GetLastError() -> u32;
    fn FlushFileBuffers(pipe: Handle) -> i32;
}

#[link(name = "advapi32")]
extern "system" {
    fn RegOpenKeyExW(
        parent: Handle,
        path: *const u16,
        options: u32,
        access: u32,
        key: *mut Handle,
    ) -> i32;
    fn RegSetValueExW(
        key: Handle,
        name: *const u16,
        reserved: u32,
        kind: u32,
        bytes: *const u8,
        count: u32,
    ) -> i32;
    fn RegCloseKey(key: Handle) -> i32;
}

fn wide(text: &OsStr) -> Vec<u16> {
    text.encode_wide().chain(Some(0)).collect()
}
pub fn perform(op: &OsStr, arg: &OsStr, value: &OsStr) -> io::Result<()> {
    if op == "dns" {
        let host = arg
            .to_str()
            .ok_or_else(|| io::Error::other("invalid host"))?;
        let addresses = (host, 0).to_socket_addrs();
        // Sysmon names the process of a DNS query when the event is delivered, up to a few
        // seconds after the query. A program that has already exited is recorded as
        // <unknown process> with a zero ProcessGuid, which cannot be attributed.
        std::thread::sleep(std::time::Duration::from_secs(5));
        let addr = addresses?
            .find(|addr| addr.is_ipv4())
            .ok_or_else(|| io::Error::other("missing IPv4 address"))?;
        println!("{}", addr.ip());
        return Ok(());
    }
    if op == "library" || op == "image_fixture" || op == "component_image" {
        let (name, flags) = if op != "library" {
            let basename = if op == "component_image" {
                "component-image-fixture.dll"
            } else {
                "ShellChromeAPI.dll"
            };
            (std::env::current_dir()?.join(basename), 1) // DONT_RESOLVE_DLL_REFERENCES
        } else {
            (
                std::path::PathBuf::from("vss_ps.dll"),
                LOAD_LIBRARY_SEARCH_SYSTEM32,
            )
        };
        unsafe {
            let module = LoadLibraryExW(wide(name.as_os_str()).as_ptr(), ptr::null_mut(), flags);
            if module.is_null() {
                return Err(io::Error::last_os_error());
            }
            let mut path = [0u16; 260];
            let n = GetModuleFileNameW(module, path.as_mut_ptr(), path.len() as u32) as usize;
            let closed = FreeLibrary(module);
            if n == 0 || n == path.len() || closed == 0 {
                return Err(io::Error::other("module receipt failed"));
            }
            println!("{}", String::from_utf16_lossy(&path[..n]));
        }
        return Ok(());
    }
    if op == "pipe" {
        unsafe {
            let handle = CreateNamedPipeW(
                wide(arg).as_ptr(),
                PIPE_ACCESS_OUTBOUND | FILE_FLAG_FIRST_PIPE_INSTANCE,
                PIPE_TYPE_BYTE | PIPE_REJECT_REMOTE_CLIENTS,
                1,
                256,
                256,
                1000,
                ptr::null(),
            );
            if handle == INVALID_HANDLE_VALUE {
                return Err(io::Error::last_os_error());
            }
            // Own the HANDLE before performing fallible filesystem or pipe I/O.
            use std::io::Write;
            use std::os::windows::io::FromRawHandle;
            let mut pipe = fs::File::from_raw_handle(handle);
            fs::write("ready", [])?;
            if ConnectNamedPipe(handle, ptr::null_mut()) == 0
                && GetLastError() != ERROR_PIPE_CONNECTED
            {
                return Err(io::Error::last_os_error());
            }
            let data: Vec<u8> = value
                .encode_wide()
                .flat_map(|unit| unit.to_le_bytes())
                .collect();
            pipe.write_all(&data)?;
            if FlushFileBuffers(handle) == 0 {
                return Err(io::Error::last_os_error());
            }
        }
        return Ok(());
    }
    if op == "dword" || op == "string" {
        unsafe {
            let mut key = ptr::null_mut();
            let status = RegOpenKeyExW(
                HKEY_CURRENT_USER,
                wide(arg).as_ptr(),
                0,
                KEY_SET_VALUE,
                &mut key,
            );
            if status != 0 {
                return Err(io::Error::from_raw_os_error(status as i32));
            }
            let (kind, data) = if op == "dword" {
                (REG_DWORD, 1u32.to_le_bytes().to_vec())
            } else {
                (
                    REG_SZ,
                    wide(OsStr::new(r"C:\Users\Public\TelemetryFixture.txt"))
                        .into_iter()
                        .flat_map(|c| c.to_le_bytes())
                        .collect(),
                )
            };
            let status = RegSetValueExW(
                key,
                wide(value).as_ptr(),
                0,
                kind,
                data.as_ptr(),
                data.len() as u32,
            );
            RegCloseKey(key);
            if status != 0 {
                return Err(io::Error::from_raw_os_error(status as i32));
            }
        }
        return Ok(());
    }
    Err(io::Error::other("unknown operation"))
}

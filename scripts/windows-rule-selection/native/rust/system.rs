use std::{ffi::OsStr, fs, io, net::ToSocketAddrs, os::windows::ffi::OsStrExt, ptr};
use windows_sys::Win32::{
    Foundation::*,
    Storage::FileSystem::*,
    System::{LibraryLoader::*, Pipes::*, Registry::*},
};

fn wide(text: &OsStr) -> Vec<u16> {
    text.encode_wide().chain(Some(0)).collect()
}
pub fn perform(op: &OsStr, arg: &OsStr, value: &OsStr) -> io::Result<()> {
    if op == "dns" {
        let host = arg
            .to_str()
            .ok_or_else(|| io::Error::other("invalid host"))?;
        let addr = (host, 0)
            .to_socket_addrs()?
            .find(|addr| addr.is_ipv4())
            .ok_or_else(|| io::Error::other("missing IPv4 address"))?;
        println!("{}", addr.ip());
        return Ok(());
    }
    if op == "library" {
        unsafe {
            let module = LoadLibraryExW(
                wide(OsStr::new("vss_ps.dll")).as_ptr(),
                ptr::null_mut(),
                LOAD_LIBRARY_SEARCH_SYSTEM32,
            );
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

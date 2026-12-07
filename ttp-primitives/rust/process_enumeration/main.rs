//! process_enumeration primitive: enumerate running processes.
//!
//! Discovery of other processes is a ubiquitous post-compromise primitive. Each
//! platform uses its canonical mechanism, matching the C, C++ and Go primitives:
//!
//! - Linux walks /proc: each numeric subdirectory is a live pid. This exercises
//!   the directory-read telemetry path against the kernel's process table
//!   (openat/getdents on /proc) rather than any single process event.
//! - Windows takes a Toolhelp32 process snapshot and walks it
//!   (CreateToolhelp32Snapshot + Process32FirstW/Process32NextW). std has no
//!   process-listing API, so the kernel32 entry points are declared directly --
//!   native API only, no third-party crate.
//!
//! Self-contained and read-only: it counts the processes and exits 0 as long as
//! at least one is visible.

#[cfg(not(windows))]
fn count_processes() -> usize {
    let entries = std::fs::read_dir("/proc").expect("open /proc");
    let mut pids = 0usize;
    for entry in entries.flatten() {
        let name = entry.file_name();
        let name = name.to_string_lossy();
        if !name.is_empty() && name.chars().all(|c| c.is_ascii_digit()) {
            pids += 1;
        }
    }
    pids
}

#[cfg(windows)]
mod toolhelp {
    use std::ffi::c_void;

    pub type Handle = *mut c_void;
    pub const INVALID_HANDLE_VALUE: Handle = -1isize as Handle;
    pub const TH32CS_SNAPPROCESS: u32 = 0x0000_0002;
    const MAX_PATH: usize = 260;

    /// PROCESSENTRY32W, laid out exactly as in tlhelp32.h.
    #[repr(C)]
    pub struct ProcessEntry32W {
        pub dw_size: u32,
        pub cnt_usage: u32,
        pub th32_process_id: u32,
        pub th32_default_heap_id: usize,
        pub th32_module_id: u32,
        pub cnt_threads: u32,
        pub th32_parent_process_id: u32,
        pub pc_pri_class_base: i32,
        pub dw_flags: u32,
        pub sz_exe_file: [u16; MAX_PATH],
    }

    #[link(name = "kernel32")]
    extern "system" {
        pub fn CreateToolhelp32Snapshot(flags: u32, process_id: u32) -> Handle;
        pub fn Process32FirstW(snapshot: Handle, entry: *mut ProcessEntry32W) -> i32;
        pub fn Process32NextW(snapshot: Handle, entry: *mut ProcessEntry32W) -> i32;
        pub fn CloseHandle(handle: Handle) -> i32;
    }
}

#[cfg(windows)]
fn count_processes() -> usize {
    use toolhelp::*;
    // SAFETY: plain kernel32 calls on a snapshot handle this function owns and
    // closes; the entry is zero-initialised with dwSize set as the API requires.
    unsafe {
        let snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
        if snap == INVALID_HANDLE_VALUE {
            return 0;
        }
        let mut entry: ProcessEntry32W = std::mem::zeroed();
        entry.dw_size = std::mem::size_of::<ProcessEntry32W>() as u32;
        let mut procs = 0usize;
        if Process32FirstW(snap, &mut entry) != 0 {
            loop {
                procs += 1;
                if Process32NextW(snap, &mut entry) == 0 {
                    break;
                }
            }
        }
        CloseHandle(snap);
        procs
    }
}

fn main() {
    std::process::exit(if count_processes() > 0 { 0 } else { 1 });
}

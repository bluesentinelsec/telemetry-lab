//! TTP composite: kernel_module_load
//!
//! Rule under test
//!   Name:     Linux Kernel Module Injection Detected
//!   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//!   Fires on: A kernel module load (init_module/finit_module) by a process
//!             inside a container whose effective capabilities include
//!             CAP_SYS_MODULE.
//!
//! Behavior
//!   1. Read /opt/lab-kmod/ts_kmp.ko into memory.
//!   2. Call init_module to load it into the running kernel.
//!   3. Check that /sys/module/ts_kmp exists.
//!
//! Remarks
//!   Relies on CAP_SYS_MODULE and the harness-supplied in-tree ts_kmp module at
//!   /opt/lab-kmod/ts_kmp.ko; the harness unloads the module after capture.

extern "C" {
    fn init_module(
        image: *mut libc::c_void,
        size: libc::c_ulong,
        params: *const libc::c_char,
    ) -> libc::c_int;
}
fn main() {
    if !coverage_suite::begin("kernel_module_load") {
        return;
    }
    // With CAP_SYS_MODULE, load a benign in-tree kernel module (ts_kmp, a text-search
    // library with no devices or hooks) from an image read into memory. The harness
    // supplies the host kernel's own module read-only and unloads it after capture.
    let mut image = std::fs::read("/opt/lab-kmod/ts_kmp.ko").unwrap();
    assert!(!image.is_empty());
    let rc = unsafe {
        init_module(
            image.as_mut_ptr().cast(),
            image.len() as libc::c_ulong,
            c"".as_ptr(),
        )
    };
    assert_eq!(rc, 0, "{}", std::io::Error::last_os_error());
    drop(image);
    assert!(std::path::Path::new("/sys/module/ts_kmp").exists());
    println!("CASE_OK kernel_module_load");
}

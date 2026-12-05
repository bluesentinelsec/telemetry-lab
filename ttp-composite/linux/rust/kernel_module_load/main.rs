// Target rule: Linux Kernel Module Injection Detected
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.

// The libc crate has no binding; glibc and musl export the init_module wrapper but
// declare it in no header, so it is declared here as the C version does.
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

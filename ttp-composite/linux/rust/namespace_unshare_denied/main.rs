//! TTP composite: namespace_unshare_denied
//!
//! Rule under test
//!   Name:     Change namespace privileges via unshare
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: An unshare syscall by a process inside a container whose
//!             permitted capabilities do not include CAP_SYS_ADMIN.
//!
//! Behavior
//!   1. Call unshare with CLONE_NEWNET.
//!
//! Remarks
//!   The unshare call is expected to fail with EPERM; the rule matches the
//!   unshare syscall event itself, not a successful namespace change.

use coverage_suite as fixture;
use std::os::unix::fs::MetadataExt;
fn main() {if !fixture::begin("namespace_unshare_denied") {return;}
let before=std::fs::metadata("/proc/thread-self/ns/net").unwrap().ino();
assert_eq!(unsafe {libc::unshare(libc::CLONE_NEWNET)},-1); assert_eq!(std::io::Error::last_os_error().raw_os_error(),Some(libc::EPERM)); assert_eq!(before,std::fs::metadata("/proc/thread-self/ns/net").unwrap().ino());
println!("CASE_OK namespace_unshare_denied");
}

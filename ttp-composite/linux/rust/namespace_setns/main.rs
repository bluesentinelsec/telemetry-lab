//! TTP composite: namespace_setns
//!
//! Rule under test
//!   Name:     Change thread namespace
//!   Ruleset:  Falco rules, commit e822409d (falco-incubating_rules.yaml)
//!   Fires on: A setns syscall by a named process (changing its namespace),
//!             outside the known container-runtime and orchestration tools.
//!
//! Behavior
//!   1. Open the prepared network-namespace file /tmp/lab/netns.
//!   2. Call setns on that descriptor with CLONE_NEWNET to join the namespace.
//!
//! Remarks
//!   Depends on a namespace file bind-mounted at /tmp/lab/netns and on
//!   CAP_SYS_ADMIN, both provided by the harness for this case.

use coverage_suite as fixture;
use std::os::unix::fs::MetadataExt;
use std::os::fd::AsRawFd;
fn main() {if !fixture::begin("namespace_setns") {return;}
let before=std::fs::metadata("/proc/thread-self/ns/net").unwrap().ino();
let f=std::fs::File::open("/tmp/lab/netns").unwrap(); let target=f.metadata().unwrap().ino(); assert_ne!(before,target); assert_eq!(unsafe {libc::setns(f.as_raw_fd(),libc::CLONE_NEWNET)},0);
 assert_eq!(std::fs::metadata("/proc/thread-self/ns/net").unwrap().ino(),target);
println!("CASE_OK namespace_setns");
}

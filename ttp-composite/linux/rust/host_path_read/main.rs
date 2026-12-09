//! TTP composite: host_path_read
//!
//! Rule under test
//!   Name:     Container Access to Host Sensitive Paths
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A process inside a container opening a path under /host/,
//!             /rootfs/, or /hostfs/ for reading or writing.
//!
//! Behavior
//!   1. Open /host/telemetry-lab/fixture for reading and compare its bytes to
//!      the fixture payload.
//!
//! Remarks
//!   The path is a read-only bind mount of a host fixture provided by the
//!   harness.

use coverage_suite as fixture;
fn main() {if !fixture::begin("host_path_read") {return;}
fixture::read_file("/host/telemetry-lab/fixture");
println!("CASE_OK host_path_read");
}

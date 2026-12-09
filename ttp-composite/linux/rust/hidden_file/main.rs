//! TTP composite: hidden_file
//!
//! Rule under test
//!   Name:     Create Hidden Files or Directories
//!   Ruleset:  Falco rules, commit e822409d (falco-sandbox_rules.yaml)
//!   Fires on: A hidden file or directory being created (a file opened with
//!             O_CREAT, or a mkdir or rename, whose path contains a /.-prefixed
//!             component), outside stock-excluded hidden directories.
//!
//! Behavior
//!   1. Create /tmp/lab/.hidden-fixture with open(O_CREAT|O_EXCL) and write the
//!      fixture payload.

fn main(){if !coverage_suite::begin("hidden_file"){return;}
coverage_suite::write_file("/tmp/lab/.hidden-fixture"); coverage_suite::read_file("/tmp/lab/.hidden-fixture");
println!("CASE_OK hidden_file");}

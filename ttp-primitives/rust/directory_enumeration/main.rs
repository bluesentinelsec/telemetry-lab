//! TTP primitive: directory_enumeration
//!
//!   List the entries of a directory, exercising the directory-read telemetry
//!   path.
//!
//! Behavior
//!   1. Open the filesystem root directory (/ on Linux, C:\ on Windows).
//!   2. Read every entry in it and count them.
//!   3. Exit 0 if at least one entry is read, nonzero otherwise.
//!
//! Remarks
//!   The root directory is always present and is only read, so the primitive is
//!   deterministic and needs no setup. Uses std::fs::read_dir.

use std::fs;

fn main() {
    let root = if cfg!(windows) { "C:\\" } else { "/" };
    let entries = fs::read_dir(root).expect("open filesystem root");
    let count = entries.flatten().count();
    std::process::exit(if count > 0 { 0 } else { 1 });
}

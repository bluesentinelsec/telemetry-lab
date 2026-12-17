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

fn count_entries(path: impl AsRef<std::path::Path>) -> std::io::Result<usize> {
    fs::read_dir(path)?.try_fold(0, |count, entry| entry.map(|_| count + 1))
}

fn main() {
    let root = if cfg!(windows) { "C:\\" } else { "/" };
    let count = count_entries(root).expect("read filesystem root");
    std::process::exit(if count > 0 { 0 } else { 1 });
}

#[cfg(test)]
#[path = "tests/unit/mod.rs"]
mod tests;

//! directory_enumeration primitive: list the entries of a directory.
//!
//! Filesystem discovery -- listing a directory -- is a recurring reconnaissance
//! primitive. It exercises the directory-read telemetry path (openat + getdents
//! on Linux; FindFirstFileExW/FindNextFileW on Windows) distinctly from
//! file_io's open/read/write of a single file. The filesystem root ("/" or C:\)
//! is always present and only read here, so the primitive is deterministic and
//! needs no setup. Same roots as the C, C++ and Go primitives.

use std::fs;

fn main() {
    let root = if cfg!(windows) { "C:\\" } else { "/" };
    let entries = fs::read_dir(root).expect("open filesystem root");
    let count = entries.flatten().count();
    std::process::exit(if count > 0 { 0 } else { 1 });
}

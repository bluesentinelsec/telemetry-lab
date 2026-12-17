//! TTP primitive: file_io
//!
//!   Write a temporary file and read it back, exercising the file-I/O telemetry
//!   family.
//!
//! Behavior
//!   1. Create a file in the system temporary directory.
//!   2. Write the 14 bytes "telemetry-lab\n" to it and close it.
//!   3. Reopen the file and read the contents back.
//!   4. Delete the file.
//!
//! Remarks
//!   The primitive creates its own file, so it takes no arguments and depends
//!   on no existing state. Uses the fixed name ttp_file_io.dat under
//!   std::env::temp_dir(), with std::fs::write, std::fs::read and
//!   std::fs::remove_file.

use std::env;
use std::fs;

fn main() {
    let path = env::temp_dir().join("ttp_file_io.dat");
    fs::write(&path, b"telemetry-lab\n").expect("write temp file");
    let contents = fs::read(&path).expect("read temp file");
    fs::remove_file(&path).expect("delete temp file");
    if contents != b"telemetry-lab\n" {
        std::process::exit(1);
    }
}

//! TTP primitive: pipe_ipc
//!
//!   Pass a message through an anonymous pipe, exercising the pipe, read, and
//!   write telemetry family.
//!
//! Behavior
//!   1. Create an anonymous pipe.
//!   2. Write the 14 bytes "telemetry-lab\n" to the write end.
//!   3. Read 14 bytes back from the read end in the same process.
//!   4. Exit 0 if the bytes read equal the bytes written, nonzero otherwise.
//!
//! Remarks
//!   Both ends of the pipe stay in the one process; no child process and no
//!   thread is created. Uses std::io::pipe (stable since Rust 1.87). Closes the
//!   write end before reading, whereas the other implementations read first and
//!   close both ends afterward.

use std::io::{Read, Write};

fn main() {
    let msg = b"telemetry-lab\n";
    let (mut reader, mut writer) = std::io::pipe().expect("create pipe");
    writer.write_all(msg).expect("write to pipe");
    // Drop the writer so the read side sees EOF and read_exact can complete.
    drop(writer);

    let mut buf = vec![0u8; msg.len()];
    reader.read_exact(&mut buf).expect("read from pipe");
    std::process::exit(if buf == msg { 0 } else { 1 });
}

//! TTP primitive: thread_create
//!
//!   Create one worker and wait for it to finish, exercising the
//!   thread-lifecycle telemetry path.
//!
//! Behavior
//!   1. Start one worker that does nothing (an operating-system thread in C,
//!      C++ and Rust; a goroutine in Go).
//!   2. Wait for the worker to finish.
//!   3. Exit 0.
//!
//! Remarks
//!   Uses std::thread::spawn and JoinHandle::join.

use std::thread;

fn main() {
    let handle = thread::spawn(|| {});
    handle.join().expect("join worker thread");
}

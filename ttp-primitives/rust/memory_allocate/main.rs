//! TTP primitive: memory_allocate
//!
//!   Allocate and touch a large heap buffer, exercising the memory-mapping
//!   telemetry path.
//!
//! Behavior
//!   1. Allocate one heap buffer of 64 MiB (67,108,864 bytes).
//!   2. Write one byte at every 4096-byte offset so that each page of the
//!      buffer is faulted in.
//!
//! Remarks
//!   The request is large enough that on Linux the allocator obtains the memory
//!   from the kernel with a fresh mmap instead of reusing its free list. Uses
//!   vec![0u8; N], which requests zeroed memory from the allocator backed by
//!   libc; std::hint::black_box keeps the allocation from being optimized away,
//!   and drop frees the buffer before exit.

use std::hint::black_box;

const ALLOC_BYTES: usize = 64 << 20; // 64 MiB
const PAGE: usize = 4096;

fn main() {
    let mut buf = vec![0u8; ALLOC_BYTES];
    let mut i = 0;
    while i < ALLOC_BYTES {
        buf[i] = i as u8;
        i += PAGE;
    }
    // Prevent the allocation + touch loop from being optimised away.
    black_box(&buf);
    drop(buf);
}

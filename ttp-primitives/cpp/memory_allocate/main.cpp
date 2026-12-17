/*
 * TTP primitive: memory_allocate
 *
 *   Allocate and touch a large heap buffer, exercising the memory-mapping
 *   telemetry path.
 *
 * Behavior
 *   1. Allocate one heap buffer of 64 MiB (67,108,864 bytes).
 *   2. Write one byte at every 4096-byte offset so that each page of the
 *      buffer is faulted in.
 *
 * Remarks
 *   The request is large enough that on Linux the allocator obtains the memory
 *   from the kernel with a fresh mmap instead of reusing its free list. Uses
 *   std::vector<char>, a C++ standard-library type, so libstdc++ or libc++ is
 *   linked naturally and no explicit anchor is needed. The vector constructor
 *   zero-fills the whole buffer before the touch loop runs, and the destructor
 *   frees it at the end of main. The vector's allocator bottoms out in the C
 *   runtime allocator.
 */

#include <vector>

namespace {
constexpr std::size_t kAllocBytes = 64u * 1024u * 1024u;
constexpr std::size_t kPage = 4096u;
}  // namespace

int main() {
    std::vector<char> buf(kAllocBytes);
    // Preserve each page write in optimized builds.
    volatile char* pages = buf.data();
    for (std::size_t i = 0; i < kAllocBytes; i += kPage) {
        pages[i] = 1;
    }
    return 0;
}

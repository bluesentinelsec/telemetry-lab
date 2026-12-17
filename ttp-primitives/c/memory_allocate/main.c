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
 *   malloc and free from the C runtime, so the allocator is that of the linked
 *   libc (glibc or musl); the buffer is freed before exit.
 */

#include <stdlib.h>
#include <string.h>

#define ALLOC_BYTES (64u * 1024u * 1024u)
#define PAGE 4096u

int main(void) {
    unsigned char *buf = malloc(ALLOC_BYTES);
    if (!buf) {
        return 1;
    }
    /* Keep page faults observable even when the buffer is immediately freed. */
    volatile unsigned char *pages = buf;
    for (size_t i = 0; i < ALLOC_BYTES; i += PAGE) {
        pages[i] = 1;
    }
    free(buf);
    return 0;
}

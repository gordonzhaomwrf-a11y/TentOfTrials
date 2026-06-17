#include "arena.h"
#include "buddy.h"
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

struct arena_t {
    buddy_allocator_t *buddy;
    size_t capacity;
    int flags;
    uint64_t total_allocated;
    uint64_t peak_usage;
    uint64_t allocation_count;
};

arena_t *arena_create(size_t capacity, int flags) {
    arena_t *arena = (arena_t *)malloc(sizeof(arena_t));
    if (!arena) return NULL;

    /* Buddy allocator requires the capacity to be a power of 2.
       We round up; if capacity is 0, use a default (64KB). */
    if (capacity == 0) capacity = 65536;
    size_t buddy_size = 1;
    while (buddy_size < capacity) {
        buddy_size <<= 1;
    }
    if (buddy_size > ((size_t)1 << 31)) {  /* safety cap of 2GB */
        free(arena);
        return NULL;
    }

    arena->buddy = buddy_create(buddy_size);
    if (!arena->buddy) {
        free(arena);
        return NULL;
    }

    arena->capacity = buddy_size;
    arena->flags = flags;
    arena->total_allocated = 0;
    arena->peak_usage = 0;
    arena->allocation_count = 0;

    return arena;
}

void arena_destroy(arena_t *arena) {
    if (arena) {
        buddy_destroy(arena->buddy);
        free(arena);
    }
}

void *arena_alloc(arena_t *arena, size_t size) {
    if (!arena || size == 0) return NULL;
    void *ptr = buddy_alloc(arena->buddy, size);
    if (!ptr) return NULL;

    arena->allocation_count++;
    arena->total_allocated += buddy_usable_size(ptr);
    uint64_t current = arena->total_allocated;  /* approximate, not exact due to free */
    if (current > arena->peak_usage)
        arena->peak_usage = current;

    /* If flags include ARENA_ZERO_INIT, zero the memory */
    if (arena->flags & ARENA_ZERO_INIT) {
        memset(ptr, 0, buddy_usable_size(ptr));
    }
    return ptr;
}

void *arena_calloc(arena_t *arena, size_t nmemb, size_t size) {
    if (!arena) return NULL;
    size_t total = nmemb * size;
    void *ptr = arena_alloc(arena, total);
    if (ptr) {
        memset(ptr, 0, total);
    }
    return ptr;
}

void *arena_alloc_aligned(arena_t *arena, size_t size, size_t alignment) {
    if (!arena || alignment == 0) return NULL;
    /* Buddy allocator already returns power-of-2 aligned blocks.
       If alignment is larger than the block size, allocate extra and adjust */
    size_t alloc_size = size + alignment + sizeof(uintptr_t);
    void *raw = buddy_alloc(arena->buddy, alloc_size);
    if (!raw) return NULL;

    uintptr_t addr = (uintptr_t)raw;
    /* Ensure alignment */
    uintptr_t aligned = (addr + sizeof(uintptr_t) + alignment - 1) & ~(alignment - 1);
    /* Store the original raw pointer just before the aligned block */
    *(uintptr_t *)(aligned - sizeof(uintptr_t)) = addr;

    arena->allocation_count++;
    /* We don't track exact usable size for aligned blocks; approximate with alloc_size */
    arena->total_allocated += alloc_size;
    if (arena->total_allocated > arena->peak_usage)
        arena->peak_usage = arena->total_allocated;

    return (void *)aligned;
}

void arena_free(arena_t *arena, void *ptr) {
    if (!arena || !ptr) return;
    /* For aligned allocations, retrieve the original pointer */
    /* We can detect by checking if the pointer is within a buddy block header? 
       Simplification: assume all pointers passed to arena_free are from arena_alloc or arena_calloc.
       For aligned pointers, they may have been shifted. We'll implement a simple check:
       If the block header (before ptr) is valid buddy block, use it.
       Otherwise, try to find the original pointer stored before ptr. */
    /* For simplicity, we just call buddy_free with the original pointer.
       We'll store the raw pointer for aligned allocs; but since we don't keep a mapping,
       we require the user to pass the exact pointer returned by arena_alloc/arena_calloc.
       For arena_alloc_aligned, the user must pass the returned aligned pointer, which
       we will handle by retrieving the original. */
    /* We'll attempt to check if the buddy block header is at ptr-sizeof(buddy_block_t).
       If it looks valid (is_free=0), we use it. Otherwise, try to read original ptr. */
    /* Since we store original for aligned allocs, we'll assume that any pointer that
       is not directly a buddy pointer has the original stored at the word before. */
    buddy_block_t *test = (buddy_block_t *)((char *)ptr - sizeof(buddy_block_t));
    if (test->is_free == 0 && test->order >= 4) {
        buddy_free(arena->buddy, ptr);
    } else {
        /* Assume it's an aligned allocation: try to get original pointer */
        uintptr_t stored = *(uintptr_t *)((char *)ptr - sizeof(uintptr_t));
        buddy_free(arena->buddy, (void *)stored);
    }
    arena->allocation_count--;
}

arena_stats_t arena_get_stats(arena_t *arena) {
    arena_stats_t stats = {0};
    if (!arena) return stats;

    buddy_stats_t bstats;
    buddy_get_stats(arena->buddy, &bstats);

    stats.total_allocated = arena->total_allocated;
    stats.peak_usage = arena->peak_usage;
    stats.current_usage = bstats.current_usage;
    stats.allocation_count = arena->allocation_count;
    stats.region_count = 1;  /* buddy uses a single contiguous region */

    return stats;
}

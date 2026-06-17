#ifndef ARENA_H
#define ARENA_H

#include <stddef.h>
#include <stdint.h>

/* Arena allocator flags */
#define ARENA_ZERO_INIT  (1 << 0)

/* Opaque arena type */
typedef struct arena_t arena_t;

/* Statistics structure */
typedef struct arena_stats {
    uint64_t total_allocated;   /* Total bytes allocated (including overhead) */
    uint64_t peak_usage;        /* Maximum current usage */
    uint64_t current_usage;     /* Currently allocated bytes */
    uint64_t allocation_count;  /* Number of live allocations */
    uint64_t region_count;      /* Number of memory regions (buddy: always 1) */
} arena_stats_t;

/* Create an arena with given capacity (in bytes) and flags.
   For buddy allocator, capacity is rounded up to next power of 2. */
arena_t *arena_create(size_t capacity, int flags);

/* Destroy the arena and free all memory. */
void arena_destroy(arena_t *arena);

/* Allocate `size` bytes from the arena. Returns NULL on failure. */
void *arena_alloc(arena_t *arena, size_t size);

/* Allocate zero-initialized memory for an array of `nmemb` elements of `size` bytes. */
void *arena_calloc(arena_t *arena, size_t nmemb, size_t size);

/* Allocate memory with specified alignment. */
void *arena_alloc_aligned(arena_t *arena, size_t size, size_t alignment);

/* Free a previously allocated block. */
void arena_free(arena_t *arena, void *ptr);

/* Get arena statistics. */
arena_stats_t arena_get_stats(arena_t *arena);

#endif /* ARENA_H */

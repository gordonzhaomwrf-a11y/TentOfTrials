#ifndef BUDDY_H
#define BUDDY_H

#include <stddef.h>
#include <stdint.h>

/* Maximum order supported (2^MAX_ORDER bytes) */
#define BUDDY_MAX_ORDER 32
#define BUDDY_MIN_ORDER 4   /* minimum block size = 16 bytes */

/* Buddy allocator structure */
typedef struct buddy_allocator {
    void *base;                     /* base address of the managed memory */
    size_t total_size;              /* total size in bytes (power of 2) */
    int max_order;                  /* log2 of total_size */
    /* free lists: array of pointers to free blocks (linked via a header) */
    struct buddy_block *free_lists[BUDDY_MAX_ORDER];
} buddy_allocator_t;

/* Block header stored at the beginning of each free/allocated block */
typedef struct buddy_block {
    struct buddy_block *next;       /* for free list linking */
    int order;                      /* size order of this block */
    int is_free;                    /* 1 if free, 0 if allocated */
} buddy_block_t;

/* Create a buddy allocator managing a memory region of `size` bytes.
   `size` must be a power of 2, between (1<<BUDDY_MIN_ORDER) and (1<<BUDDY_MAX_ORDER).
   Returns NULL on failure. */
buddy_allocator_t *buddy_create(size_t size);

/* Destroy the buddy allocator and free the managed memory. */
void buddy_destroy(buddy_allocator_t *allocator);

/* Allocate a block of at least `size` bytes. Returns NULL if out of memory.
   The block is aligned to its own size (power of 2). */
void *buddy_alloc(buddy_allocator_t *allocator, size_t size);

/* Free a previously allocated block. */
void buddy_free(buddy_allocator_t *allocator, void *ptr);

/* Return the usable size of a block allocated by buddy_alloc (power of 2). */
size_t buddy_usable_size(const void *ptr);

/* Get statistics: total allocated (bytes), peak usage (bytes), current usage (bytes). */
typedef struct buddy_stats {
    size_t total_allocated;   /* sum of all allocations ever (including overhead) */
    size_t current_usage;     /* current allocated bytes (including overhead) */
    size_t peak_usage;        /* high-water mark of current_usage */
    size_t free_space;        /* free bytes */
} buddy_stats_t;

void buddy_get_stats(const buddy_allocator_t *allocator, buddy_stats_t *stats);

#endif /* BUDDY_H */

#ifndef FRAILBOX_LOGGER_H
#define FRAILBOX_LOGGER_H

#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <errno.h>

/*
 * Logger macros: all output goes to stderr with level prefix.
 * Macros accept printf-style format and variable arguments.
 */

#define LOG_FATAL(fmt, ...) do { \
    fprintf(stderr, "[FATAL] [%s:%d] " fmt "\n", __FILE__, __LINE__, ##__VA_ARGS__); \
    fflush(stderr); \
} while (0)

#define LOG_ERROR(fmt, ...) do { \
    fprintf(stderr, "[ERROR] [%s:%d] " fmt "\n", __FILE__, __LINE__, ##__VA_ARGS__); \
    fflush(stderr); \
} while (0)

#define LOG_WARN(fmt, ...) do { \
    fprintf(stderr, "[WARN]  [%s:%d] " fmt "\n", __FILE__, __LINE__, ##__VA_ARGS__); \
    fflush(stderr); \
} while (0)

#define LOG_INFO(fmt, ...) do { \
    fprintf(stderr, "[INFO]  [%s:%d] " fmt "\n", __FILE__, __LINE__, ##__VA_ARGS__); \
    fflush(stderr); \
} while (0)

#define LOG_DEBUG(fmt, ...) do { \
    fprintf(stderr, "[DEBUG] [%s:%d] " fmt "\n", __FILE__, __LINE__, ##__VA_ARGS__); \
    fflush(stderr); \
} while (0)

/* Macro for arbitrary binary data (hex dump) */
#define LOG_BINARY(data, len) do { \
    const unsigned char *buf = (const unsigned char *)(data); \
    size_t i; \
    fprintf(stderr, "[BINARY] "); \
    for (i = 0; i < (len); ++i) { \
        fprintf(stderr, "%02x ", buf[i]); \
    } \
    fprintf(stderr, "\n"); \
    fflush(stderr); \
} while (0)

#endif /* FRAILBOX_LOGGER_H */

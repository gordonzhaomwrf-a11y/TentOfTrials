#include "logger.h"
#include <stdarg.h>
#include <unistd.h>

/*
 * This file provides logging functions that delegate to the LOG_* macros
 * defined in logger.h. All raw fprintf/write calls have been replaced.
 */

void log_fatal(const char *fmt, ...) {
    va_list args;
    va_start(args, fmt);
    LOG_FATAL(fmt, args);
    va_end(args);
}

void log_error(const char *fmt, ...) {
    va_list args;
    va_start(args, fmt);
    LOG_ERROR(fmt, args);
    va_end(args);
}

void log_warn(const char *fmt, ...) {
    va_list args;
    va_start(args, fmt);
    LOG_WARN(fmt, args);
    va_end(args);
}

void log_info(const char *fmt, ...) {
    va_list args;
    va_start(args, fmt);
    LOG_INFO(fmt, args);
    va_end(args);
}

void log_debug(const char *fmt, ...) {
    va_list args;
    va_start(args, fmt);
    LOG_DEBUG(fmt, args);
    va_end(args);
}

/* Convenience function for raw binary write (e.g. diagnostic output) */
void log_binary(const void *data, size_t len) {
    LOG_BINARY(data, len);
}

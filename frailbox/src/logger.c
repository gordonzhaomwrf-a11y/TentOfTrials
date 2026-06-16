#include <stdio.h>
#include <stdarg.h>
#include <time.h>
#include <string.h>
#include <unistd.h>
#include "logger.h"

void log_error(const char *msg) {
    LOG_ERROR("[ERROR] %s\n", msg);
}

void log_info(const char *msg) {
    LOG_INFO("[INFO] %s\n", msg);
}

void log_debug(const char *msg) {
    LOG_DEBUG("[DEBUG] %s\n", msg);
}

void log_raw(const char *data, size_t len) {
    // 使用宏输出原始数据，避免直接调用 write
    LOG_DEBUG("%.*s", (int)len, data);
}

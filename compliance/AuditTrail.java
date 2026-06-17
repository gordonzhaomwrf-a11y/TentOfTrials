package com.tentoftrials.compliance;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * AuditTrail 负责记录和存储审计轨迹。
 * 原 ComplianceAuditor 中与审计日志相关的功能迁移至此。
 */
public class AuditTrail {

    private final List<AuditEntry> entries = new ArrayList<>();

    /**
     * 记录一条审计条目。
     * @param action 操作描述
     * @param detail 详细内容
     */
    public void record(String action, String detail) {
        entries.add(new AuditEntry(LocalDateTime.now(), action, detail));
    }

    /**
     * 获取所有审计条目。
     * @return 审计条目列表
     */
    public List<AuditEntry> getEntries() {
        return new ArrayList<>(entries);
    }

    public static class AuditEntry {
        private final LocalDateTime timestamp;
        private final String action;
        private final String detail;

        public AuditEntry(LocalDateTime timestamp, String action, String detail) {
            this.timestamp = timestamp;
            this.action = action;
            this.detail = detail;
        }

        public LocalDateTime getTimestamp() { return timestamp; }
        public String getAction() { return action; }
        public String getDetail() { return detail; }
    }
}

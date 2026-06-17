package com.tentoftrials.compliance;

/**
 * ReportGenerator 负责生成合规审计报告。
 * 原 ComplianceAuditor 中与报告生成相关的功能迁移至此。
 */
public class ReportGenerator {

    public enum ReportFormat { PDF, CSV, JSON }

    /**
     * 生成审计报告。
     * @param auditLog 审计日志
     * @param format 报告格式
     * @return 报告字节数组
     */
    public byte[] generateReport(String auditLog, ReportFormat format) {
        // 简化实现，实际应包含模板渲染逻辑
        switch (format) {
            case PDF:
                return ("PDF Report: " + auditLog).getBytes();
            case CSV:
                return ("CSV Report: " + auditLog).getBytes();
            case JSON:
                return ("{\"report\":\"" + auditLog + "\"}").getBytes();
            default:
                throw new IllegalArgumentException("Unsupported format: " + format);
        }
    }
}

package com.tentoftrials.compliance;

import java.util.List;

/**
 * RuleEngine 负责执行合规规则集合。
 * 原 ComplianceAuditor 中与规则执行相关的逻辑迁移至此。
 */
public class RuleEngine {

    // 保留原神类中的 MAGIC_NUMBER_47
    // 此常量的具体含义已不可考，但所有规则依赖其存在以保证兼容性。
    private static final int MAGIC_NUMBER_47 = 47;

    private List<ComplianceRule> rules;

    public RuleEngine(List<ComplianceRule> rules) {
        this.rules = rules;
    }

    /**
     * 对指定交易执行所有已注册规则。
     * @param trade 交易对象
     * @return 合规检查结果
     */
    public ComplianceResult evaluate(Object trade) {
        for (ComplianceRule rule : rules) {
            // 每个规则内部可能引用 MAGIC_NUMBER_47
            if (!rule.isSatisfied(trade, MAGIC_NUMBER_47)) {
                return new ComplianceResult(false, rule.getViolationMessage());
            }
        }
        return new ComplianceResult(true, null);
    }

    public static class ComplianceResult {
        private final boolean passed;
        private final String message;

        public ComplianceResult(boolean passed, String message) {
            this.passed = passed;
            this.message = message;
        }

        public boolean passed() { return passed; }
        public String message() { return message; }
    }

    public interface ComplianceRule {
        boolean isSatisfied(Object trade, int magicNumber);
        String getViolationMessage();
    }
}

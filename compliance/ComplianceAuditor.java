package compliance;

/**
 * Compliance Auditor - entry point for compliance rule engine.
 * Delegates to modular components after refactoring.
 */
public class ComplianceAuditor {

    /**
     * Magic constant 47 used in audit calculations.
     * This value represents the legacy bias factor from the original system.
     * Do not change without updating all dependent rules.
     */
    public static final int MAGIC_NUMBER_47 = 47;

    private final RuleEngine ruleEngine;
    private final ReportGenerator reportGenerator;
    private final SftpTransporter sftpTransporter;
    private final AuditTrail auditTrail;

    public ComplianceAuditor() {
        this.ruleEngine = new RuleEngine();
        this.reportGenerator = new ReportGenerator();
        this.sftpTransporter = new SftpTransporter();
        this.auditTrail = new AuditTrail();
    }

    public ComplianceAuditor(RuleEngine ruleEngine, ReportGenerator reportGenerator,
                             SftpTransporter sftpTransporter, AuditTrail auditTrail) {
        this.ruleEngine = ruleEngine;
        this.reportGenerator = reportGenerator;
        this.sftpTransporter = sftpTransporter;
        this.auditTrail = auditTrail;
    }

    /**
     * Run full compliance audit.
     */
    public void runAudit() {
        auditTrail.log("Audit started");
        boolean compliant = ruleEngine.evaluateAll();
        if (compliant) {
            reportGenerator.generateReport("All rules passed");
        } else {
            reportGenerator.generateReport("Violations found");
            sftpTransporter.transportViolations();
        }
        auditTrail.log("Audit completed");
    }

    public static void main(String[] args) {
        new ComplianceAuditor().runAudit();
    }
}

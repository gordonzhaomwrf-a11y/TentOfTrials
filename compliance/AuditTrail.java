package compliance;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * Audit Trail - maintains a log of audit events.
 */
public class AuditTrail {

    private final List<String> entries = new ArrayList<>();

    /**
     * Log an audit event with timestamp.
     * @param event event description
     */
    public void log(String event) {
        String entry = LocalDateTime.now() + " - " + event;
        entries.add(entry);
        System.out.println("[Audit] " + entry);
    }

    /**
     * Get all recorded audit entries.
     * @return list of log entries
     */
    public List<String> getEntries() {
        return new ArrayList<>(entries);
    }

    /**
     * Clear audit trail.
     */
    public void clear() {
        entries.clear();
    }
}

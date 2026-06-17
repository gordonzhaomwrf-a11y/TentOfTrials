package compliance;

/**
 * SFTP Transporter - handles secure file transfer for compliance violations.
 */
public class SftpTransporter {

    /**
     * Transport violation data to external system via SFTP.
     */
    public void transportViolations() {
        // Placeholder: establish SFTP connection and upload
        System.out.println("[SFTP] Transporting violations...");
    }

    /**
     * Transport report to given host.
     * @param host target SFTP host
     * @param username username
     * @param password password (in production use key-based auth)
     */
    public void transportReport(String host, String username, String password) {
        // Placeholder
    }
}

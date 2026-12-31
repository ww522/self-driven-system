CREATE TABLE IF NOT EXISTS auth_sessions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    token_hash CHAR(64) NOT NULL,
    credential_hash CHAR(64) NOT NULL,
    expires_at DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_auth_token (token_hash),
    INDEX idx_auth_expiry (expires_at)
) ENGINE=InnoDB CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS user_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    personality TEXT,                       -- JSON 数组
    education VARCHAR(255) DEFAULT '',
    skills TEXT,                            -- JSON 数组
    routine VARCHAR(255) DEFAULT '',
    interests TEXT,                         -- JSON 数组
    living_context VARCHAR(255) DEFAULT '',
    health_note TEXT,
    extra_note TEXT
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS life_stages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    stage_type VARCHAR(100) DEFAULT '',
    stage_description TEXT,
    directions TEXT,                        -- JSON 数组（1~3 个）
    challenges TEXT,
    weekly_goal TEXT,
    extra_note TEXT,
    active TINYINT NOT NULL DEFAULT 0
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    energy_level VARCHAR(20) DEFAULT '',
    available_time VARCHAR(20) DEFAULT '',
    mood TEXT,
    user_input TEXT,
    ai_response_raw MEDIUMTEXT,             -- AI 原始返回（JSON）
    chosen_action TEXT,
    feedback TEXT,
    prompt_tokens INT DEFAULT 0,
    completion_tokens INT DEFAULT 0
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS todo_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at VARCHAR(20) DEFAULT '',    -- 'YYYY-MM-DD'（保持与旧数据一致）
    title VARCHAR(255) NOT NULL,
    note TEXT,
    category VARCHAR(50) DEFAULT '其他',
    priority VARCHAR(10) DEFAULT '中',
    estimated_minutes INT,
    status VARCHAR(10) DEFAULT 'open'
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS steps (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    title VARCHAR(255) NOT NULL,
    done_when TEXT,
    minutes INT DEFAULT 0,
    status VARCHAR(10) DEFAULT 'pending',
    FOREIGN KEY (session_id) REFERENCES sessions(id)
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS completions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    action_title VARCHAR(255) NOT NULL,
    category VARCHAR(50) DEFAULT '其他'
) CHARACTER SET utf8mb4;

CREATE TABLE IF NOT EXISTS ai_calls (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    call_type VARCHAR(20) NOT NULL DEFAULT 'suggestion',
    prompt_text MEDIUMTEXT,                 -- 最终发给 AI 的完整提示词
    messages_json MEDIUMTEXT,               -- [{role, content}] 结构化消息
    response_raw MEDIUMTEXT,                -- AI 原始返回 / 兜底原因
    model VARCHAR(50) DEFAULT '',
    prompt_tokens INT DEFAULT 0,
    completion_tokens INT DEFAULT 0,
    fallback_reason TEXT
) CHARACTER SET utf8mb4;

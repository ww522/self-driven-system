ALTER TABLE steps
    ADD COLUMN action_title VARCHAR(255) NULL AFTER session_id;

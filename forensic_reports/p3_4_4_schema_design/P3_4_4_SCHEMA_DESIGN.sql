-- =============================================================================================
-- ROMALA AI TRADING — P3-4.4 SCHEMA DESIGN
-- DESIGN ONLY — NOT EXECUTED
-- =============================================================================================

CREATE TABLE repository_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    namespace TEXT NOT NULL,
    sequence_no INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    model_id TEXT,
    version_id TEXT,
    record_type TEXT,
    payload_json TEXT NOT NULL
);

CREATE INDEX idx_repository_records_namespace_sequence
    ON repository_records(namespace, sequence_no);

CREATE INDEX idx_repository_records_namespace_created
    ON repository_records(namespace, created_at);

CREATE INDEX idx_repository_records_model_id
    ON repository_records(model_id);

CREATE INDEX idx_repository_records_version_id
    ON repository_records(version_id);

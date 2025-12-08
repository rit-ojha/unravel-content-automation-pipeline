CREATE TABLE IF NOT EXISTS processed_files (
    file_id TEXT PRIMARY KEY,
    processed_at TIMESTAMP,
    batch_id TEXT
)
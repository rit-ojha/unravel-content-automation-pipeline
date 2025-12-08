CREATE TABLE IF NOT EXISTS file_metadata (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id TEXT UNIQUE,
    date TEXT,
    country TEXT,
    city TEXT,
    item TEXT,
    filename TEXT,
    media_type TEXT,
    extension TEXT,
    file_size INTEGER,
    
    -- Common metadata
    width INTEGER,
    height INTEGER,
    created_time TEXT,
    
    -- Image-specific (EXIF)
    camera_make TEXT,
    camera_model TEXT,
    gps_latitude REAL,
    gps_longitude REAL,
    
    -- Video-specific
    duration_ms INTEGER,
    
    -- Organization
    batch_id TEXT,
    destination_path TEXT,
    processed_at TIMESTAMP
)
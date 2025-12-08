"""SQLite database operations for file metadata and processing tracking."""

import sqlite3
from pathlib import Path
from utils.constants import DATA_PATH, SQL_PATH
from contextlib import contextmanager
from typing import Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

_db_check_warned = False


def get_db_path():
    """Get database file path, creating directory if needed.
    
    Returns:
        Path to database file.
    """
    Path(DATA_PATH).mkdir(parents=True, exist_ok=True)
    return Path(DATA_PATH) / "media_files_info.db"


def check_sql_path():
    """Verify SQL scripts directory exists.
    
    Returns:
        True if path exists.
        
    Raises:
        Exception: If SQL path not found.
    """
    sql_path = Path(SQL_PATH)
    if sql_path.exists() and sql_path.is_dir():
        return True
    else:
        raise Exception("ERROR: SQL path not found")


@contextmanager
def get_connection():
    """Context manager for database connections with automatic commit/rollback.
    
    Yields:
        SQLite connection with Row factory enabled.
    """
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def check_query_path(query_path: Path):
    """Verify SQL query file exists.
    
    Args:
        query_path: Path to SQL file.
        
    Returns:
        Path object if exists.
        
    Raises:
        Exception: If query file not found.
    """
    if not query_path.exists():
        raise Exception(f"Query path {query_path.name} not found")
    else:
        return query_path


def create_table(table_name: str, cursor):
    """Create database table from SQL script.
    
    Args:
        table_name: Name of table to create.
        cursor: Database cursor.
    """
    query_path = check_query_path(
        Path(SQL_PATH) / table_name / f"create_table_{table_name}.sql"
    )
    query = f"""{query_path.read_text()}"""
    cursor.execute(query)
    logger.debug(f"Table {table_name} created in database")


def initialize_db():
    """Initialize database with required tables and indexes."""
    global _db_check_warned
    check_sql_path()
    with get_connection() as conn:
        cursor = conn.cursor()
        sql_dir = Path("include")

        create_table("processed_files", cursor)
        create_table("file_metadata", cursor)

        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_metadata_media_type 
            ON file_metadata(media_type)
        """
        )
        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_metadata_created_time 
            ON file_metadata(created_time)
        """
        )
        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_metadata_batch_id 
            ON file_metadata(batch_id)
        """
        )

        logger.info(f"Database initialized at {get_db_path()}")
        _db_check_warned = False


def insert_metadata_into_db(metadata: Dict[str, Any]):
    """Insert file metadata into database.
    
    Args:
        metadata: Dict containing file metadata fields.
    """
    table_name = "file_metadata"
    query_path = Path(SQL_PATH) / table_name / f"insert_into_{table_name}.sql"
    query = f"""{query_path.read_text()}"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            query,
            {
                "file_id": metadata.get("file_id"),
                "date": metadata.get("date"),
                "country": metadata.get("country"),
                "city": metadata.get("city"),
                "item": metadata.get("item"),
                "filename": metadata.get("filename"),
                "media_type": metadata.get("media_type"),
                "extension": metadata.get("extension"),
                "file_size": metadata.get("file_size"),
                "width": metadata.get("width"),
                "height": metadata.get("height"),
                "created_time": metadata.get("created_time"),
                "camera_make": metadata.get("camera_make"),
                "camera_model": metadata.get("camera_model"),
                "gps_latitude": metadata.get("gps_latitude"),
                "gps_longitude": metadata.get("gps_longitude"),
                "duration_ms": metadata.get("duration_ms"),
                "batch_id": metadata.get("batch_id"),
                "destination_path": metadata.get("destination_path"),
                "processed_at": datetime.now().isoformat(),
            },
        )


def mark_file_processed(file_id: str, batch_id: str):
    """Mark file as processed in tracking table.
    
    Args:
        file_id: Google Drive file ID.
        batch_id: Batch ID this file belongs to.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT OR REPLACE INTO processed_files (file_id, processed_at, batch_id)
            VALUES (?, ?, ?)
            """,
            (file_id, datetime.now().isoformat(), batch_id),
        )


def is_file_processed(file_id: str) -> bool:
    """Check if file has already been processed.
    
    Args:
        file_id: Google Drive file ID.
        
    Returns:
        True if file exists in processed_files table, False otherwise.
    """
    global _db_check_warned
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM processed_files WHERE file_id = ?",
                (file_id,)
            )
            count = cursor.fetchone()[0]
            return count > 0
    except Exception as e:
        if not _db_check_warned:
            logger.warning(f"Database not available for checking processed files: {e}")
            _db_check_warned = True
        return False


def reset_db_check_warning():
    """Reset database check warning flag (useful for testing)."""
    global _db_check_warned
    _db_check_warned = False


def update_destination_path(file_id: str, destination_path: str):
    """Update file's destination path in database.
    
    Args:
        file_id: Google Drive file ID.
        destination_path: New destination path string.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE file_metadata SET destination_path = ? WHERE file_id = ?",
            (destination_path, file_id)
        )


def get_file_metadata_for_migration(file_id: str) -> dict:
    """Get file metadata needed for migration.
    
    Args:
        file_id: Google Drive file ID.
        
    Returns:
        Dict with metadata or None if not found.
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT file_id, media_type, country, city, filename, extension 
                FROM file_metadata 
                WHERE file_id = ?
                """,
                (file_id,)
            )
            row = cursor.fetchone()
            
            if row:
                return {
                    'file_id': row['file_id'],
                    'media_type': row['media_type'],
                    'country': row['country'],
                    'city': row['city'],
                    'filename': row['filename'],
                    'extension': row['extension']
                }
            else:
                logger.warning(f"No metadata found for file_id: {file_id}")
                return None
                
    except Exception as e:
        logger.error(f"Error retrieving metadata for file {file_id}: {e}")
        return None


def get_batch_files_for_migration(batch_id: str) -> list:
    """Get all files in batch that need migration.
    
    Args:
        batch_id: Batch ID to retrieve files for.
        
    Returns:
        List of dicts with file metadata (city can be empty string).
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT file_id, media_type, country, city, filename, extension 
                FROM file_metadata 
                WHERE batch_id = ? AND destination_path IS NULL
                ORDER BY country, city, media_type
                """,
                (batch_id,)
            )
            rows = cursor.fetchall()
            
            files = []
            for row in rows:
                files.append({
                    'file_id': row['file_id'],
                    'media_type': row['media_type'],
                    'country': row['country'],
                    'city': row['city'] if row['city'] else '',
                    'filename': row['filename'],
                    'extension': row['extension']
                })
            
            logger.info(f"Found {len(files)} files to migrate in batch {batch_id}")
            
            country_level_count = sum(1 for f in files if not f['city'])
            if country_level_count > 0:
                logger.info(f"  - {country_level_count} country-level files (no city)")
            
            return files
            
    except Exception as e:
        logger.error(f"Error retrieving batch files for migration: {e}")
        return []

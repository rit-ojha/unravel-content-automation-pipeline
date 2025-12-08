"""
Data Retrieval Module for Travel Discovery Dashboard
Provides modular, well-organized functions to query and aggregate data from media_files_info.db
"""

import sqlite3
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

# Database path
DB_PATH = Path(__file__).parent.parent / "data" / "media_files_info.db"


class DashboardDataRetriever:
    """Centralized data retrieval for dashboard analytics"""
    
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        
    def _get_connection(self):
        """Create database connection"""
        return sqlite3.connect(self.db_path)
    
    def _execute_query(self, query: str, params: tuple = None) -> pd.DataFrame:
        """Execute SQL query and return DataFrame"""
        try:
            with self._get_connection() as conn:
                if params:
                    return pd.read_sql_query(query, conn, params=params)
                return pd.read_sql_query(query, conn)
        except Exception as e:
            logger.error(f"Error executing query: {e}")
            return pd.DataFrame()
    
    # ==================== AGGREGATE STATISTICS ====================
    
    def get_total_files(self) -> int:
        """Get total number of files"""
        query = "SELECT COUNT(*) as count FROM file_metadata"
        df = self._execute_query(query)
        return int(df['count'].iloc[0]) if not df.empty else 0
    
    def get_total_countries(self) -> int:
        """Get number of unique countries"""
        query = "SELECT COUNT(DISTINCT country) as count FROM file_metadata WHERE country IS NOT NULL"
        df = self._execute_query(query)
        return int(df['count'].iloc[0]) if not df.empty else 0
    
    def get_total_cities(self) -> int:
        """Get number of unique cities"""
        query = "SELECT COUNT(DISTINCT city) as count FROM file_metadata WHERE city IS NOT NULL"
        df = self._execute_query(query)
        return int(df['count'].iloc[0]) if not df.empty else 0
    
    def get_total_items(self) -> int:
        """Get number of unique items (hotels, attractions, etc.)"""
        query = "SELECT COUNT(DISTINCT item) as count FROM file_metadata WHERE item IS NOT NULL"
        df = self._execute_query(query)
        return int(df['count'].iloc[0]) if not df.empty else 0
    
    def get_total_storage_mb(self) -> float:
        """Get total storage used in MB"""
        query = "SELECT SUM(file_size) as total_size FROM file_metadata WHERE file_size IS NOT NULL"
        df = self._execute_query(query)
        total_bytes = df['total_size'].iloc[0] if not df.empty and df['total_size'].iloc[0] else 0
        return round(total_bytes / (1024 * 1024), 2)
    
    def get_avg_file_size_mb(self) -> float:
        """Get average file size in MB"""
        query = "SELECT AVG(file_size) as avg_size FROM file_metadata WHERE file_size IS NOT NULL"
        df = self._execute_query(query)
        avg_bytes = df['avg_size'].iloc[0] if not df.empty and df['avg_size'].iloc[0] else 0
        return round(avg_bytes / (1024 * 1024), 2)
    
    def get_video_count(self) -> int:
        """Get total number of videos"""
        query = "SELECT COUNT(*) as count FROM file_metadata WHERE media_type = 'video'"
        df = self._execute_query(query)
        return int(df['count'].iloc[0]) if not df.empty else 0
    
    def get_image_count(self) -> int:
        """Get total number of images"""
        query = "SELECT COUNT(*) as count FROM file_metadata WHERE media_type = 'image'"
        df = self._execute_query(query)
        return int(df['count'].iloc[0]) if not df.empty else 0
    
    def get_total_video_duration_hours(self) -> float:
        """Get total video duration in hours"""
        query = "SELECT SUM(duration_ms) as total_duration FROM file_metadata WHERE duration_ms IS NOT NULL"
        df = self._execute_query(query)
        total_ms = df['total_duration'].iloc[0] if not df.empty and df['total_duration'].iloc[0] else 0
        return round(total_ms / (1000 * 60 * 60), 2)
    
    # ==================== GEOGRAPHICAL DATA ====================
    
    def get_geographic_distribution(self) -> pd.DataFrame:
        """Get file counts by country, city, and item"""
        query = """
            SELECT 
                country,
                city,
                item,
                COUNT(*) as file_count,
                COUNT(CASE WHEN media_type = 'video' THEN 1 END) as video_count,
                COUNT(CASE WHEN media_type = 'image' THEN 1 END) as image_count
            FROM file_metadata
            WHERE country IS NOT NULL AND city IS NOT NULL
            GROUP BY country, city, item
            ORDER BY file_count DESC
        """
        return self._execute_query(query)
    
    def get_country_summary(self) -> pd.DataFrame:
        """Get aggregated statistics by country"""
        query = """
            SELECT 
                country,
                COUNT(*) as total_files,
                COUNT(DISTINCT city) as cities,
                COUNT(DISTINCT item) as items,
                SUM(file_size) as total_size
            FROM file_metadata
            WHERE country IS NOT NULL
            GROUP BY country
            ORDER BY total_files DESC
        """
        df = self._execute_query(query)
        if not df.empty and 'total_size' in df.columns:
            df['total_size_mb'] = (df['total_size'] / (1024 * 1024)).round(2)
        return df
    
    def get_city_summary(self) -> pd.DataFrame:
        """Get aggregated statistics by city"""
        query = """
            SELECT 
                country,
                city,
                COUNT(*) as total_files,
                COUNT(DISTINCT item) as items
            FROM file_metadata
            WHERE city IS NOT NULL
            GROUP BY country, city
            ORDER BY total_files DESC
        """
        return self._execute_query(query)
    
    # ==================== RESOLUTION/QUALITY DATA ====================
    
    def get_resolution_distribution(self) -> pd.DataFrame:
        """Get distribution of video resolutions"""
        query = """
            SELECT 
                width,
                height,
                CASE 
                    WHEN width >= 3840 THEN '4K (3840x2160+)'
                    WHEN width >= 1920 THEN 'Full HD (1920x1080)'
                    WHEN width >= 1280 THEN 'HD (1280x720)'
                    WHEN width >= 854 THEN 'SD (854x480)'
                    ELSE 'Low (<854px)'
                END as quality_category,
                COUNT(*) as count
            FROM file_metadata
            WHERE width IS NOT NULL AND height IS NOT NULL
            GROUP BY quality_category, width, height
            ORDER BY width DESC, height DESC
        """
        return self._execute_query(query)
    
    def get_resolution_summary(self) -> pd.DataFrame:
        """Get summarized resolution distribution"""
        query = """
            SELECT 
                CASE 
                    WHEN width >= 3840 THEN '4K (3840x2160+)'
                    WHEN width >= 1920 THEN 'Full HD (1920x1080)'
                    WHEN width >= 1280 THEN 'HD (1280x720)'
                    WHEN width >= 854 THEN 'SD (854x480)'
                    ELSE 'Low (<854px)'
                END as quality_category,
                COUNT(*) as count,
                ROUND(AVG(file_size) / (1024 * 1024), 2) as avg_size_mb
            FROM file_metadata
            WHERE width IS NOT NULL AND height IS NOT NULL
            GROUP BY quality_category
            ORDER BY 
                CASE quality_category
                    WHEN '4K (3840x2160+)' THEN 1
                    WHEN 'Full HD (1920x1080)' THEN 2
                    WHEN 'HD (1280x720)' THEN 3
                    WHEN 'SD (854x480)' THEN 4
                    ELSE 5
                END
        """
        return self._execute_query(query)
    
    # ==================== VIDEO DURATION DATA ====================
    
    def get_duration_distribution(self) -> pd.DataFrame:
        """Get distribution of video durations in categories"""
        query = """
            SELECT 
                CASE 
                    WHEN duration_ms < 10000 THEN 'Very Short (0-10s)'
                    WHEN duration_ms < 30000 THEN 'Short (10-30s)'
                    WHEN duration_ms < 60000 THEN 'Medium (30-60s)'
                    WHEN duration_ms < 180000 THEN 'Long (1-3min)'
                    ELSE 'Very Long (3min+)'
                END as duration_category,
                COUNT(*) as count,
                ROUND(AVG(duration_ms) / 1000, 1) as avg_seconds
            FROM file_metadata
            WHERE duration_ms IS NOT NULL
            GROUP BY duration_category
            ORDER BY 
                CASE duration_category
                    WHEN 'Very Short (0-10s)' THEN 1
                    WHEN 'Short (10-30s)' THEN 2
                    WHEN 'Medium (30-60s)' THEN 3
                    WHEN 'Long (1-3min)' THEN 4
                    ELSE 5
                END
        """
        return self._execute_query(query)
    
    def get_video_duration_stats(self) -> Dict[str, float]:
        """Get video duration statistics"""
        query = """
            SELECT 
                COUNT(*) as total_videos,
                MIN(duration_ms) as min_duration,
                MAX(duration_ms) as max_duration,
                AVG(duration_ms) as avg_duration,
                SUM(duration_ms) as total_duration
            FROM file_metadata
            WHERE duration_ms IS NOT NULL
        """
        df = self._execute_query(query)
        if df.empty:
            return {}
        
        row = df.iloc[0]
        return {
            'total_videos': int(row['total_videos']),
            'min_seconds': round(row['min_duration'] / 1000, 1) if row['min_duration'] else 0,
            'max_seconds': round(row['max_duration'] / 1000, 1) if row['max_duration'] else 0,
            'avg_seconds': round(row['avg_duration'] / 1000, 1) if row['avg_duration'] else 0,
            'total_hours': round(row['total_duration'] / (1000 * 60 * 60), 2) if row['total_duration'] else 0
        }
    
    # ==================== DAILY LOADS DATA ====================
    
    def get_daily_loads(self) -> pd.DataFrame:
        """Get file counts by date"""
        query = """
            SELECT 
                date,
                COUNT(*) as file_count,
                COUNT(CASE WHEN media_type = 'video' THEN 1 END) as video_count,
                COUNT(CASE WHEN media_type = 'image' THEN 1 END) as image_count,
                SUM(file_size) as total_size,
                ROUND(AVG(file_size) / (1024 * 1024), 2) as avg_size_mb
            FROM file_metadata
            WHERE date IS NOT NULL
            GROUP BY date
            ORDER BY date
        """
        df = self._execute_query(query)
        if not df.empty and 'total_size' in df.columns:
            df['total_size_mb'] = (df['total_size'] / (1024 * 1024)).round(2)
        return df
    
    def get_batch_summary(self) -> pd.DataFrame:
        """Get file counts by batch"""
        query = """
            SELECT 
                batch_id,
                COUNT(*) as file_count,
                COUNT(DISTINCT country) as countries,
                COUNT(DISTINCT city) as cities,
                SUM(file_size) as total_size
            FROM file_metadata
            WHERE batch_id IS NOT NULL
            GROUP BY batch_id
            ORDER BY batch_id DESC
        """
        df = self._execute_query(query)
        if not df.empty and 'total_size' in df.columns:
            df['total_size_mb'] = (df['total_size'] / (1024 * 1024)).round(2)
        return df
    
    # ==================== MEDIA TYPE DISTRIBUTION ====================
    
    def get_media_type_distribution(self) -> pd.DataFrame:
        """Get distribution of media types"""
        query = """
            SELECT 
                media_type,
                COUNT(*) as count,
                ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM file_metadata), 2) as percentage
            FROM file_metadata
            GROUP BY media_type
            ORDER BY count DESC
        """
        return self._execute_query(query)
    
    def get_extension_distribution(self) -> pd.DataFrame:
        """Get distribution of file extensions"""
        query = """
            SELECT 
                extension,
                media_type,
                COUNT(*) as count
            FROM file_metadata
            WHERE extension IS NOT NULL
            GROUP BY extension, media_type
            ORDER BY count DESC
            LIMIT 10
        """
        return self._execute_query(query)
    
    # ==================== COMPLETE DATA ====================
    
    def get_all_data(self) -> pd.DataFrame:
        """Get all available data (for debugging or export)"""
        query = """
            SELECT 
                id, file_id, date, file_size, width, height, batch_id, 
                extension, media_type, country, city, item, filename, duration_ms
            FROM file_metadata
        """
        return self._execute_query(query)


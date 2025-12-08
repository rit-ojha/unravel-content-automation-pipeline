"""Metadata extraction from Google Drive files."""

import logging
from utils.type_detector import MIMEType, TypeDetector
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
from utils.batch_utils import get_current_batch_id

logger = logging.getLogger(__name__)


class MetadataExtractor:
    """Extracts metadata from Google Drive files for database storage."""
    
    def __init__(self, conn):
        """Initialize extractor with Drive API connection.
        
        Args:
            conn: Google Drive API connection object.
        """
        self.conn = conn

    def get_file_metadata(
        self, file_id: str, source_file_path: str, batch_id: str
    ) -> Dict[str, any]:
        """Extract complete metadata for a file.
        
        Args:
            file_id: Google Drive file ID.
            source_file_path: File path from traversal (e.g., date/country/city/file.ext).
            batch_id: Current batch ID.
            
        Returns:
            Dict with all extracted metadata fields.
        """
        metadata = {"file_id": file_id}

        basic_data = self._get_basic_file_data(file_id, source_file_path)
        metadata.update(basic_data)

        drive_data = self._get_drive_file_data(file_id, source_file_path)
        if not drive_data:
            return metadata

        mime_type = drive_data.get("mimeType", "")
        file_size = int(drive_data.get("size", 0))
        created_time = self._parse_drive_datetime(drive_data.get("createdTime"))
        
        metadata["file_size"] = file_size
        metadata["created_time"] = created_time

        if TypeDetector(drive_data).detect() == MIMEType.VIDEO:
            metadata["media_type"] = "video"
            metadata.update(self._extract_video_metadata(drive_data))
        elif TypeDetector(drive_data).detect() == MIMEType.IMAGE:
            metadata["media_type"] = "image"
            metadata.update(self._extract_image_metadata(drive_data))
        else:
            metadata["media_type"] = "other"

        return metadata

    def _get_basic_file_data(self, file_id: str, source_file_path: str) -> dict:
        """Parse basic file information from path structure.
        
        Args:
            file_id: Google Drive file ID.
            source_file_path: File path from traversal.
            
        Returns:
            Dict with date, country, city, item, filename, extension, batch_id.
            
        Raises:
            ValueError: If path format is unexpected.
        """
        parts = Path(source_file_path).parts
        if len(parts) == 4:
            date, country, city, filename = parts
        elif len(parts) == 3:
            date, country, filename = parts
            city = ""
        else:
            raise ValueError(f"Unexpected file path format: {source_file_path}")

        base, ext = filename.rsplit(".", 1)

        if "_" in base:
            item = base.split("_", 1)[0]
        else:
            item = base

        return {
            "date": date,
            "country": country,
            "city": city,
            "item": item,
            "filename": base,
            "extension": ext,
            "batch_id": get_current_batch_id(),
        }

    def _get_drive_file_data(self, file_id: str, source_file_path: str) -> dict:
        """Fetch file metadata from Google Drive API.
        
        Args:
            file_id: Google Drive file ID.
            source_file_path: File path (for error logging).
            
        Returns:
            Drive API file metadata dict or None if fetch fails.
        """
        try:
            fields = (
                "id, name, mimeType, size, createdTime, modifiedTime, "
                "imageMediaMetadata, videoMediaMetadata"
            )
            file_info = self.conn.files().get(fileId=file_id, fields=fields).execute()
            return file_info
        except Exception as e:
            logger.error(
                f"Error getting file info for {Path(source_file_path).name}: {e}"
            )
            return None

    def _parse_drive_datetime(self, date_str: Optional[str]) -> Optional[str]:
        """Parse Drive API datetime to standard format.
        
        Args:
            date_str: ISO datetime string from Drive API.
            
        Returns:
            Formatted datetime string (YYYY-MM-DD HH:MM:SS) or None.
        """
        if not date_str:
            return None
        try:
            dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            return date_str[:19].replace("T", " ") if len(date_str) >= 19 else None

    def _extract_video_metadata(self, drive_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract video-specific metadata.
        
        Args:
            drive_data: Drive API file metadata.
            
        Returns:
            Dict with width, height, duration_ms, and placeholder fields.
        """
        metadata = {
            "width": None,
            "height": None,
            "duration_ms": None,
            "camera_make": None,
            "camera_model": None,
            "gps_latitude": None,
            "gps_longitude": None,
        }
        video_metadata = drive_data.get("videoMediaMetadata", {})
        if video_metadata:
            metadata["width"] = video_metadata.get("width")
            metadata["height"] = video_metadata.get("height")
            metadata["duration_ms"] = video_metadata.get("durationMillis")

        return metadata

    def _extract_image_metadata(self, drive_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract image-specific metadata.
        
        Args:
            drive_data: Drive API file metadata.
            
        Returns:
            Dict with width, height, camera info, and GPS coordinates.
        """
        metadata = {
            "width": None,
            "height": None,
            "duration_ms": None,
            "camera_make": None,
            "camera_model": None,
            "gps_latitude": None,
            "gps_longitude": None,
        }
        image_metadata = drive_data.get("imageMediaMetadata", {})
        if image_metadata:
            metadata["width"] = image_metadata.get("width")
            metadata["height"] = image_metadata.get("height")
            metadata["camera_make"] = image_metadata.get("cameraMake")
            metadata["camera_model"] = image_metadata.get("cameraModel")

            location = image_metadata.get("location", {})
            if location:
                metadata["gps_latitude"] = location.get("latitude")
                metadata["gps_longitude"] = location.get("longitude")

        return metadata

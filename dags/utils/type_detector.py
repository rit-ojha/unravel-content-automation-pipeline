"""MIME type detection for Google Drive files."""

from enum import Enum

class MIMEType(Enum):
    """Supported MIME type categories."""
    FOLDER = "folder"
    VIDEO = "video"
    IMAGE = "image"
    OTHER = "other"


class TypeDetector:
    """Detects file type from Google Drive MIME type."""
    
    def __init__(self, file_object: dict):
        """Initialize detector with Drive API file object.
        
        Args:
            file_object: Dict with 'mimeType' field from Drive API.
        """
        self.mime_type = file_object["mimeType"]

    def detect(self):
        """Detect file type category from MIME type.
        
        Returns:
            MIMEType enum value.
        """
        if "folder" in self.mime_type:
            return MIMEType.FOLDER
        elif "video" in self.mime_type:
            return MIMEType.VIDEO
        elif "image" in self.mime_type:
            return MIMEType.IMAGE
        else:
            return MIMEType.OTHER

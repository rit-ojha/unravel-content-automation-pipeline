"""File and folder validation logic for content pipeline."""

from datetime import datetime
from utils.type_detector import MIMEType, TypeDetector
from utils.database_utils import is_file_processed
import re
import logging

logger = logging.getLogger(__name__)


class FolderValidator:
    """Validates folder names in source directory.
    
    Accepts date folders (YYYY-MM-DD) or alphabetic country/city names.
    """
    
    def __init__(self, file_object: dict):
        """Initialize validator with Drive API file object.
        
        Args:
            file_object: Google Drive API file object.
        """
        self.file_object = file_object

    def validate(self):
        """Validate folder name.
        
        Returns:
            True if valid date or alphabetic name, False otherwise.
        """
        if self.valid_date_check():
            return True
        else:
            return self.valid_name_check()

    def valid_date_check(self):
        """Check if folder name is valid date (YYYY-MM-DD).
        
        Returns:
            True if valid date not in future, False otherwise.
        """
        try:
            date = datetime.strptime(self.file_object["name"], "%Y-%m-%d")
            if date.date() <= datetime.today().date():
                return True
            else:
                return False
        except ValueError:
            return False

    def valid_name_check(self):
        """Check if folder name is alphabetic only.
        
        Returns:
            True if only letters, False otherwise.
        """
        pattern = r"[A-Za-z]+"
        return bool(re.fullmatch(pattern, self.file_object["name"]))


class FileValidator:
    """Validates media files for processing.
    
    Checks if file is already processed, has valid type, and proper naming.
    """
    
    def __init__(self, file_object: dict):
        """Initialize validator with Drive API file object.
        
        Args:
            file_object: Google Drive API file object.
        """
        self.file_object = file_object

    def validate(self):
        """Run all validation checks.
        
        Returns:
            True if all checks pass, False otherwise.
        """
        if self.is_already_processed():
            logger.debug(f"File {self.file_object.get('name', 'unknown')} (ID: {self.file_object.get('id', 'unknown')}) already processed. Skipping.")
            return False
        
        if self.validate_type() and self.validate_name():
            return True
        else:
            return False

    def is_already_processed(self):
        """Check if file has been processed in previous run.
        
        Returns:
            True if file is in processed_files table, False otherwise.
        """
        file_id = self.file_object.get('id')
        if not file_id:
            logger.warning(f"File object missing 'id' field: {self.file_object.get('name', 'unknown')}")
            return False
        
        return is_file_processed(file_id)

    def validate_type(self):
        """Check if file is valid media type (image or video).
        
        Returns:
            True if image or video, False otherwise.
        """
        if TypeDetector(self.file_object).detect() in [MIMEType.VIDEO, MIMEType.IMAGE]:
            return True
        else:
            return False

    def validate_name(self):
        """Validate file naming conventions.
        
        Checks for:
        - No illegal characters (/, null byte)
        - Printable characters only
        - Valid extension
        - Proper format (optional underscore separation)
        
        Returns:
            True if name is valid, False otherwise.
        """
        name = self.file_object.get("name", "")
        if any(char in name for char in ['/', '\x00']):
            return False
        if not all(char.isprintable() for char in name):
            return False

        if not name or name.startswith("."):
            return False

        if "." not in name:
            return False
        base, ext = name.rsplit(".", 1)
        if not ext:
            return False

        if "_" in base:
            string1, string2 = base.split("_", 1)
            if not string1.strip() or not string2.strip():
                return False
        else:
            string1 = base
            if not string1.strip():
                return False
        return True

class MigrationValidator:
    """Validates file metadata for migration purposes.
    
    Ensures required fields are present for organized folder structure.
    """
    
    def __init__(self, file_metadata: dict):
        """Initialize validator with file metadata dict.
        
        Args:
            file_metadata: Dict with file metadata fields.
        """
        self.file_metadata = file_metadata
    
    def validate(self) -> bool:
        """Validate required migration metadata fields.
        
        Required: media_type, country
        Optional: city (for country-level files)
        
        Returns:
            True if required fields present, False otherwise.
        """
        required_fields = ['media_type', 'country']
        
        for field in required_fields:
            value = self.file_metadata.get(field)
            if not value:
                logger.debug(
                    f"Migration validation failed for file {self.file_metadata.get('file_id', 'unknown')}: "
                    f"Missing or empty required field '{field}'"
                )
                return False
        
        return True


class Validator:
    """Main validator that routes to appropriate validator type."""
    
    def __init__(self, file_object: dict):
        """Initialize validator with Drive API file object.
        
        Args:
            file_object: Google Drive API file object.
        """
        self.file_object = file_object

    def validate(self):
        """Route to folder or file validator based on type.
        
        Returns:
            Validation result from appropriate validator.
        """
        if TypeDetector(self.file_object).detect() == MIMEType.FOLDER:
            return FolderValidator(self.file_object).validate()
        else:
            return FileValidator(self.file_object).validate()

"""Google Drive operations for file traversal, validation, and migration."""

from collections import deque
from pathlib import Path
from utils.batch_utils import set_current_batch_id, record_batch_info
from utils.constants import DRIVE_CONN_ID, DRIVE_SOURCE_ID
from utils.type_detector import MIMEType, TypeDetector
from utils.validators import Validator
import logging

logger = logging.getLogger(__name__)

class DriveTraverser:
    """Traverses Google Drive folder hierarchy and validates files.
    
    Handles pagination, folder structure tracking, and orphan file detection.
    """
    
    def __init__(self, root, conn):
        """Initialize traverser with root folder and Drive connection.
        
        Args:
            root: Root folder ID to start traversal from.
            conn: Google Drive API connection object.
        """
        self.root = root
        self.stack = None
        self.conn = conn
        self.valid_files = {}
        self.invalid_files = []
        self.folder_structure = {}

    def list_files(self, folder_id: str):
        """List all files in a folder with pagination support.
        
        Args:
            folder_id: Google Drive folder ID.
            
        Returns:
            List of file objects from Drive API.
        """
        query = f"'{folder_id}' in parents and trashed = false"
        fields = "nextPageToken, files(id, name, parents, mimeType)"
        all_files = []
        page_token = None
        while True:
            try:
                param = {'q': query, 'fields': fields}
                if page_token:
                    param['pageToken'] = page_token
                results = self.conn.files().list(**param).execute()
                files = results.get("files", [])
                all_files.extend(files)
                page_token = results.get("nextPageToken", None)
                if not page_token:
                    break
            except Exception as e:
                import time
                logger.warning(f"Drive API error (likely rate limit): {e}. Retrying in 2 seconds.")
                time.sleep(2)
                continue
        return all_files

    def initialize_stack(self):
        """Initialize traversal stack with root folder contents."""
        self.stack = deque(
            [
                (file_object, Path(file_object["name"]))
                for file_object in self.list_files(self.root)
            ]
        )

    def traverse(self):
        """Traverse folder hierarchy and collect valid files.
        
        Returns:
            Dict mapping file IDs to their paths.
        """
        self.initialize_stack()
        while self.stack:
            file_object, path = self.stack.pop()
            if not self.process(file_object, path):
                continue
            for file in self.list_files(file_object["id"]):
                self.stack.append((file, path / file["name"]))
        logger.info(f"Traversal Summary: Valid Files: {len(self.valid_files)}, Invalid Files: {len(self.invalid_files)}")
        return self.valid_files

    def has_subfolders(self, folder_id: str) -> bool:
        """Check if a folder contains any subfolders.
        
        Args:
            folder_id: Google Drive folder ID.
            
        Returns:
            True if folder has subfolders, False otherwise.
        """
        try:
            query = f"'{folder_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
            results = self.conn.files().list(
                q=query,
                fields='files(id)',
                pageSize=1
            ).execute()
            files = results.get('files', [])
            return len(files) > 0
        except Exception as e:
            logger.warning(f"Error checking subfolders: {e}")
            return False

    def is_orphan_file(self, path: Path) -> bool:
        """Check if file is orphaned (in country folder when city folders exist).
        
        Args:
            path: File path as Path object.
            
        Returns:
            True if orphan, False if valid, 'check_needed' if uncertain.
        """
        parts = path.parts
        
        if len(parts) == 4:
            return False
        
        if len(parts) == 3:
            country_path = str(Path(parts[0]) / parts[1])
            
            if country_path not in self.folder_structure:
                return 'check_needed'
            
            return self.folder_structure[country_path]
        
        return False

    def process(self, file_object: dict, path: Path):
        """Process a file/folder object during traversal.
        
        Args:
            file_object: Drive API file object.
            path: Current path of the object.
            
        Returns:
            True to continue traversal into this folder, False to skip.
        """
        is_folder = TypeDetector(file_object).detect() == MIMEType.FOLDER
        
        parts = path.parts
        if is_folder and len(parts) == 2:
            country_path = str(path)
            has_cities = self.has_subfolders(file_object["id"])
            self.folder_structure[country_path] = has_cities
            logger.debug(f"Country folder '{path}' has subfolders: {has_cities}")
        
        if not Validator(file_object).validate():
            logger.debug(f"Invalid object: {file_object['name']}")
            self.invalid_files.append(file_object)
            return False
        
        if not is_folder:
            orphan_check = self.is_orphan_file(path)
            
            if orphan_check == 'check_needed':
                if len(parts) == 3:
                    parent_path = Path(parts[0]) / parts[1]
                    country_path = str(parent_path)
                    
                    if country_path in self.folder_structure:
                        is_orphan = self.folder_structure[country_path]
                        
                        if is_orphan:
                            logger.warning(
                                f"Orphan file detected: {file_object['name']} in {parent_path} "
                                f"(country folder has city subfolders)"
                            )
                            self.invalid_files.append(file_object)
                            return False
            elif orphan_check:
                logger.warning(
                    f"Orphan file detected: {file_object['name']} at {path} "
                    f"(country folder has city subfolders)"
                )
                self.invalid_files.append(file_object)
                return False
            
            self.store_path(file_object, path)
        
        return True

    def store_path(self, file_object, path):
        """Store valid file path in results.
        
        Args:
            file_object: Drive API file object.
            path: File path.
        """
        self.valid_files[file_object["id"]] = str(path)


def connect_to_drive():
    """Establish connection to Google Drive API.
    
    Returns:
        Drive API connection object or None if connection fails.
    """
    from airflow.providers.google.suite.hooks.drive import GoogleDriveHook

    try:
        hook = GoogleDriveHook(gcp_conn_id=DRIVE_CONN_ID)
        conn = hook.get_conn()
        logger.info("Connected to Google Drive")
        return conn
    except Exception as e:
        logger.error(f"ERROR: Could not connect to Google Drive: {e}")
        return None


def traverse_directories():
    """Traverse source directory and record valid files.
    
    Returns:
        True if files found, False otherwise.
    """
    conn = connect_to_drive()
    if not conn:
        raise Exception("Connection object does not exist.")
    files_in_batch: dict = DriveTraverser(DRIVE_SOURCE_ID, conn).traverse()
    if files_in_batch:
        logger.info(f"{len(files_in_batch)} found in source.")
        set_current_batch_id()
        record_batch_info(files_in_batch)
        return True
    else:
        logger.info(f"No new files found in source.")
        return False


def find_or_create_folder(conn, folder_name: str, parent_id: str) -> str:
    """Find existing folder or create new one in parent.
    
    Args:
        conn: Google Drive API connection.
        folder_name: Name of folder to find/create.
        parent_id: Parent folder ID.
        
    Returns:
        Folder ID of found or created folder.
        
    Raises:
        Exception: If folder operation fails.
    """
    folder_name = folder_name.strip()
    escaped_folder_name = folder_name.replace("'", "\\'")
    query = f"name='{escaped_folder_name}' and '{parent_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
    
    logger.debug(f"Searching for folder '{folder_name}' in parent {parent_id}")
    
    try:
        results = conn.files().list(
            q=query,
            fields='files(id, name)',
            pageSize=10
        ).execute()
        
        files = results.get('files', [])
        
        if files:
            logger.debug(f"Found existing folder '{folder_name}' (ID: {files[0]['id']})")
            if len(files) > 1:
                logger.warning(f"Found {len(files)} folders named '{folder_name}' - using first one")
            return files[0]['id']
        else:
            logger.debug(f"Creating folder '{folder_name}' in parent {parent_id}")
            
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [parent_id]
            }
            
            folder = conn.files().create(
                body=file_metadata,
                fields='id, name'
            ).execute()
            
            logger.debug(f"Created folder '{folder_name}' (ID: {folder['id']})")
            return folder['id']
            
    except Exception as e:
        logger.error(f"Error finding/creating folder '{folder_name}' in parent {parent_id}: {e}")
        raise


def create_folder_hierarchy(conn, media_type: str, country: str, city: str, root_parent_id: str) -> str:
    """Create nested folder structure for file organization.
    
    Creates hierarchy: {media_type}/{country}/{city}/ or {media_type}/{country}/ if city empty.
    
    Args:
        conn: Google Drive API connection.
        media_type: Media type folder name (e.g., 'video', 'image').
        country: Country folder name.
        city: City folder name (can be empty for country-level files).
        root_parent_id: Root destination folder ID.
        
    Returns:
        Final folder ID (city folder if city provided, country folder otherwise).
        
    Raises:
        ValueError: If required parameters are missing.
        Exception: If folder creation fails.
    """
    if city:
        display_path = f"{media_type}/{country}/{city}"
    else:
        display_path = f"{media_type}/{country}"
    
    logger.debug(f"Creating folder hierarchy: {display_path}")
    
    if not media_type or not country:
        error_msg = f"Invalid folder hierarchy parameters: media_type='{media_type}', country='{country}'"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    if not root_parent_id:
        error_msg = "Root parent ID is empty or None"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    try:
        media_type_folder_id = find_or_create_folder(conn, media_type, root_parent_id)
        country_folder_id = find_or_create_folder(conn, country, media_type_folder_id)
        
        if city:
            city_folder_id = find_or_create_folder(conn, city, country_folder_id)
            return city_folder_id
        else:
            return country_folder_id
        
    except Exception as e:
        logger.error(f"Failed to create folder hierarchy {display_path}: {e}")
        raise


def move_file_to_folder(conn, file_id: str, destination_folder_id: str, file_name: str = None) -> dict:
    """Move file from current location to destination folder.
    
    Args:
        conn: Google Drive API connection.
        file_id: File ID to move.
        destination_folder_id: Destination folder ID.
        file_name: Optional display name for logging.
        
    Returns:
        Updated file metadata from Drive API.
        
    Raises:
        Exception: If file move operation fails.
    """
    try:
        file = conn.files().get(
            fileId=file_id,
            fields='parents, name'
        ).execute()
        
        current_parents = ','.join(file.get('parents', []))
        display_name = file_name or file.get('name', 'unknown')
        
        updated_file = conn.files().update(
            fileId=file_id,
            addParents=destination_folder_id,
            removeParents=current_parents,
            fields='id, parents, name'
        ).execute()
        
        logger.debug(f"Moved file '{display_name}' (ID: {file_id}) to folder {destination_folder_id}")
        return updated_file
        
    except Exception as e:
        logger.error(f"Error moving file '{file_name}' (ID: {file_id}): {e}")
        raise

def verify_folder_exists(conn, folder_name: str, parent_id: str) -> bool:
    """Check if folder exists in parent.
    
    Args:
        conn: Google Drive API connection.
        folder_name: Name of folder to check.
        parent_id: Parent folder ID.
        
    Returns:
        True if folder exists, False otherwise.
    """
    try:
        escaped_folder_name = folder_name.replace("'", "\\'")
        query = f"name='{escaped_folder_name}' and '{parent_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
        
        results = conn.files().list(
            q=query,
            fields='files(id, name)',
            pageSize=1
        ).execute()
        
        files = results.get('files', [])
        return len(files) > 0
    except Exception as e:
        logger.error(f"Error verifying folder '{folder_name}': {e}")
        return False


def file_exists_in_folder(conn, filename: str, folder_id: str) -> bool:
    """Check if file with given name exists in folder.
    
    Args:
        conn: Google Drive API connection.
        filename: Name of file to check.
        folder_id: Folder ID to search in.
        
    Returns:
        True if file exists, False otherwise.
    """
    try:
        escaped_filename = filename.replace("'", "\\'")
        query = f"name='{escaped_filename}' and '{folder_id}' in parents and trashed=false and mimeType!='application/vnd.google-apps.folder'"
        
        results = conn.files().list(
            q=query,
            fields='files(id, name)',
            pageSize=1
        ).execute()
        
        files = results.get('files', [])
        return len(files) > 0
    except Exception as e:
        logger.error(f"Error checking if file '{filename}' exists in folder: {e}")
        return False


def list_folders_in_parent(conn, parent_id: str) -> list:
    """List all folders in a parent folder.
    
    Args:
        conn: Google Drive API connection.
        parent_id: Parent folder ID.
        
    Returns:
        List of folder dicts with 'id' and 'name' keys.
    """
    try:
        query = f"'{parent_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
        
        results = conn.files().list(
            q=query,
            fields='files(id, name)',
            pageSize=100
        ).execute()
        
        folders = results.get('files', [])
        logger.debug(f"Found {len(folders)} folders in parent {parent_id}")
        for folder in folders:
            logger.debug(f"  - {folder['name']} (ID: {folder['id']})")
        
        return folders
    except Exception as e:
        logger.error(f"Error listing folders in parent {parent_id}: {e}")
        return []


def build_destination_path(media_type: str, country: str, city: str, filename: str) -> str:
    """Build destination path string for file.
    
    Args:
        media_type: Media type (e.g., 'video', 'image').
        country: Country name.
        city: City name (can be empty).
        filename: Full filename with extension.
        
    Returns:
        Destination path string.
    """
    if city:
        return f"{media_type}/{country}/{city}/{filename}"
    else:
        return f"{media_type}/{country}/{filename}"


def migrate_single_file(conn, file_metadata: dict, destination_root_id: str) -> str:
    """Migrate single file to organized destination structure.
    
    Args:
        conn: Google Drive API connection.
        file_metadata: Dict with file info (file_id, media_type, country, city, filename, extension).
        destination_root_id: Root destination folder ID.
        
    Returns:
        'success' if migrated, 'skipped' if duplicate or invalid.
    """
    from utils.validators import MigrationValidator
    import utils.database_utils as db
    
    file_id = file_metadata['file_id']
    media_type = file_metadata['media_type']
    country = file_metadata['country']
    city = file_metadata['city']
    filename = file_metadata['filename']
    extension = file_metadata['extension']
    full_filename = f"{filename}.{extension}"
    
    if not MigrationValidator(file_metadata).validate():
        logger.warning(
            f"Skipping file {full_filename} (ID: {file_id}) - "
            f"Missing required metadata: media_type={media_type}, country={country}"
        )
        return 'skipped'
    
    if city:
        display_path = f"{media_type}/{country}/{city}"
    else:
        display_path = f"{media_type}/{country} (country-level file)"
    
    logger.info(f"Migrating: {full_filename} → {display_path}")
    
    destination_folder_id = create_folder_hierarchy(
        conn=conn,
        media_type=media_type,
        country=country,
        city=city,
        root_parent_id=destination_root_id
    )
    
    if file_exists_in_folder(conn, full_filename, destination_folder_id):
        logger.warning(
            f"File {full_filename} already exists in destination folder. Skipping migration."
        )
        return 'skipped'
    
    move_file_to_folder(
        conn=conn,
        file_id=file_id,
        destination_folder_id=destination_folder_id,
        file_name=full_filename
    )
    
    destination_path = build_destination_path(
        media_type, country, city, full_filename
    )
    db.update_destination_path(file_id, destination_path)
    
    logger.info(f"Successfully migrated: {full_filename}")
    return 'success'


def migration_process(conn, files_to_migrate: list, destination_root_id: str) -> dict:
    """Process migration for list of files.
    
    Args:
        conn: Google Drive API connection.
        files_to_migrate: List of file metadata dicts.
        destination_root_id: Root destination folder ID.
        
    Returns:
        Dict with migration statistics (total_files, success_count, error_count, skipped_count).
    """
    success_count = 0
    error_count = 0
    skipped_count = 0
    
    for file_metadata in files_to_migrate:
        try:
            result = migrate_single_file(conn, file_metadata, destination_root_id)
            
            if result == 'success':
                success_count += 1
            elif result == 'skipped':
                skipped_count += 1
            else:
                error_count += 1
                
        except Exception as e:
            file_id = file_metadata.get('file_id', 'unknown')
            filename = file_metadata.get('filename', 'unknown')
            extension = file_metadata.get('extension', '')
            full_filename = f"{filename}.{extension}" if extension else filename
            
            logger.error(f"Error migrating file {full_filename} (ID: {file_id}): {e}")
            error_count += 1
            continue
    
    return {
        'total_files': len(files_to_migrate),
        'success_count': success_count,
        'error_count': error_count,
        'skipped_count': skipped_count
    }


def migrate_batch_files(conn, batch_id: str, destination_root_id: str) -> dict:
    """Migrate all files in a batch to organized destination.
    
    Args:
        conn: Google Drive API connection.
        batch_id: Batch ID to process.
        destination_root_id: Root destination folder ID.
        
    Returns:
        Dict with migration statistics.
    """
    import utils.database_utils as db
    
    logger.info(f"Migrating files for batch: {batch_id}")
    
    files_to_migrate = db.get_batch_files_for_migration(batch_id)
    
    if not files_to_migrate:
        logger.info("No files to migrate in this batch")
        return {
            'total_files': 0,
            'success_count': 0,
            'error_count': 0,
            'skipped_count': 0
        }
    
    logger.info(f"Found {len(files_to_migrate)} files to migrate")
    
    summary = migration_process(conn, files_to_migrate, destination_root_id)
    
    return summary


def log_migration_summary(summary: dict):
    """Log migration summary statistics.
    
    Args:
        summary: Dict with migration statistics.
    """
    logger.info("Migration Summary")
    logger.info(f"Total files processed: {summary['total_files']}")
    logger.info(f"Successfully migrated: {summary['success_count']}")
    logger.info(f"Skipped (duplicates or missing metadata): {summary['skipped_count']}")
    logger.info(f"Errors: {summary['error_count']}")
    
    if summary['error_count'] > 0:
        logger.warning(f"Migration completed with {summary['error_count']} errors")
    elif summary['skipped_count'] == 0:
        logger.info("All files migrated successfully!")
    else:
        logger.info("Migration completed successfully with some files skipped.")


def migrate_files_for_batch(conn, batch_id: str, destination_root_id: str) -> dict:
    """Main entry point for batch file migration.
    
    Args:
        conn: Google Drive API connection.
        batch_id: Batch ID to process.
        destination_root_id: Root destination folder ID.
        
    Returns:
        Dict with migration statistics.
    """
    logger.info("=" * 80)
    logger.info("STARTING FILE MIGRATION")
    logger.info("=" * 80)
    
    summary = migrate_batch_files(conn, batch_id, destination_root_id)
    
    log_migration_summary(summary)
    
    logger.info("=" * 80)
    
    return summary

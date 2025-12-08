"""Airflow task definitions for content automation pipeline."""

from utils.constants import DRIVE_SOURCE_ID, DRIVE_DESTINATION_ID
import utils.drive_utils as dr
import utils.database_utils as db
import utils.batch_utils as bt
import utils.file_utils as fl
import os
import logging
from utils.constants import TEMP_PATHS
import shutil

logger = logging.getLogger(__name__)


def check_files_in_source():
    """Check for new files in source Google Drive location.

    Returns:
        True if files found, False otherwise (triggers short-circuit).
    """
    db.initialize_db()
    return dr.traverse_directories()


def extract_metadata():
    """Extract and store metadata for all files in current batch."""

    batch_info: dict = bt.read_batch_info_file()
    batch_id = bt.get_current_batch_id()

    conn = dr.connect_to_drive()
    if not conn:
        raise Exception("Failed to connect to Google Drive")

    metadata_extraction_result: dict = fl.extract_metadata_from_files(
        conn, batch_info, batch_id
    )

    logger.info(f"Extraction Summary: {metadata_extraction_result}")


def migrate_files():
    """Migrate files from source to destination with organized folder structure."""
    batch_id = bt.get_current_batch_id()
    if not batch_id:
        logger.error("No batch ID found. Cannot migrate files.")
        return

    conn = dr.connect_to_drive()
    if not conn:
        raise Exception("Failed to connect to Google Drive")

    migration_summary = dr.migrate_files_for_batch(
        conn=conn, batch_id=batch_id, destination_root_id=DRIVE_DESTINATION_ID
    )

    logger.info(f"Migration Summary: {migration_summary}")


def cleanup_task():
    """Clean up temporary files and reset batch state."""
    for temp_path in TEMP_PATHS:
        if os.path.exists(temp_path):
            for filename in os.listdir(temp_path):
                file_path = os.path.join(temp_path, filename)
                try:
                    if os.path.isfile(file_path) or os.path.islink(file_path):
                        os.unlink(file_path)
                    elif os.path.isdir(file_path):
                        shutil.rmtree(file_path)
                except Exception as e:
                    logger.warning(f"Failed to delete {file_path}: {e}")
    bt.reset_current_batch_id()
    logger.info("task_id = update_dashboard")

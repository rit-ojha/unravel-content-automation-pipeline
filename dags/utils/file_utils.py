"""File processing utilities for metadata extraction."""

import logging
from pathlib import Path
from utils.metadata_extractor import MetadataExtractor
from utils.database_utils import insert_metadata_into_db, mark_file_processed

logger = logging.getLogger(__name__)

def extract_metadata_from_files(conn, batch_info: dict, batch_id: str):
    """Extract and store metadata for all files in batch.
    
    Args:
        conn: Google Drive API connection.
        batch_info: Dict mapping file IDs to source paths.
        batch_id: Current batch ID.
        
    Returns:
        Dict with extraction statistics (total_files, success_count, error_count).
    """
    logger.info(f"Extracting metadata from {len(batch_info)} files...")

    metadata_extractor = MetadataExtractor(conn)

    success_count = 0
    error_count = 0

    for file_id, source_file_path in batch_info.items():
        try:
            logger.info(f"Processing {source_file_path}")

            file_metadata = metadata_extractor.get_file_metadata(
                file_id, source_file_path, batch_id
            )
            if file_metadata:
                insert_metadata_into_db(file_metadata)
                mark_file_processed(file_id, batch_id)
                logger.debug(
                    f"File {Path(source_file_path).name} processed: {file_metadata.get('file_size', 0) / 1024:.1f} KB"
                )
                success_count += 1
            else:
                logger.error(f"ERROR: Failed to extract metadata")
                error_count += 1

        except Exception as e:
            logger.error(f"ERROR: {Path(source_file_path).name}: {e}")
            error_count += 1
    extraction_summary = {
        'total_files': len(batch_info),
        'success_count': success_count,
        'error_count': error_count
    }
    return extraction_summary

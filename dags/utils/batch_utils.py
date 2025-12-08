"""Batch tracking and management utilities."""

import json
import os
import logging
from airflow.sdk import Variable
from uuid import uuid4
from utils.constants import BATCH_INFO_DIR

logger = logging.getLogger(__name__)


def set_current_batch_id():
    """Generate and store new batch ID in Airflow Variables."""
    batch_id = f"batch-{str(uuid4())}"
    Variable.set("CURRENT_BATCH_ID", batch_id)
    logger.info(f"Batch ID: {batch_id}")


def get_current_batch_id():
    """Retrieve current batch ID from Airflow Variables.
    
    Returns:
        Current batch ID string.
    """
    return Variable.get("CURRENT_BATCH_ID")


def get_batch_info_filepath():
    """Get file path for current batch info JSON.
    
    Returns:
        Full path to batch info file.
    """
    current_batch_id = get_current_batch_id()
    batch_info_filename = f"info_{current_batch_id}.json"
    batch_info_filepath = os.path.join(BATCH_INFO_DIR, batch_info_filename)
    return batch_info_filepath


def record_batch_info(files_in_batch: dict):
    """Save batch file information to JSON file.
    
    Args:
        files_in_batch: Dict mapping file IDs to paths.
    """
    if not os.path.exists(BATCH_INFO_DIR):
        os.makedirs(BATCH_INFO_DIR, exist_ok=True)

    batch_info_filepath = get_batch_info_filepath()

    with open(batch_info_filepath, mode="w", encoding="utf-8") as batch_info_file:
        json.dump(files_in_batch, batch_info_file, indent=4)
        batch_info_file.truncate()
    logger.debug(f"Batch info recorded: {batch_info_filepath}")


def read_batch_info_file():
    """Read batch info from JSON file.
    
    Returns:
        Dict with batch file information.
    """
    batch_info_filepath = get_batch_info_filepath()
    with open(batch_info_filepath, mode="r", encoding="utf-8") as batch_info_file:
        info = json.load(batch_info_file)
    return info

def reset_current_batch_id():
    """Clear current batch ID from Airflow Variables."""
    Variable.set("CURRENT_BATCH_ID", "")
    logger.info("Batch ID reset")

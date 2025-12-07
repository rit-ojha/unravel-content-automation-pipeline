"""
TASKS
-----
> check for files in source location
    - if yes, proceed (bonus: keep track of new files)
    - else skip
> download files in temp location
> extract file metadata from file objects, store in SQLite DB
> move files to destination folder
> fetch data for dashboard (how to periodically update dashboard?)
"""
from utils.pipeline_constants import (
    DRIVE_SOURCE_ID,
    DRIVE_DESTINATION_ID
)
import utils.pipeline_helper_methods as ph
from airflow.sdk import Variable
import os

def check_files_in_source():
    """
    1. Connect to source location
    2. List all folders and files
        > if no folders OR folders but no files, return false
        > if folders found, run validations
        > provide filtered list of files in temp folder
        > return true
    """
    return ph.traverse_directories()


def download_files():
    """
    1. Connect to source location
    2. Refer to file list provided in temp folder
    3. Download files to temp folder
    """
    print("task_id = download_files")
    batch_info: dict = ph.read_batch_info_file()
    print(f"{len(batch_info)} files in source")
    for id in batch_info.keys():
        print(f"File ID: {id}, Filename: {os.path.basename(batch_info[id])}")

def extract_metadata():
    """

    """
    print("task_id = extract_metadata")

def transfer_files():
    print("task_id = transfer_files")

def update_dashboard():
    # Reset batch ID
    Variable.set("CURRENT_BATCH_ID", "")
    print("task_id = update_dashboard")
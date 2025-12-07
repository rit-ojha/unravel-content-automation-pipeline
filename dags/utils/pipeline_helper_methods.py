from airflow.sdk import Variable
from uuid import uuid4
from utils.pipeline_helper_classes import DriveTraverser
from utils.pipeline_constants import (
    DRIVE_CONN_ID,
    BATCH_INFO_DIR,
    DRIVE_SOURCE_ID
)
import os
import json

# Helper functions
def connect_to_drive():
    from airflow.providers.google.suite.hooks.drive import GoogleDriveHook
    try:
        hook = GoogleDriveHook(gcp_conn_id=DRIVE_CONN_ID)
        conn = hook.get_conn()
        print("Connected to Google Drive")
        return conn
    except Exception as e:
        print(f"ERROR: Could not connect to Google Drive: {e}")
        return None

def set_current_batch_id():
    batch_id = f"batch-{str(uuid4())}"
    Variable.set("CURRENT_BATCH_ID", batch_id)
    print(f"Batch ID: {batch_id}")

def get_current_batch_id():
    return Variable.get("CURRENT_BATCH_ID")

def get_batch_info_filepath():
    current_batch_id = get_current_batch_id()
    batch_info_filename = f"info_{current_batch_id}.json"
    batch_info_filepath = os.path.join(BATCH_INFO_DIR, batch_info_filename)
    return batch_info_filepath

def record_batch_info(files_in_batch: dict):
    if not os.path.exists(BATCH_INFO_DIR):
        os.makedirs(BATCH_INFO_DIR, exist_ok = True)
    
    batch_info_filepath = get_batch_info_filepath()
    
    with open(batch_info_filepath, mode = "w", encoding = "utf-8") as batch_info_file:
        json.dump(files_in_batch, batch_info_file, indent = 4)
        batch_info_file.truncate()
    print(f"Batch info recorded: {batch_info_filepath}")

def read_batch_info_file():
    batch_info_filepath = get_batch_info_filepath()
    with open(batch_info_filepath, mode = "r", encoding = "utf-8") as batch_info_file:
        info = json.load(batch_info_file)
    return info

def traverse_directories():
    conn = connect_to_drive()
    if conn:
        files_in_batch: dict = DriveTraverser(DRIVE_SOURCE_ID, conn).traverse()
        if files_in_batch:
            print(f"{len(files_in_batch)} found in source.")
            set_current_batch_id()
            record_batch_info(files_in_batch)
            return True
        else:
            print(f"No new files found in source.")
            return False
    else:
        print("CONNECTION FAILURE: Connection object does not exist.")
        return False
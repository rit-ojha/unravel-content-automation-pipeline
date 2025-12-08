"""Configuration constants loaded from Airflow Variables."""

from airflow.sdk import Variable

EMAIL_ON_FAILURE = Variable.get("EMAIL_ON_FAILURE")

DRIVE_CONN_OBJECT = Variable.get("GOOGLE_DRIVE_CONN", deserialize_json = True)
DRIVE_CONN_ID = DRIVE_CONN_OBJECT["CONN_ID"]
DRIVE_SOURCE_ID = DRIVE_CONN_OBJECT["FOLDER_IDS"]["SOURCE"]
DRIVE_DESTINATION_ID = DRIVE_CONN_OBJECT["FOLDER_IDS"]["DESTINATION"]

TEMP_PATHS = Variable.get("TEMP_PATHS", deserialize_json = True)
BATCH_FILES_DIR = TEMP_PATHS["BATCH_FILES_PATH"]
BATCH_INFO_DIR = TEMP_PATHS["BATCH_INFO_PATH"]

DATA_PATH = Variable.get("DATA_PATH")
SQL_PATH = Variable.get("SQL_PATH")

from collections import deque
from enum import Enum
from datetime import datetime
from pathlib import Path
import re

class MIMEType(Enum):
    FOLDER = "folder"
    VIDEO = "video"
    IMAGE = "image"
    OTHER = "other"

class TypeDetector:
    def __init__(self, file_object: dict):
        self.mime_type = file_object["mimeType"]
    
    def detect(self):
        if "folder" in self.mime_type:
            return MIMEType.FOLDER
        elif "video" in self.mime_type:
            return MIMEType.VIDEO
        elif "image" in self.mime_type:
            return MIMEType.IMAGE
        else:
            return MIMEType.OTHER

class FolderValidator:
    def __init__(self, file_object: dict):
        self.file_object = file_object
    
    def validate(self):
        if self.valid_date_check():
            return True
        else:
            return self.valid_name_check()
    
    def valid_date_check(self):
        try:
            date = datetime.strptime(self.file_object["name"], "%Y-%m-%d")
            if date.date() <= datetime.today().date():
                return True
            else:
                return False
        except ValueError:
            return False
    
    def valid_name_check(self):
        pattern = r"[A-Za-z]+"
        return bool(re.fullmatch(pattern, self.file_object["name"]))


class FileValidator:
    def __init__(self, file_object: dict):
        self.file_object = file_object
    
    def validate(self):
        if self.validate_type() and self.validate_name():
            return True
        else:
            return False
    
    def validate_type(self):
        if TypeDetector(self.file_object).detect() in [MIMEType.VIDEO, MIMEType.IMAGE]:
            return True
        else:
            return False
    
    def validate_name(self):
        # Can contain ASCII, underscore and dot
        # pattern = r"[A-Za-z0-9 _.]+"
        # if re.fullmatch(pattern, self.file_object["name"]):
        #print("Name validation to be added, return True by default")
        return True
        # Should not be empty extension
        # Should not be without extension

class Validator:
    def __init__(self, file_object: dict):
        self.file_object = file_object
    
    def validate(self):
        if TypeDetector(self.file_object).detect() == MIMEType.FOLDER:
            return FolderValidator(self.file_object).validate()
        else:
            return FileValidator(self.file_object).validate()

class DriveTraverser:
    def __init__(self, root, conn):
        self.root = root
        self.stack = None
        self.conn = conn
        self.valid_files = {}
    
    def list_files(self, folder_id: str):
        query = (
            f"'{folder_id}' in parents and trashed = false"
        )
        fields = f"files(id, name, parents, mimeType)"
        results = self.conn.files().list(
                q = query,
                fields = fields
            ).execute()
        files = results.get("files", [])
        return files
    
    def initialize_stack(self):
        self.stack = deque([(file_object, Path(file_object["name"])) for file_object in self.list_files(self.root)])

    def traverse(self):
        self.initialize_stack()
        while self.stack:
            file_object, path = self.stack.pop()
            if not self.process(file_object, path):
                continue
            for file in self.list_files(file_object["id"]):
                self.stack.append((file, path/file["name"]))
        return self.valid_files
    
    def process(self, file_object: dict, path: Path):
        if not Validator(file_object).validate():
            print(f"Invalid object: {file_object['name']}")
            return False
        else:
            # Store path in temp file if type is file
            if not TypeDetector(file_object).detect() == MIMEType.FOLDER:
                self.store_path(file_object, path)
            return True
    
    def store_path(self, file_object, path):
        self.valid_files[file_object["id"]] = str(path)



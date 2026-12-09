"""Reading and writing the JSON data files.

Adapted from services/storage_service.py in the SmartBudget JA project.
The important behaviour is kept: a file that exists but cannot be parsed
raises instead of being silently replaced by the default.
"""

import json
import os
import tempfile
from pathlib import Path


class DataFileError(ValueError):
    """A data file exists but cannot be read as JSON."""


def load_json(file_path, default):
    path = Path(file_path)
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        # Never reset or overwrite the file here: returning the default
        # would throw away the user's data on the next save.
        raise DataFileError(
            f"{path} is not valid JSON. "
            "Fix or restore the file; it was not changed."
        ) from error


def save_json(file_path, data):
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            suffix=".tmp",
            delete=False
        ) as file:
            temporary_path = file.name
            json.dump(data, file, indent=4)
        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.remove(temporary_path)

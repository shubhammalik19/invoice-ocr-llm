"""
File operations and metadata utilities.
"""

import json
import hashlib
import traceback
from pathlib import Path
from datetime import datetime
from invoice_processor.logging_config import get_logger, log_error


def append_jsonl(path: Path, obj: dict):
    """Append object to JSONL file with timestamp"""
    obj_with_timestamp = obj.copy()
    obj_with_timestamp["timestamp"] = datetime.now().isoformat()
    
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj_with_timestamp, ensure_ascii=False, default=str) + "\n")


def get_file_metadata(file_path: Path) -> dict:
    """Get comprehensive file metadata for learn store"""
    try:
        stat = file_path.stat()
        with open(file_path, 'rb') as f:
            content = f.read()
            file_hash = hashlib.md5(content).hexdigest()
        
        return {
            "source": file_path.name,
            "source_hash": file_hash,
            "filesize_bytes": stat.st_size,
            "modified_time": datetime.fromtimestamp(stat.st_mtime).isoformat()
        }
    except Exception:
        return {
            "source": file_path.name,
            "source_hash": None,
            "filesize_bytes": 0,
            "modified_time": None
        }


def safe_file_operation(operation_name: str, operation_func, *args, **kwargs):
    """Wrapper for safe file operations with logging"""
    logger = get_logger("file_operations")
    try:
        logger.debug(f"Performing {operation_name}")
        result = operation_func(*args, **kwargs)
        logger.debug(f"Successfully completed {operation_name}")
        return result
    except PermissionError as e:
        log_error(e, f"Permission denied during {operation_name}")
        raise
    except FileNotFoundError as e:
        log_error(e, f"File not found during {operation_name}")
        raise
    except Exception as e:
        log_error(e, f"Unexpected error during {operation_name}")
        logger.debug(f"Full traceback: {traceback.format_exc()}")
        raise

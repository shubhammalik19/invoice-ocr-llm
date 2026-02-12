"""
Simple logging configuration for Python projects.

Usage:
    from logging_config import setup_logging, get_logger
    
    # Setup logging once at the start of your application
    setup_logging(level="INFO")
    
    # Get logger for any module
    logger = get_logger(__name__)
    logger.info("This is a log message")
"""

import logging
import sys
from pathlib import Path
from datetime import datetime


def setup_logging(level="INFO", log_dir="logs", console=True, file_logging=True):
    """
    Setup simple logging configuration.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_dir: Directory for log files
        console: Whether to log to console
        file_logging: Whether to log to files
    """
    # Create logs directory
    if file_logging:
        Path(log_dir).mkdir(exist_ok=True)
    
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[]
    )
    
    root_logger = logging.getLogger()
    
    # Console handler
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(
            logging.Formatter('%(asctime)s | %(levelname)-8s | %(message)s', '%H:%M:%S')
        )
        root_logger.addHandler(console_handler)
    
    # File handlers
    if file_logging:
        # Main log file with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        main_log = Path(log_dir) / f"app_{timestamp}.log"
        
        file_handler = logging.FileHandler(main_log, encoding='utf-8')
        file_handler.setFormatter(
            logging.Formatter(
                '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s | %(message)s',
                '%Y-%m-%d %H:%M:%S'
            )
        )
        root_logger.addHandler(file_handler)
        
        # Error log file (warnings and above only)
        error_handler = logging.FileHandler(Path(log_dir) / "errors.log", encoding='utf-8')
        error_handler.setLevel(logging.WARNING)
        error_handler.setFormatter(
            logging.Formatter(
                '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
                '%Y-%m-%d %H:%M:%S'
            )
        )
        root_logger.addHandler(error_handler)
    
    # Log setup completion
    logger = logging.getLogger("setup")
    logger.info(f"Logging configured - Level: {level.upper()}, Dir: {log_dir if file_logging else 'Console only'}")


def get_logger(name):
    """Get a logger for the specified name (usually __name__)."""
    return logging.getLogger(name)


# Convenience functions
def log_error(error, context=""):
    """Log an error with optional context."""
    logger = get_logger("error")
    message = f"{context}: {error}" if context else str(error)
    logger.error(message)


def log_success(message, **kwargs):
    """Log a success message with optional key-value pairs."""
    logger = get_logger("success")
    extra = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
    full_message = f"SUCCESS: {message}"
    if extra:
        full_message += f" | {extra}"
    logger.info(full_message)


def log_progress(current, total, item_name=""):
    """Log progress through a series of items."""
    logger = get_logger("progress")
    progress = f"[{current}/{total}]"
    message = f"{progress} {item_name}" if item_name else progress
    logger.info(message)


# Example usage
if __name__ == "__main__":
    # Setup logging
    setup_logging(level="DEBUG")
    
    # Get logger
    logger = get_logger("example")
    
    # Test different levels
    logger.debug("Debug message")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")
    
    # Test convenience functions
    log_success("Operation completed", file="test.pdf", duration="2.5s")
    log_error(ValueError("Invalid input"), "Data processing")
    log_progress(3, 10, "processing file_3.pdf")
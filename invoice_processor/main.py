#!/usr/bin/env python3
"""
Invoice Processing Pipeline - Main Entry Point

A comprehensive invoice processing pipeline with OCR, template matching,
and data extraction capabilities.
"""

import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from invoice_processor.core.batch_processor import batch_process
from invoice_processor.logging_config import get_logger


def main():
    """Main entry point for the invoice processing pipeline."""
    # Parse command line arguments
    lang = "eng+hin"
    force = False
    log_level = "INFO"
    debug_mode = False
    
    for arg in sys.argv[1:]:
        if arg.startswith("--lang="):
            lang = arg.split("=", 1)[1]
        elif arg == "--force-ocr":
            force = True
        elif arg.startswith("--log-level="):
            log_level = arg.split("=", 1)[1].upper()
        elif arg == "--debug":
            log_level = "DEBUG"
            debug_mode = True
        elif arg in ["--help", "-h"]:
            print("""
Invoice Processing Pipeline

Usage: python main.py [options]

Options:
  --lang=LANG          OCR language (default: eng+hin)
  --force-ocr         Force re-OCR of existing files
  --log-level=LEVEL   Logging level (DEBUG, INFO, WARNING, ERROR)
  --debug             Enable debug mode with detailed analysis
  --help, -h          Show this help message

Examples:
  python main.py
  python main.py --lang=eng --force-ocr --debug
  python main.py --log-level=WARNING

Directory Structure:
  incoming/           - Place your PDF files here
  templates/          - Place your YAML template files here
  ocred/             - OCR processed files (intermediate)
  out/               - Final JSON and CSV results
  logs/              - All log files
  learn/             - Learning data and notebooks
            """)
            sys.exit(0)
    
    try:
        stats = batch_process(
            languages=lang, 
            force_ocr=force, 
            log_level=log_level,
            debug_mode=debug_mode
        )
        
        # Exit with appropriate code
        if stats['extraction_success'] > 0:
            sys.exit(0)  # Success
        elif stats['total_files'] == 0:
            sys.exit(1)  # No files to process
        else:
            sys.exit(2)  # Processing errors
            
    except KeyboardInterrupt:
        logger = get_logger("main")
        logger.info("🛑 Processing interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger = get_logger("main")
        logger.error(f"Fatal error in main execution: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

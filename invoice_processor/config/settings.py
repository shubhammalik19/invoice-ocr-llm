"""
Configuration settings for the invoice processing pipeline.
"""

from pathlib import Path

# Get project root directory (parent of invoice_processor)
PROJECT_ROOT = Path(__file__).parent.parent.parent

# Directory structure - all paths relative to project root
INCOMING_DIR = PROJECT_ROOT / "incoming"
OCRED_DIR    = PROJECT_ROOT / "ocred"
TEMPLATE_DIR = PROJECT_ROOT / "templates"  # Renamed from my_templates
OUT_DIR      = PROJECT_ROOT / "out"
LOGS_DIR     = PROJECT_ROOT / "logs"
LEARN_DIR    = PROJECT_ROOT / "learn"

# Create directories
for dir_path in [INCOMING_DIR, OCRED_DIR, TEMPLATE_DIR, OUT_DIR, LOGS_DIR, LEARN_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

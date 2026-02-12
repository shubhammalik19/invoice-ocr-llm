#!/usr/bin/env python3
"""
Quick Test Script
================

Quick verification that the test system is working correctly.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def main():
    print("🧪 QUICK TEST SYSTEM VERIFICATION")
    print("=" * 50)
    
    # Test imports
    try:
        from invoice_processor.core.ocr_processor import SimpleOCRProcessor
        from invoice_processor.core.template_manager import SimpleTemplateManager
        print("✅ Core imports: OK")
    except ImportError as e:
        print(f"❌ Core imports failed: {e}")
        return False
    
    # Test image availability
    image_found = False
    for directory in [project_root / "incoming", project_root / "CAT_IM"]:
        if directory.exists():
            images = list(directory.glob("*.jpg"))
            if images:
                image_found = True
                print(f"✅ Test images: Found {len(images)} in {directory.name}")
                break
    
    if not image_found:
        print("⚠️  Test images: None found (tests will skip image operations)")
    
    # Test virtual environment
    try:
        venv_python = project_root / 'venv' / 'bin' / 'python'
        if venv_python.exists():
            print("✅ Virtual environment: Available")
        else:
            print("⚠️  Virtual environment: Not found")
    except:
        print("⚠️  Virtual environment: Check failed")
    
    print(f"\\n🎯 Test system ready!")
    print(f"Run tests with:")
    print(f"   cd tests")
    print(f"   python run_tests.py                    # All tests")
    print(f"   python run_tests.py --category unit    # Unit tests only")
    print(f"   python run_tests.py --image path.jpg   # Single image test")
    print(f"   python run_tests.py --fault-detection  # Fault analysis")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

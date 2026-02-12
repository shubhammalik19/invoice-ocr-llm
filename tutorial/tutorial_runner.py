#!/usr/bin/env python3
"""
Tutorial Runner - Validates and tests all tutorial notebooks
Run this script to check if all tutorials are working correctly.
"""

import subprocess
import sys
from pathlib import Path

def run_notebook(notebook_path):
    """Run a notebook and return success status"""
    try:
        result = subprocess.run([
            'jupyter', 'nbconvert', '--execute', '--to', 'notebook', 
            '--inplace', str(notebook_path)
        ], capture_output=True, text=True, timeout=120)
        
        return result.returncode == 0, result.stderr
    except subprocess.TimeoutExpired:
        return False, "Timeout: Notebook took too long to execute"
    except Exception as e:
        return False, f"Error: {str(e)}"

def main():
    tutorial_dir = Path(__file__).parent
    
    # Tutorial notebooks in order
    notebooks = [
        "00_setup.ipynb",
        "01_opencv_basics.ipynb", 
        "02_paddleocr_basics.ipynb",
        "02_ocrmypdf_basics.ipynb",
        "03_text_sanitization.ipynb",
        "04_template_selection.ipynb",
        "05_extraction_demo.ipynb",
        "06_batch_pipeline.ipynb",
        "07_end_to_end_pipeline.ipynb",
        "invoice_processing_tutorial.ipynb"
    ]
    
    print("🧪 Testing Tutorial Notebooks")
    print("=" * 50)
    
    results = []
    
    for notebook in notebooks:
        notebook_path = tutorial_dir / notebook
        
        if not notebook_path.exists():
            print(f"❌ {notebook} - NOT FOUND")
            results.append((notebook, False, "File not found"))
            continue
            
        print(f"🔄 Testing {notebook}...")
        
        success, error = run_notebook(notebook_path)
        
        if success:
            print(f"✅ {notebook} - PASSED")
            results.append((notebook, True, ""))
        else:
            print(f"❌ {notebook} - FAILED")
            print(f"   Error: {error}")
            results.append((notebook, False, error))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 SUMMARY")
    print("=" * 50)
    
    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All tutorials are working correctly!")
        return 0
    else:
        print("⚠️  Some tutorials need attention:")
        for notebook, success, error in results:
            if not success:
                print(f"  - {notebook}: {error}")
        return 1

if __name__ == "__main__":
    sys.exit(main())

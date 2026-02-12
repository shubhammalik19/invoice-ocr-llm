#!/usr/bin/env python3
"""
Systematic Test Runner for Invoice OCR Pipeline
===============================================

This script runs tests systematically and provides comprehensive fault detection
for image processing issues.

Usage:
    python run_tests.py                           # Run all tests
    python run_tests.py --category unit           # Run specific category
    python run_tests.py --image path/to/img.jpg   # Test specific image
    python run_tests.py --verbose                 # Detailed output
    python run_tests.py --fault-detection         # Run fault detection only
"""

import sys
import argparse
import subprocess
import time
from pathlib import Path
import json
from typing import Dict, List, Optional


class TestRunner:
    """Systematic test runner with fault detection capabilities"""
    
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.test_results = {}
        self.start_time = time.time()
        
        # Test categories and their descriptions
        self.categories = {
            'unit': 'Component unit tests',
            'image': 'Image processing and OCR tests',
            'integration': 'End-to-end pipeline tests',
            'performance': 'Performance benchmarks'
        }
    
    def run_category_tests(self, category: str) -> Dict:
        """Run all tests in a specific category"""
        category_dir = Path(__file__).parent / category
        
        if not category_dir.exists():
            return {'error': f'Category {category} not found'}
        
        print(f"\n{'='*20} {category.upper()} TESTS {'='*20}")
        
        test_files = list(category_dir.glob("test_*.py"))
        if not test_files:
            print(f"No test files found in {category}")
            return {'passed': 0, 'total': 0, 'files': []}
        
        results = {'passed': 0, 'total': len(test_files), 'files': []}
        
        for test_file in test_files:
            print(f"\n📝 Running {test_file.name}...")
            
            try:
                # Run test with virtual environment
                venv_python = Path(__file__).parent.parent / 'venv' / 'bin' / 'python'
                
                result = subprocess.run([
                    str(venv_python), str(test_file)
                ], cwd=test_file.parent.parent, capture_output=True, text=True, timeout=120)
                
                if result.returncode == 0:
                    print(f"✅ {test_file.name} - PASSED")
                    results['passed'] += 1
                    status = 'PASSED'
                else:
                    print(f"❌ {test_file.name} - FAILED")
                    if self.verbose and result.stderr:
                        print(f"   Error: {result.stderr.strip()[:300]}...")
                    status = 'FAILED'
                
                results['files'].append({
                    'name': test_file.name,
                    'status': status,
                    'output': result.stdout if result.returncode == 0 else result.stderr
                })
                
            except subprocess.TimeoutExpired:
                print(f"⏰ {test_file.name} - TIMEOUT")
                results['files'].append({
                    'name': test_file.name,
                    'status': 'TIMEOUT',
                    'output': 'Test exceeded 120 second timeout'
                })
            except Exception as e:
                print(f"💥 {test_file.name} - ERROR: {e}")
                results['files'].append({
                    'name': test_file.name,
                    'status': 'ERROR',
                    'output': str(e)
                })
        
        success_rate = (results['passed'] / results['total']) * 100 if results['total'] > 0 else 0
        print(f"\n📊 {category} Results: {results['passed']}/{results['total']} passed ({success_rate:.1f}%)")
        
        return results
    
    def test_single_image(self, image_path: str) -> Dict:
        """Test a single image for OCR quality and fault detection"""
        print(f"\n🖼️  SINGLE IMAGE TEST: {image_path}")
        print("=" * 60)
        
        image_file = Path(image_path)
        if not image_file.exists():
            return {'error': f'Image not found: {image_path}'}
        
        # Run image test using the image tester
        try:
            venv_python = Path(__file__).parent.parent / 'venv' / 'bin' / 'python'
            test_script = Path(__file__).parent / 'image' / 'test_single_image.py'
            
            result = subprocess.run([
                str(venv_python), str(test_script), str(image_file)
            ], cwd=Path(__file__).parent.parent, capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                print("✅ Image test completed successfully")
                print(result.stdout)
                return {'status': 'success', 'output': result.stdout}
            else:
                print("❌ Image test failed")
                if self.verbose:
                    print(result.stderr)
                return {'status': 'failed', 'output': result.stderr}
                
        except Exception as e:
            return {'status': 'error', 'output': str(e)}
    
    def run_fault_detection(self) -> Dict:
        """Run comprehensive fault detection across the system"""
        print(f"\n🔍 FAULT DETECTION ANALYSIS")
        print("=" * 50)
        
        try:
            venv_python = Path(__file__).parent.parent / 'venv' / 'bin' / 'python'
            fault_script = Path(__file__).parent / 'image' / 'test_fault_detection.py'
            
            result = subprocess.run([
                str(venv_python), str(fault_script)
            ], cwd=Path(__file__).parent.parent, capture_output=True, text=True, timeout=180)
            
            if result.returncode == 0:
                print("✅ Fault detection completed")
                print(result.stdout)
                return {'status': 'success', 'output': result.stdout}
            else:
                print("❌ Fault detection failed")
                if self.verbose:
                    print(result.stderr)
                return {'status': 'failed', 'output': result.stderr}
                
        except Exception as e:
            return {'status': 'error', 'output': str(e)}
    
    def run_all_tests(self) -> Dict:
        """Run all test categories"""
        print("🧪 INVOICE OCR SYSTEMATIC TEST SUITE")
        print("=" * 60)
        
        all_results = {}
        total_passed = 0
        total_tests = 0
        
        for category, description in self.categories.items():
            results = self.run_category_tests(category)
            all_results[category] = results
            
            if 'passed' in results:
                total_passed += results['passed']
                total_tests += results['total']
        
        # Generate summary report
        duration = time.time() - self.start_time
        
        print("\n" + "=" * 60)
        print("📊 FINAL TEST SUMMARY")
        print("=" * 60)
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {total_passed}")
        print(f"Failed: {total_tests - total_passed}")
        print(f"Success Rate: {(total_passed/total_tests*100):.1f}%" if total_tests > 0 else "N/A")
        print(f"Duration: {duration:.1f}s")
        
        # Category breakdown
        print(f"\nCategory Breakdown:")
        for category, results in all_results.items():
            if 'passed' in results:
                rate = (results['passed'] / results['total']) * 100 if results['total'] > 0 else 0
                print(f"  {category:12} {results['passed']:3}/{results['total']:3} ({rate:5.1f}%)")
        
        if total_passed == total_tests and total_tests > 0:
            print("\n🎉 ALL TESTS PASSED!")
            return {'status': 'success', 'results': all_results}
        elif total_passed > 0:
            print(f"\n⚠️  {total_tests - total_passed} tests failed")
            return {'status': 'partial', 'results': all_results}
        else:
            print("\n❌ ALL TESTS FAILED")
            return {'status': 'failed', 'results': all_results}


def main():
    parser = argparse.ArgumentParser(description='Invoice OCR Test Suite')
    parser.add_argument('--category', choices=['unit', 'image', 'integration', 'performance'],
                       help='Run tests for specific category only')
    parser.add_argument('--image', help='Test specific image file')
    parser.add_argument('--fault-detection', action='store_true',
                       help='Run fault detection analysis only')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Enable verbose output')
    
    args = parser.parse_args()
    
    runner = TestRunner(verbose=args.verbose)
    
    if args.image:
        # Test single image
        result = runner.test_single_image(args.image)
        return 0 if result.get('status') == 'success' else 1
    
    elif args.fault_detection:
        # Run fault detection only
        result = runner.run_fault_detection()
        return 0 if result.get('status') == 'success' else 1
    
    elif args.category:
        # Run specific category
        result = runner.run_category_tests(args.category)
        return 0 if result.get('passed', 0) == result.get('total', 1) else 1
    
    else:
        # Run all tests
        result = runner.run_all_tests()
        return 0 if result.get('status') == 'success' else 1


if __name__ == "__main__":
    sys.exit(main())

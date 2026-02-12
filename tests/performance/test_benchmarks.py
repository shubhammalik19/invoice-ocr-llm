#!/usr/bin/env python3
"""
Performance Benchmark Tests
===========================

Benchmarks the OCR pipeline performance and compares different approaches.
"""

import sys
import time
import statistics
from pathlib import Path
import cv2
import numpy as np
import pytesseract

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from invoice_processor.core.ocr_processor import SimpleOCRProcessor
from invoice_processor.core.template_manager import SimpleTemplateManager
from invoice_processor.main import InvoiceProcessor


class PerformanceBenchmark:
    """Performance benchmarking system"""
    
    def __init__(self):
        self.ocr_processor = SimpleOCRProcessor(lang="eng")
        self.template_manager = SimpleTemplateManager()
        self.invoice_processor = InvoiceProcessor()
    
    def benchmark_ocr_methods(self, image_path: str) -> dict:
        """Benchmark different OCR approaches"""
        print("⚡ OCR METHOD PERFORMANCE COMPARISON")
        print("-" * 40)
        
        if not Path(image_path).exists():
            return {'error': f'Image not found: {image_path}'}
        
        results = {}
        
        # Load image once
        img = cv2.imread(image_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Method 1: Direct Tesseract (baseline)
        print("Testing direct Tesseract...")
        times = []
        for i in range(3):  # Run 3 times for average
            start = time.time()
            try:
                text = pytesseract.image_to_string(gray)
                times.append(time.time() - start)
            except Exception as e:
                times.append(999)  # Error time
        
        results['direct_tesseract'] = {
            'avg_time': statistics.mean(times),
            'min_time': min(times),
            'max_time': max(times),
            'method': 'Direct pytesseract.image_to_string()'
        }
        print(f"   Average: {results['direct_tesseract']['avg_time']:.3f}s")
        
        # Method 2: SimpleOCRProcessor without preprocessing
        print("Testing SimpleOCRProcessor (no preprocessing)...")
        times = []
        for i in range(3):
            start = time.time()
            try:
                result = self.ocr_processor.process_image(image_path, use_preprocessing=False)
                times.append(time.time() - start)
            except Exception as e:
                times.append(999)
        
        results['simple_ocr_raw'] = {
            'avg_time': statistics.mean(times),
            'min_time': min(times),
            'max_time': max(times),
            'method': 'SimpleOCRProcessor (raw)'
        }
        print(f"   Average: {results['simple_ocr_raw']['avg_time']:.3f}s")
        
        # Method 3: SimpleOCRProcessor with preprocessing
        print("Testing SimpleOCRProcessor (with preprocessing)...")
        times = []
        for i in range(3):
            start = time.time()
            try:
                result = self.ocr_processor.process_image(image_path, use_preprocessing=True)
                times.append(time.time() - start)
            except Exception as e:
                times.append(999)
        
        results['simple_ocr_processed'] = {
            'avg_time': statistics.mean(times),
            'min_time': min(times),
            'max_time': max(times),
            'method': 'SimpleOCRProcessor (preprocessed)'
        }
        print(f"   Average: {results['simple_ocr_processed']['avg_time']:.3f}s")
        
        # Method 4: Complete pipeline
        print("Testing complete pipeline...")
        times = []
        for i in range(3):
            start = time.time()
            try:
                result = self.invoice_processor.process_invoice(image_path)
                times.append(time.time() - start)
            except Exception as e:
                times.append(999)
        
        results['complete_pipeline'] = {
            'avg_time': statistics.mean(times),
            'min_time': min(times),
            'max_time': max(times),
            'method': 'Complete InvoiceProcessor pipeline'
        }
        print(f"   Average: {results['complete_pipeline']['avg_time']:.3f}s")
        
        # Find fastest method
        fastest_method = min(results.keys(), key=lambda k: results[k]['avg_time'])
        fastest_time = results[fastest_method]['avg_time']
        
        print(f"\\n🏆 Fastest method: {results[fastest_method]['method']}")
        print(f"   Time: {fastest_time:.3f}s")
        
        # Calculate relative performance
        print(f"\\n📊 Relative Performance:")
        for method, data in results.items():
            relative_speed = fastest_time / data['avg_time']
            slowdown = data['avg_time'] / fastest_time
            print(f"   {data['method'][:30]:<30} {data['avg_time']:.3f}s ({slowdown:.1f}x slower)")
        
        results['fastest_method'] = fastest_method
        results['baseline_time'] = fastest_time
        
        return results
    
    def benchmark_psm_modes(self, image_path: str) -> dict:
        """Benchmark different PSM modes"""
        print(f"\\n🔧 PSM MODE PERFORMANCE COMPARISON")
        print("-" * 40)
        
        if not Path(image_path).exists():
            return {'error': f'Image not found: {image_path}'}
        
        # Load and preprocess image
        img = cv2.imread(image_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply preprocessing
        thr_adapt = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 35, 11)
        k3 = cv2.getStructuringElement(cv2.MORPH_RECT, (3,3))
        clean = cv2.morphologyEx(thr_adapt, cv2.MORPH_OPEN, k3, iterations=1)
        clean = cv2.morphologyEx(clean, cv2.MORPH_CLOSE, k3, iterations=1)
        
        psm_modes = [3, 4, 6, 7, 8, 11, 12, 13]
        results = {}
        
        print("Testing PSM modes...")
        for psm in psm_modes:
            print(f"   PSM {psm}...", end="")
            
            times = []
            confidences = []
            text_lengths = []
            
            # Test each PSM mode 3 times
            for i in range(3):
                start = time.time()
                try:
                    text, conf, cfg = self.ocr_processor.ocr_text_and_conf(clean, psm)
                    processing_time = time.time() - start
                    
                    times.append(processing_time)
                    confidences.append(conf if conf > 0 else 0)
                    text_lengths.append(len(text))
                    
                except Exception as e:
                    times.append(999)
                    confidences.append(0)
                    text_lengths.append(0)
            
            results[f'psm_{psm}'] = {
                'psm': psm,
                'avg_time': statistics.mean(times),
                'avg_confidence': statistics.mean(confidences),
                'avg_text_length': statistics.mean(text_lengths),
                'success_rate': len([t for t in times if t < 900]) / 3  # Non-error rate
            }
            
            print(f" {results[f'psm_{psm}']['avg_time']:.3f}s, {results[f'psm_{psm}']['avg_confidence']:.1f}% conf")
        
        # Find best PSM by different criteria
        best_speed = min(results.keys(), key=lambda k: results[k]['avg_time'])
        best_confidence = max(results.keys(), key=lambda k: results[k]['avg_confidence'])
        best_completeness = max(results.keys(), key=lambda k: results[k]['avg_text_length'])
        
        print(f"\\n🏆 PSM Performance Winners:")
        print(f"   Fastest: PSM {results[best_speed]['psm']} ({results[best_speed]['avg_time']:.3f}s)")
        print(f"   Highest confidence: PSM {results[best_confidence]['psm']} ({results[best_confidence]['avg_confidence']:.1f}%)")
        print(f"   Most text: PSM {results[best_completeness]['psm']} ({results[best_completeness]['avg_text_length']:.0f} chars)")
        
        results['winners'] = {
            'fastest': results[best_speed]['psm'],
            'most_confident': results[best_confidence]['psm'],
            'most_complete': results[best_completeness]['psm']
        }
        
        return results
    
    def benchmark_preprocessing_impact(self, image_path: str) -> dict:
        """Benchmark the impact of different preprocessing steps"""
        print(f"\\n🖼️  PREPROCESSING IMPACT ANALYSIS")
        print("-" * 40)
        
        if not Path(image_path).exists():
            return {'error': f'Image not found: {image_path}'}
        
        # Load original image
        img = cv2.imread(image_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        preprocessing_steps = {
            'raw': gray,
            'gaussian_blur': cv2.GaussianBlur(gray, (3,3), 0),
            'adaptive_threshold': cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 35, 11),
            'morphology_open': None,  # Will be calculated
            'morphology_close': None,  # Will be calculated
            'complete_pipeline': None  # Will be calculated
        }
        
        # Apply morphological operations
        thr = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 35, 11)
        k3 = cv2.getStructuringElement(cv2.MORPH_RECT, (3,3))
        morph_open = cv2.morphologyEx(thr, cv2.MORPH_OPEN, k3, iterations=1)
        morph_close = cv2.morphologyEx(morph_open, cv2.MORPH_CLOSE, k3, iterations=1)
        
        preprocessing_steps['morphology_open'] = morph_open
        preprocessing_steps['morphology_close'] = morph_close
        preprocessing_steps['complete_pipeline'] = morph_close
        
        results = {}
        
        print("Testing preprocessing steps...")
        for step_name, processed_img in preprocessing_steps.items():
            print(f"   {step_name}...", end="")
            
            start = time.time()
            try:
                # Use PSM 6 for consistent comparison
                text, conf, cfg = self.ocr_processor.ocr_text_and_conf(processed_img, psm=6)
                processing_time = time.time() - start
                
                results[step_name] = {
                    'processing_time': processing_time,
                    'confidence': conf if conf > 0 else 0,
                    'text_length': len(text),
                    'step': step_name
                }
                
            except Exception as e:
                results[step_name] = {
                    'processing_time': 999,
                    'confidence': 0,
                    'text_length': 0,
                    'step': step_name,
                    'error': str(e)
                }
            
            print(f" {results[step_name]['confidence']:.1f}% conf, {results[step_name]['text_length']} chars")
        
        # Find best preprocessing step
        best_conf = max(results.keys(), key=lambda k: results[k]['confidence'])
        best_completeness = max(results.keys(), key=lambda k: results[k]['text_length'])
        
        print(f"\\n🏆 Best preprocessing:")
        print(f"   Highest confidence: {best_conf} ({results[best_conf]['confidence']:.1f}%)")
        print(f"   Most complete text: {best_completeness} ({results[best_completeness]['text_length']} chars)")
        
        results['best_confidence'] = best_conf
        results['best_completeness'] = best_completeness
        
        return results
    
    def run_performance_benchmarks(self) -> dict:
        """Run complete performance benchmark suite"""
        print("⚡ COMPREHENSIVE PERFORMANCE BENCHMARKS")
        print("=" * 60)
        
        # Find test image
        test_images = []
        for directory in [project_root / "incoming", project_root / "CAT_IM"]:
            if directory.exists():
                test_images.extend(list(directory.glob("*.jpg"))[:1])
        
        if not test_images:
            return {'error': 'No test images found for benchmarking'}
        
        test_image = str(test_images[0])
        print(f"Using test image: {Path(test_image).name}")
        
        # Run all benchmarks
        results = {}
        
        # OCR method comparison
        results['ocr_methods'] = self.benchmark_ocr_methods(test_image)
        
        # PSM mode comparison
        results['psm_modes'] = self.benchmark_psm_modes(test_image)
        
        # Preprocessing impact
        results['preprocessing'] = self.benchmark_preprocessing_impact(test_image)
        
        # Generate performance summary
        print(f"\\n📊 PERFORMANCE SUMMARY")
        print("=" * 40)
        
        if 'ocr_methods' in results and 'baseline_time' in results['ocr_methods']:
            baseline = results['ocr_methods']['baseline_time']
            print(f"🏃 Fastest OCR method: {baseline:.3f}s")
        
        if 'psm_modes' in results and 'winners' in results['psm_modes']:
            winners = results['psm_modes']['winners']
            print(f"🎯 Optimal PSM modes:")
            print(f"   Speed: PSM {winners['fastest']}")
            print(f"   Accuracy: PSM {winners['most_confident']}")
            print(f"   Completeness: PSM {winners['most_complete']}")
        
        if 'preprocessing' in results:
            best_conf = results['preprocessing']['best_confidence']
            print(f"🖼️  Best preprocessing: {best_conf}")
        
        results['test_image'] = test_image
        results['timestamp'] = time.strftime('%Y-%m-%d %H:%M:%S')
        
        return results


def main():
    """Run performance benchmarks"""
    benchmark = PerformanceBenchmark()
    results = benchmark.run_performance_benchmarks()
    
    if 'error' in results:
        print(f"❌ Benchmark failed: {results['error']}")
        return False
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

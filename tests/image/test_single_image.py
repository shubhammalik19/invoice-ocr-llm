#!/usr/bin/env python3
"""
Single Image Test - Comprehensive Image Analysis
================================================

Tests a single image for OCR quality, field extraction, and fault detection.
Can be used to identify specific issues with individual images.

Usage:
    python test_single_image.py path/to/image.jpg
"""

import sys
import argparse
from pathlib import Path
import cv2
import numpy as np
import time
import re

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from invoice_processor.core.ocr_processor import SimpleOCRProcessor
from invoice_processor.core.template_manager import SimpleTemplateManager
from invoice_processor.core.image_preprocessor import preprocess_image_basic


class SingleImageTester:
    """Comprehensive testing for a single image"""
    
    def __init__(self, image_path: str):
        self.image_path = Path(image_path)
        self.ocr_processor = SimpleOCRProcessor(lang="eng")
        self.template_manager = SimpleTemplateManager()
        self.results = {}
    
    def analyze_image_quality(self) -> dict:
        """Analyze basic image quality metrics"""
        print("🔍 ANALYZING IMAGE QUALITY")
        print("-" * 30)
        
        if not self.image_path.exists():
            return {'error': f'Image not found: {self.image_path}'}
        
        # Load image
        img = cv2.imread(str(self.image_path))
        if img is None:
            return {'error': f'Failed to load image: {self.image_path}'}
        
        # Basic metrics
        height, width = img.shape[:2]
        file_size = self.image_path.stat().st_size
        
        # Image quality analysis
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Calculate sharpness (Laplacian variance)
        sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Calculate brightness
        brightness = np.mean(gray)
        
        # Calculate contrast (standard deviation)
        contrast = np.std(gray)
        
        # Detect skew angle
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)
        
        skew_angles = []
        if lines is not None:
            for line in lines[:10]:  # Check first 10 lines
                rho, theta = line[0]  # Unpack the line parameters correctly
                angle = (theta * 180/np.pi) - 90
                if -30 < angle < 30:  # Only consider reasonable angles
                    skew_angles.append(angle)
        
        avg_skew = np.mean(skew_angles) if skew_angles else 0
        
        quality_metrics = {
            'dimensions': f"{width}x{height}",
            'file_size_kb': round(file_size / 1024, 2),
            'sharpness': round(sharpness, 2),
            'brightness': round(brightness, 2),
            'contrast': round(contrast, 2),
            'estimated_skew': round(avg_skew, 2)
        }
        
        # Quality assessment
        quality_issues = []
        if sharpness < 100:
            quality_issues.append("Low sharpness (blurry image)")
        if brightness < 80:
            quality_issues.append("Image too dark")
        elif brightness > 200:
            quality_issues.append("Image too bright")
        if contrast < 30:
            quality_issues.append("Low contrast")
        if abs(avg_skew) > 2:
            quality_issues.append(f"Significant skew ({avg_skew:.1f}°)")
        if width < 800 or height < 600:
            quality_issues.append("Low resolution")
        
        quality_metrics['issues'] = quality_issues
        quality_metrics['quality_score'] = max(0, 100 - len(quality_issues) * 15)
        
        # Print results
        print(f"📐 Dimensions: {quality_metrics['dimensions']}")
        print(f"📦 File Size: {quality_metrics['file_size_kb']} KB")
        print(f"🔎 Sharpness: {quality_metrics['sharpness']}")
        print(f"💡 Brightness: {quality_metrics['brightness']}")
        print(f"🎨 Contrast: {quality_metrics['contrast']}")
        print(f"📐 Skew: {quality_metrics['estimated_skew']}°")
        print(f"⭐ Quality Score: {quality_metrics['quality_score']}/100")
        
        if quality_issues:
            print(f"⚠️  Quality Issues:")
            for issue in quality_issues:
                print(f"   - {issue}")
        else:
            print(f"✅ No quality issues detected")
        
        return quality_metrics
    
    def test_ocr_performance(self) -> dict:
        """Test OCR performance with different configurations"""
        print(f"\n🔤 TESTING OCR PERFORMANCE")
        print("-" * 30)
        
        results = {}
        
        # Test without preprocessing
        start_time = time.time()
        result_raw = self.ocr_processor.process_image(str(self.image_path), use_preprocessing=False)
        raw_time = time.time() - start_time
        
        # Test with preprocessing
        start_time = time.time()
        result_processed = self.ocr_processor.process_image(str(self.image_path), use_preprocessing=True)
        processed_time = time.time() - start_time
        
        results = {
            'raw_ocr': {
                'confidence': result_raw.get('confidence', 0),
                'text_length': len(result_raw.get('text', '')),
                'psm': result_raw.get('psm', 'N/A'),
                'processing_time': round(raw_time, 3),
                'text': result_raw.get('text', '')
            },
            'processed_ocr': {
                'confidence': result_processed.get('confidence', 0),
                'text_length': len(result_processed.get('text', '')),
                'psm': result_processed.get('psm', 'N/A'),
                'processing_time': round(processed_time, 3),
                'text': result_processed.get('text', '')
            }
        }
        
        # Compare results
        print(f"Raw OCR:")
        print(f"  ⚡ Confidence: {results['raw_ocr']['confidence']:.1f}%")
        print(f"  📏 Text Length: {results['raw_ocr']['text_length']} chars")
        print(f"  🔧 PSM: {results['raw_ocr']['psm']}")
        print(f"  ⏱️  Time: {results['raw_ocr']['processing_time']}s")
        
        print(f"\\nPreprocessed OCR:")
        print(f"  ⚡ Confidence: {results['processed_ocr']['confidence']:.1f}%")
        print(f"  📏 Text Length: {results['processed_ocr']['text_length']} chars")
        print(f"  🔧 PSM: {results['processed_ocr']['psm']}")
        print(f"  ⏱️  Time: {results['processed_ocr']['processing_time']}s")
        
        # Determine winner
        winner = "processed" if results['processed_ocr']['confidence'] > results['raw_ocr']['confidence'] else "raw"
        improvement = abs(results['processed_ocr']['confidence'] - results['raw_ocr']['confidence'])
        
        print(f"\\n🏆 Winner: {winner.title()} OCR (+{improvement:.1f}% confidence)")
        
        return results
    
    def test_field_extraction(self, ocr_text: str) -> dict:
        """Test field extraction capabilities"""
        print(f"\\n📊 TESTING FIELD EXTRACTION")
        print("-" * 30)
        
        # Extract fields using template manager
        extracted_fields = self.template_manager.extract_fields(ocr_text)
        
        # Key fields we expect to find
        expected_fields = [
            'invoice_number', 'date', 'seller_name', 'seller_tax_id', 
            'seller_iban', 'client_name', 'client_tax_id', 'net_total',
            'vat_total', 'gross_total'
        ]
        
        extraction_results = {
            'extracted_count': len(extracted_fields),
            'expected_count': len(expected_fields),
            'extraction_rate': (len(extracted_fields) / len(expected_fields)) * 100,
            'fields': extracted_fields
        }
        
        print(f"📋 Fields extracted: {extraction_results['extracted_count']}/{extraction_results['expected_count']}")
        print(f"📈 Extraction rate: {extraction_results['extraction_rate']:.1f}%")
        
        print(f"\\n✅ Successfully extracted:")
        for field, value in extracted_fields.items():
            print(f"   {field}: {value}")
        
        missing_fields = [f for f in expected_fields if f not in extracted_fields]
        if missing_fields:
            print(f"\\n❌ Missing fields:")
            for field in missing_fields:
                print(f"   {field}")
        
        return extraction_results
    
    def detect_potential_issues(self, ocr_results: dict, extraction_results: dict) -> dict:
        """Detect potential issues and provide recommendations"""
        print(f"\\n🩺 FAULT DETECTION & RECOMMENDATIONS")
        print("-" * 30)
        
        issues = []
        recommendations = []
        
        # Check OCR confidence
        best_conf = max(ocr_results['raw_ocr']['confidence'], ocr_results['processed_ocr']['confidence'])
        if best_conf < 50:
            issues.append("Very low OCR confidence")
            recommendations.append("Consider image enhancement or manual verification")
        elif best_conf < 70:
            issues.append("Low OCR confidence")
            recommendations.append("Review extracted text for accuracy")
        
        # Check text length
        best_length = max(ocr_results['raw_ocr']['text_length'], ocr_results['processed_ocr']['text_length'])
        if best_length < 100:
            issues.append("Very short extracted text")
            recommendations.append("Check if image contains readable text")
        
        # Check field extraction rate
        if extraction_results['extraction_rate'] < 30:
            issues.append("Poor field extraction")
            recommendations.append("Review template patterns or image quality")
        elif extraction_results['extraction_rate'] < 60:
            issues.append("Moderate field extraction issues")
            recommendations.append("Some manual verification may be needed")
        
        # Check for common OCR errors
        best_text = ocr_results['processed_ocr']['text'] if ocr_results['processed_ocr']['confidence'] > ocr_results['raw_ocr']['confidence'] else ocr_results['raw_ocr']['text']
        
        if len(re.findall(r'[0-9]', best_text)) < 5:
            issues.append("Few numbers detected")
            recommendations.append("Invoice should contain numeric data")
        
        if len(re.findall(r'[A-Za-z]{3,}', best_text)) < 10:
            issues.append("Few words detected")
            recommendations.append("Check for text readability issues")
        
        fault_analysis = {
            'issues_found': len(issues),
            'issues': issues,
            'recommendations': recommendations,
            'overall_health': "Good" if len(issues) == 0 else "Fair" if len(issues) <= 2 else "Poor"
        }
        
        print(f"🎯 Overall Health: {fault_analysis['overall_health']}")
        print(f"⚠️  Issues Found: {fault_analysis['issues_found']}")
        
        if issues:
            print(f"\\n❌ Issues:")
            for issue in issues:
                print(f"   - {issue}")
            
            print(f"\\n💡 Recommendations:")
            for rec in recommendations:
                print(f"   - {rec}")
        else:
            print(f"\\n✅ No issues detected - image processing successful!")
        
        return fault_analysis
    
    def run_comprehensive_test(self) -> dict:
        """Run all tests and generate comprehensive report"""
        print(f"🖼️  COMPREHENSIVE IMAGE TEST")
        print(f"Image: {self.image_path}")
        print("=" * 60)
        
        # Run all analysis components
        quality_analysis = self.analyze_image_quality()
        
        if 'error' in quality_analysis:
            return quality_analysis
        
        ocr_results = self.test_ocr_performance()
        
        # Use best OCR result for field extraction
        best_text = ocr_results['processed_ocr']['text'] if ocr_results['processed_ocr']['confidence'] > ocr_results['raw_ocr']['confidence'] else ocr_results['raw_ocr']['text']
        
        extraction_results = self.test_field_extraction(best_text)
        fault_analysis = self.detect_potential_issues(ocr_results, extraction_results)
        
        # Generate final report
        final_report = {
            'image_path': str(self.image_path),
            'quality_analysis': quality_analysis,
            'ocr_results': ocr_results,
            'extraction_results': extraction_results,
            'fault_analysis': fault_analysis,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # Summary
        print(f"\\n📋 FINAL SUMMARY")
        print("=" * 30)
        print(f"Image Quality: {quality_analysis['quality_score']}/100")
        print(f"Best OCR Confidence: {max(ocr_results['raw_ocr']['confidence'], ocr_results['processed_ocr']['confidence']):.1f}%")
        print(f"Field Extraction: {extraction_results['extraction_rate']:.1f}%")
        print(f"Overall Health: {fault_analysis['overall_health']}")
        
        return final_report


def main():
    parser = argparse.ArgumentParser(description='Test single image for OCR quality and issues')
    parser.add_argument('image_path', help='Path to image file to test')
    
    args = parser.parse_args()
    
    tester = SingleImageTester(args.image_path)
    result = tester.run_comprehensive_test()
    
    if 'error' in result:
        print(f"❌ Test failed: {result['error']}")
        return False
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

#!/usr/bin/env python3
"""
Comprehensive Fault Detection System
====================================

Analyzes the entire pipeline for common issues and provides detailed diagnostics.
Scans available images and identifies systematic problems.
"""

import sys
from pathlib import Path
import cv2
import numpy as np
import time
import statistics

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from invoice_processor.core.ocr_processor import SimpleOCRProcessor
from invoice_processor.core.template_manager import SimpleTemplateManager


class FaultDetectionSystem:
    """Comprehensive fault detection and diagnostic system"""
    
    def __init__(self):
        self.ocr_processor = SimpleOCRProcessor(lang="eng")
        self.template_manager = SimpleTemplateManager()
        self.results = {}
    
    def scan_available_images(self) -> list:
        """Scan for available test images"""
        print("🔍 SCANNING FOR TEST IMAGES")
        print("-" * 30)
        
        image_directories = [
            project_root / "incoming",
            project_root / "CAT_IM",
            project_root / "archive" / "batch_1",
            project_root / "archive" / "batch_2",
            project_root / "archive" / "batch_3"
        ]
        
        image_extensions = ['.jpg', '.jpeg', '.png', '.tiff', '.bmp']
        found_images = []
        
        for directory in image_directories:
            if directory.exists():
                for ext in image_extensions:
                    images = list(directory.glob(f"*{ext}"))
                    images.extend(list(directory.glob(f"*{ext.upper()}")))
                    found_images.extend(images)
        
        print(f"📁 Found {len(found_images)} images across directories")
        
        # Show breakdown by directory
        for directory in image_directories:
            if directory.exists():
                dir_images = [img for img in found_images if str(directory) in str(img)]
                if dir_images:
                    print(f"   {directory.name}: {len(dir_images)} images")
        
        return found_images[:10]  # Limit to first 10 for testing
    
    def analyze_batch_quality(self, images: list) -> dict:
        """Analyze quality patterns across multiple images"""
        print(f"\\n📊 BATCH QUALITY ANALYSIS")
        print("-" * 30)
        
        quality_metrics = {
            'total_images': len(images),
            'processed_successfully': 0,
            'failed_to_load': 0,
            'quality_scores': [],
            'sharpness_scores': [],
            'brightness_scores': [],
            'contrast_scores': [],
            'file_sizes': [],
            'dimensions': []
        }
        
        for i, img_path in enumerate(images):
            print(f"\\r   Processing {i+1}/{len(images)}: {img_path.name}", end="")
            
            try:
                img = cv2.imread(str(img_path))
                if img is None:
                    quality_metrics['failed_to_load'] += 1
                    continue
                
                height, width = img.shape[:2]
                file_size = img_path.stat().st_size
                
                # Quality calculations
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
                brightness = np.mean(gray)
                contrast = np.std(gray)
                
                # Store metrics
                quality_metrics['processed_successfully'] += 1
                quality_metrics['sharpness_scores'].append(sharpness)
                quality_metrics['brightness_scores'].append(brightness)
                quality_metrics['contrast_scores'].append(contrast)
                quality_metrics['file_sizes'].append(file_size)
                quality_metrics['dimensions'].append((width, height))
                
                # Calculate quality score
                quality_score = 100
                if sharpness < 100: quality_score -= 20
                if brightness < 80 or brightness > 200: quality_score -= 15
                if contrast < 30: quality_score -= 15
                if width < 800 or height < 600: quality_score -= 10
                
                quality_metrics['quality_scores'].append(max(0, quality_score))
                
            except Exception as e:
                quality_metrics['failed_to_load'] += 1
        
        print()  # New line after progress
        
        # Calculate statistics
        if quality_metrics['quality_scores']:
            avg_quality = statistics.mean(quality_metrics['quality_scores'])
            avg_sharpness = statistics.mean(quality_metrics['sharpness_scores'])
            avg_brightness = statistics.mean(quality_metrics['brightness_scores'])
            avg_contrast = statistics.mean(quality_metrics['contrast_scores'])
            avg_file_size = statistics.mean(quality_metrics['file_sizes']) / 1024  # KB
            
            print(f"\\n📈 Quality Statistics:")
            print(f"   Successfully processed: {quality_metrics['processed_successfully']}/{quality_metrics['total_images']}")
            print(f"   Average quality score: {avg_quality:.1f}/100")
            print(f"   Average sharpness: {avg_sharpness:.1f}")
            print(f"   Average brightness: {avg_brightness:.1f}")
            print(f"   Average contrast: {avg_contrast:.1f}")
            print(f"   Average file size: {avg_file_size:.1f} KB")
            
            # Identify patterns
            low_quality_count = len([s for s in quality_metrics['quality_scores'] if s < 60])
            if low_quality_count > 0:
                print(f"\\n⚠️  {low_quality_count} images have quality issues")
            
            quality_metrics['statistics'] = {
                'avg_quality': avg_quality,
                'avg_sharpness': avg_sharpness,
                'avg_brightness': avg_brightness,
                'avg_contrast': avg_contrast,
                'avg_file_size_kb': avg_file_size,
                'low_quality_count': low_quality_count
            }
        
        return quality_metrics
    
    def test_ocr_consistency(self, images: list) -> dict:
        """Test OCR consistency across multiple images"""
        print(f"\\n🔤 OCR CONSISTENCY ANALYSIS")
        print("-" * 30)
        
        ocr_metrics = {
            'total_tested': 0,
            'confidence_scores': [],
            'text_lengths': [],
            'processing_times': [],
            'psm_usage': {},
            'failed_extractions': 0
        }
        
        for i, img_path in enumerate(images[:5]):  # Test first 5 images
            print(f"\\r   Testing OCR {i+1}/5: {img_path.name}", end="")
            
            try:
                start_time = time.time()
                result = self.ocr_processor.process_image(str(img_path), use_preprocessing=True)
                processing_time = time.time() - start_time
                
                if 'error' not in result:
                    confidence = result.get('confidence', 0)
                    text_length = len(result.get('text', ''))
                    psm = result.get('psm', 'unknown')
                    
                    ocr_metrics['confidence_scores'].append(confidence)
                    ocr_metrics['text_lengths'].append(text_length)
                    ocr_metrics['processing_times'].append(processing_time)
                    
                    # Track PSM usage
                    if psm in ocr_metrics['psm_usage']:
                        ocr_metrics['psm_usage'][psm] += 1
                    else:
                        ocr_metrics['psm_usage'][psm] = 1
                    
                    ocr_metrics['total_tested'] += 1
                else:
                    ocr_metrics['failed_extractions'] += 1
                    
            except Exception as e:
                ocr_metrics['failed_extractions'] += 1
        
        print()  # New line
        
        if ocr_metrics['confidence_scores']:
            avg_confidence = statistics.mean(ocr_metrics['confidence_scores'])
            avg_text_length = statistics.mean(ocr_metrics['text_lengths'])
            avg_processing_time = statistics.mean(ocr_metrics['processing_times'])
            
            print(f"\\n📊 OCR Statistics:")
            print(f"   Successfully processed: {ocr_metrics['total_tested']}/5")
            print(f"   Average confidence: {avg_confidence:.1f}%")
            print(f"   Average text length: {avg_text_length:.0f} chars")
            print(f"   Average processing time: {avg_processing_time:.2f}s")
            
            print(f"\\n🔧 PSM Usage:")
            for psm, count in ocr_metrics['psm_usage'].items():
                print(f"   PSM {psm}: {count} times")
            
            # Consistency analysis
            conf_std = statistics.stdev(ocr_metrics['confidence_scores']) if len(ocr_metrics['confidence_scores']) > 1 else 0
            if conf_std > 20:
                print(f"\\n⚠️  High confidence variation (σ={conf_std:.1f}) - inconsistent OCR quality")
            
            ocr_metrics['statistics'] = {
                'avg_confidence': avg_confidence,
                'avg_text_length': avg_text_length,
                'avg_processing_time': avg_processing_time,
                'confidence_std': conf_std
            }
        
        return ocr_metrics
    
    def test_field_extraction_patterns(self, images: list) -> dict:
        """Test field extraction patterns and success rates"""
        print(f"\\n📋 FIELD EXTRACTION ANALYSIS")
        print("-" * 30)
        
        extraction_metrics = {
            'total_tested': 0,
            'field_success_rates': {},
            'total_fields_extracted': [],
            'extraction_rates': []
        }
        
        expected_fields = [
            'invoice_number', 'date', 'seller_name', 'seller_tax_id',
            'seller_iban', 'client_name', 'client_tax_id', 'net_total',
            'vat_total', 'gross_total'
        ]
        
        for field in expected_fields:
            extraction_metrics['field_success_rates'][field] = 0
        
        for i, img_path in enumerate(images[:5]):  # Test first 5 images
            print(f"\\r   Testing extraction {i+1}/5: {img_path.name}", end="")
            
            try:
                # Get OCR text
                result = self.ocr_processor.process_image(str(img_path), use_preprocessing=True)
                
                if 'error' not in result:
                    ocr_text = result.get('text', '')
                    
                    # Extract fields
                    extracted_fields = self.template_manager.extract_fields(ocr_text)
                    
                    # Track success rates
                    for field in expected_fields:
                        if field in extracted_fields and extracted_fields[field]:
                            extraction_metrics['field_success_rates'][field] += 1
                    
                    extraction_rate = (len(extracted_fields) / len(expected_fields)) * 100
                    extraction_metrics['extraction_rates'].append(extraction_rate)
                    extraction_metrics['total_fields_extracted'].append(len(extracted_fields))
                    extraction_metrics['total_tested'] += 1
                
            except Exception as e:
                pass
        
        print()  # New line
        
        if extraction_metrics['total_tested'] > 0:
            print(f"\\n📈 Extraction Statistics:")
            print(f"   Images tested: {extraction_metrics['total_tested']}")
            
            # Calculate success rates
            print(f"\\n🎯 Field Success Rates:")
            for field, successes in extraction_metrics['field_success_rates'].items():
                rate = (successes / extraction_metrics['total_tested']) * 100
                status = "✅" if rate >= 60 else "⚠️ " if rate >= 30 else "❌"
                print(f"   {status} {field}: {rate:.0f}% ({successes}/{extraction_metrics['total_tested']})")
            
            if extraction_metrics['extraction_rates']:
                avg_extraction_rate = statistics.mean(extraction_metrics['extraction_rates'])
                print(f"\\n📊 Average extraction rate: {avg_extraction_rate:.1f}%")
                
                extraction_metrics['statistics'] = {
                    'avg_extraction_rate': avg_extraction_rate,
                    'field_success_rates': {k: (v/extraction_metrics['total_tested'])*100 
                                          for k, v in extraction_metrics['field_success_rates'].items()}
                }
        
        return extraction_metrics
    
    def generate_fault_report(self, quality_data: dict, ocr_data: dict, extraction_data: dict) -> dict:
        """Generate comprehensive fault detection report"""
        print(f"\\n🩺 COMPREHENSIVE FAULT ANALYSIS")
        print("=" * 50)
        
        faults = []
        recommendations = []
        
        # Analyze quality issues
        if 'statistics' in quality_data:
            stats = quality_data['statistics']
            
            if stats['avg_quality'] < 60:
                faults.append("Low overall image quality")
                recommendations.append("Consider image enhancement preprocessing")
            
            if stats['low_quality_count'] > quality_data['total_images'] * 0.3:
                faults.append("Many images have quality issues")
                recommendations.append("Review image acquisition process")
            
            if stats['avg_sharpness'] < 100:
                faults.append("Images tend to be blurry")
                recommendations.append("Check camera focus or scan resolution")
            
            if stats['avg_brightness'] < 80:
                faults.append("Images are too dark")
                recommendations.append("Improve lighting conditions")
            elif stats['avg_brightness'] > 200:
                faults.append("Images are overexposed")
                recommendations.append("Reduce lighting or adjust exposure")
        
        # Analyze OCR issues
        if 'statistics' in ocr_data:
            stats = ocr_data['statistics']
            
            if stats['avg_confidence'] < 60:
                faults.append("Low OCR confidence across images")
                recommendations.append("Improve image preprocessing pipeline")
            
            if stats['confidence_std'] > 20:
                faults.append("Inconsistent OCR performance")
                recommendations.append("Standardize image quality or preprocessing")
            
            if stats['avg_text_length'] < 200:
                faults.append("OCR extracting very little text")
                recommendations.append("Check if images contain readable text")
        
        # Analyze extraction issues
        if 'statistics' in extraction_data:
            stats = extraction_data['statistics']
            
            if stats['avg_extraction_rate'] < 40:
                faults.append("Poor field extraction rates")
                recommendations.append("Review template patterns or add more patterns")
            
            # Check specific field issues
            low_success_fields = [field for field, rate in stats['field_success_rates'].items() if rate < 30]
            if low_success_fields:
                faults.append(f"Consistently failing to extract: {', '.join(low_success_fields)}")
                recommendations.append("Review regex patterns for these specific fields")
        
        # Overall health assessment
        fault_severity = len(faults)
        if fault_severity == 0:
            health_status = "Excellent"
            health_color = "🟢"
        elif fault_severity <= 2:
            health_status = "Good"
            health_color = "🟡"
        elif fault_severity <= 4:
            health_status = "Fair"
            health_color = "🟠"
        else:
            health_status = "Poor"
            health_color = "🔴"
        
        fault_report = {
            'health_status': health_status,
            'fault_count': fault_severity,
            'faults': faults,
            'recommendations': recommendations,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # Print report
        print(f"{health_color} Overall System Health: {health_status}")
        print(f"🔍 Faults Detected: {fault_severity}")
        
        if faults:
            print(f"\\n❌ Issues Found:")
            for i, fault in enumerate(faults, 1):
                print(f"   {i}. {fault}")
            
            print(f"\\n💡 Recommendations:")
            for i, rec in enumerate(recommendations, 1):
                print(f"   {i}. {rec}")
        else:
            print(f"\\n✅ No systemic issues detected!")
            print(f"   Pipeline is performing well across test images.")
        
        return fault_report
    
    def run_comprehensive_analysis(self) -> dict:
        """Run complete fault detection analysis"""
        print("🩺 COMPREHENSIVE FAULT DETECTION SYSTEM")
        print("=" * 60)
        
        # Scan for images
        available_images = self.scan_available_images()
        
        if len(available_images) == 0:
            return {'error': 'No test images found'}
        
        # Run all analyses
        quality_analysis = self.analyze_batch_quality(available_images)
        ocr_analysis = self.test_ocr_consistency(available_images)
        extraction_analysis = self.test_field_extraction_patterns(available_images)
        
        # Generate fault report
        fault_report = self.generate_fault_report(quality_analysis, ocr_analysis, extraction_analysis)
        
        return {
            'quality_analysis': quality_analysis,
            'ocr_analysis': ocr_analysis,
            'extraction_analysis': extraction_analysis,
            'fault_report': fault_report,
            'images_analyzed': len(available_images)
        }


def main():
    """Run comprehensive fault detection"""
    detector = FaultDetectionSystem()
    results = detector.run_comprehensive_analysis()
    
    if 'error' in results:
        print(f"❌ Analysis failed: {results['error']}")
        return False
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

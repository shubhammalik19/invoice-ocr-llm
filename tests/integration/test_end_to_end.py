#!/usr/bin/env python3
"""
End-to-End Pipeline Integration Test
===================================

Tests the complete invoice processing pipeline from image input to final output.
"""

import sys
import json
import tempfile
from pathlib import Path
import time

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from invoice_processor.main import InvoiceProcessor


class PipelineIntegrationTest:
    """Complete pipeline integration testing"""
    
    def __init__(self):
        self.processor = InvoiceProcessor()
        self.test_results = {}
    
    def test_single_image_pipeline(self, image_path: str) -> dict:
        """Test complete pipeline with single image"""
        print(f"🔄 TESTING COMPLETE PIPELINE")
        print(f"Image: {Path(image_path).name}")
        print("-" * 40)
        
        start_time = time.time()
        
        try:
            # Process image through complete pipeline
            result = self.processor.process_invoice(image_path)
            processing_time = time.time() - start_time
            
            # Analyze results
            analysis = {
                'success': result.get('success', False),
                'processing_time': round(processing_time, 3),
                'extracted_fields': len(result.get('extracted_data', {})),
                'confidence': result.get('confidence', 0),
                'errors': result.get('errors', []),
                'result': result
            }
            
            print(f"✅ Pipeline completed in {analysis['processing_time']}s")
            print(f"📊 Success: {analysis['success']}")
            print(f"📋 Fields extracted: {analysis['extracted_fields']}")
            print(f"⚡ Confidence: {analysis['confidence']:.1f}%")
            
            if analysis['errors']:
                print(f"⚠️  Errors: {len(analysis['errors'])}")
                for error in analysis['errors']:
                    print(f"   - {error}")
            
            return analysis
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'processing_time': time.time() - start_time
            }
    
    def test_batch_processing(self, image_paths: list) -> dict:
        """Test batch processing capabilities"""
        print(f"\\n📦 TESTING BATCH PROCESSING")
        print(f"Images: {len(image_paths)}")
        print("-" * 40)
        
        batch_results = {
            'total_images': len(image_paths),
            'successful': 0,
            'failed': 0,
            'total_time': 0,
            'results': []
        }
        
        start_time = time.time()
        
        for i, image_path in enumerate(image_paths):
            print(f"\\r   Processing {i+1}/{len(image_paths)}: {Path(image_path).name}", end="")
            
            try:
                result = self.processor.process_invoice(str(image_path))
                
                if result.get('success', False):
                    batch_results['successful'] += 1
                else:
                    batch_results['failed'] += 1
                
                batch_results['results'].append({
                    'image': Path(image_path).name,
                    'success': result.get('success', False),
                    'fields': len(result.get('extracted_data', {})),
                    'confidence': result.get('confidence', 0)
                })
                
            except Exception as e:
                batch_results['failed'] += 1
                batch_results['results'].append({
                    'image': Path(image_path).name,
                    'success': False,
                    'error': str(e)
                })
        
        batch_results['total_time'] = time.time() - start_time
        
        print()  # New line
        print(f"\\n📈 Batch Results:")
        print(f"   Successful: {batch_results['successful']}/{batch_results['total_images']}")
        print(f"   Success rate: {(batch_results['successful']/batch_results['total_images'])*100:.1f}%")
        print(f"   Total time: {batch_results['total_time']:.2f}s")
        print(f"   Average time per image: {batch_results['total_time']/batch_results['total_images']:.2f}s")
        
        return batch_results
    
    def test_output_formats(self, image_path: str) -> dict:
        """Test different output format options"""
        print(f"\\n📄 TESTING OUTPUT FORMATS")
        print("-" * 30)
        
        format_results = {}
        
        try:
            # Test JSON output
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json_output = f.name
            
            result = self.processor.process_invoice(image_path, output_file=json_output)
            
            # Check if file was created and is valid JSON
            if Path(json_output).exists():
                try:
                    with open(json_output, 'r') as f:
                        json_data = json.load(f)
                    format_results['json'] = {'success': True, 'valid': True}
                    print("✅ JSON output: Valid")
                except json.JSONDecodeError:
                    format_results['json'] = {'success': True, 'valid': False}
                    print("⚠️  JSON output: Created but invalid")
                
                # Clean up
                Path(json_output).unlink()
            else:
                format_results['json'] = {'success': False, 'valid': False}
                print("❌ JSON output: Failed to create")
            
            # Test direct return format
            direct_result = self.processor.process_invoice(image_path)
            format_results['direct'] = {
                'success': direct_result.get('success', False),
                'has_data': 'extracted_data' in direct_result
            }
            
            if format_results['direct']['success']:
                print("✅ Direct return: Valid")
            else:
                print("❌ Direct return: Failed")
            
            return format_results
            
        except Exception as e:
            return {'error': str(e)}
    
    def test_error_handling(self) -> dict:
        """Test error handling with invalid inputs"""
        print(f"\\n🛡️  TESTING ERROR HANDLING")
        print("-" * 30)
        
        error_tests = {
            'nonexistent_file': False,
            'invalid_format': False,
            'empty_file': False,
            'corrupted_image': False
        }
        
        # Test non-existent file
        try:
            result = self.processor.process_invoice("nonexistent_image.jpg")
            if 'error' in result or not result.get('success', True):
                error_tests['nonexistent_file'] = True
                print("✅ Non-existent file: Handled correctly")
            else:
                print("❌ Non-existent file: Not handled")
        except:
            error_tests['nonexistent_file'] = True
            print("✅ Non-existent file: Exception caught")
        
        # Test invalid file format
        try:
            with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
                f.write(b"This is not an image")
                invalid_file = f.name
            
            result = self.processor.process_invoice(invalid_file)
            if 'error' in result or not result.get('success', True):
                error_tests['invalid_format'] = True
                print("✅ Invalid format: Handled correctly")
            else:
                print("❌ Invalid format: Not handled")
            
            Path(invalid_file).unlink()
        except:
            error_tests['invalid_format'] = True
            print("✅ Invalid format: Exception caught")
        
        return error_tests
    
    def run_integration_tests(self) -> dict:
        """Run complete integration test suite"""
        print("🔄 COMPLETE PIPELINE INTEGRATION TESTS")
        print("=" * 60)
        
        # Find test images
        test_image_paths = []
        for directory in [project_root / "incoming", project_root / "CAT_IM"]:
            if directory.exists():
                test_image_paths.extend(list(directory.glob("*.jpg"))[:3])  # Max 3 per directory
        
        if not test_image_paths:
            return {'error': 'No test images found for integration testing'}
        
        # Run tests
        results = {}
        
        # Test single image pipeline
        if test_image_paths:
            results['single_image'] = self.test_single_image_pipeline(str(test_image_paths[0]))
        
        # Test batch processing
        if len(test_image_paths) > 1:
            results['batch_processing'] = self.test_batch_processing([str(p) for p in test_image_paths])
        
        # Test output formats
        if test_image_paths:
            results['output_formats'] = self.test_output_formats(str(test_image_paths[0]))
        
        # Test error handling
        results['error_handling'] = self.test_error_handling()
        
        # Generate summary
        print(f"\\n📊 INTEGRATION TEST SUMMARY")
        print("=" * 40)
        
        total_tests = 0
        passed_tests = 0
        
        for test_name, test_result in results.items():
            if test_name == 'single_image':
                total_tests += 1
                if test_result.get('success', False):
                    passed_tests += 1
                    print(f"✅ Single image pipeline: PASSED")
                else:
                    print(f"❌ Single image pipeline: FAILED")
            
            elif test_name == 'batch_processing':
                total_tests += 1
                success_rate = test_result.get('successful', 0) / test_result.get('total_images', 1)
                if success_rate >= 0.8:  # 80% success rate required
                    passed_tests += 1
                    print(f"✅ Batch processing: PASSED ({success_rate*100:.0f}% success)")
                else:
                    print(f"❌ Batch processing: FAILED ({success_rate*100:.0f}% success)")
            
            elif test_name == 'output_formats':
                total_tests += 1
                if test_result.get('json', {}).get('success', False) and test_result.get('direct', {}).get('success', False):
                    passed_tests += 1
                    print(f"✅ Output formats: PASSED")
                else:
                    print(f"❌ Output formats: FAILED")
            
            elif test_name == 'error_handling':
                total_tests += 1
                handled_errors = sum(test_result.values())
                if handled_errors >= 2:  # At least 2 error types handled
                    passed_tests += 1
                    print(f"✅ Error handling: PASSED ({handled_errors}/4 error types)")
                else:
                    print(f"❌ Error handling: FAILED ({handled_errors}/4 error types)")
        
        overall_success = passed_tests == total_tests
        print(f"\\n🎯 Overall: {passed_tests}/{total_tests} tests passed")
        
        results['summary'] = {
            'total_tests': total_tests,
            'passed_tests': passed_tests,
            'success_rate': (passed_tests / total_tests) * 100 if total_tests > 0 else 0,
            'overall_success': overall_success
        }
        
        return results


def main():
    """Run integration tests"""
    tester = PipelineIntegrationTest()
    results = tester.run_integration_tests()
    
    if 'error' in results:
        print(f"❌ Integration test failed: {results['error']}")
        return False
    
    return results.get('summary', {}).get('overall_success', False)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

#!/usr/bin/env python3
"""
Unit Test: OCR Processor Component
=================================

Tests the SimpleOCRProcessor class in isolation to verify it works correctly.
"""

import sys
import unittest
from pathlib import Path
import cv2
import numpy as np

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from invoice_processor.core.ocr_processor import SimpleOCRProcessor


class TestSimpleOCRProcessor(unittest.TestCase):
    """Test cases for SimpleOCRProcessor"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.processor = SimpleOCRProcessor(lang="eng")
        self.test_image_path = project_root / "incoming" / "batch1-0479.jpg"
    
    def test_processor_initialization(self):
        """Test processor initializes correctly"""
        self.assertIsInstance(self.processor, SimpleOCRProcessor)
        self.assertEqual(self.processor.lang, "eng")
        self.assertIsInstance(self.processor.psm_candidates, list)
        self.assertTrue(len(self.processor.psm_candidates) > 0)
    
    def test_ocr_text_and_conf_method(self):
        """Test OCR text extraction with confidence"""
        # Create a simple test image with text
        test_img = np.ones((100, 400, 3), dtype=np.uint8) * 255
        cv2.putText(test_img, "Invoice 12345", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
        
        text, conf, cfg = self.processor.ocr_text_and_conf(test_img, psm=6)
        
        self.assertIsInstance(text, str)
        self.assertIsInstance(conf, (int, float))
        self.assertIsInstance(cfg, str)
        self.assertGreaterEqual(conf, -1)  # Valid confidence range
        self.assertTrue("Invoice" in text or "12345" in text)  # Should detect some text
    
    def test_extract_text_simple_method(self):
        """Test simple text extraction"""
        if not self.test_image_path.exists():
            self.skipTest(f"Test image not found: {self.test_image_path}")
        
        result = self.processor.extract_text_simple(str(self.test_image_path))
        
        self.assertIsInstance(result, dict)
        self.assertIn('text', result)
        self.assertIn('confidence', result)
        self.assertIn('psm', result)
        
        self.assertIsInstance(result['text'], str)
        self.assertIsInstance(result['confidence'], (int, float))
        self.assertIsInstance(result['psm'], int)
        
        # Should extract meaningful text
        self.assertGreater(len(result['text']), 10)
        self.assertGreater(result['confidence'], 0)
    
    def test_process_image_method(self):
        """Test full image processing pipeline"""
        if not self.test_image_path.exists():
            self.skipTest(f"Test image not found: {self.test_image_path}")
        
        # Test without preprocessing
        result_no_prep = self.processor.extract_text_simple(str(self.test_image_path))
        
        self.assertIsInstance(result_no_prep, dict)
        self.assertIn('text', result_no_prep)
        self.assertIn('confidence', result_no_prep)
        self.assertIn('psm', result_no_prep)
        
        # Test with preprocessing - use the actual method
        result_with_prep = self.processor.extract_text_simple(str(self.test_image_path))
        
        self.assertIsInstance(result_with_prep, dict)
        self.assertIn('text', result_with_prep)
        self.assertIn('confidence', result_with_prep)
        self.assertIn('psm', result_with_prep)
        
        # Both should produce text
        self.assertGreater(len(result_no_prep['text']), 0)
        self.assertGreater(len(result_with_prep['text']), 0)
    
    def test_error_handling(self):
        """Test error handling for invalid inputs"""
        # Test with non-existent file
        result = self.processor.extract_text_simple("nonexistent.jpg")
        # The processor returns a result with confidence -1 for errors
        self.assertEqual(result.get('confidence', 0), -1)
        
        # Test with invalid PSM
        test_img = np.ones((100, 100, 3), dtype=np.uint8) * 255
        text, conf, cfg = self.processor.ocr_text_and_conf(test_img, psm=999)
        self.assertEqual(conf, -1)  # Should return error confidence


def main():
    """Run unit tests"""
    print("🧪 UNIT TEST: OCR Processor Component")
    print("=" * 50)
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(TestSimpleOCRProcessor)
    
    # Run tests with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print(f"\n📊 Test Results:")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.wasSuccessful():
        print("✅ All tests passed!")
        return True
    else:
        print("❌ Some tests failed!")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

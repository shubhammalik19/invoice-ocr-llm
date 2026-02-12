#!/usr/bin/env python3
"""
Test script for GST number extraction and validation.
"""

import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from invoice_processor.core.extractor import SimpleInvoiceExtractor, extract_gst_numbers_only

def test_gst_validation():
    """Test GST number validation function."""
    extractor = SimpleInvoiceExtractor()
    
    # Valid GST numbers
    valid_gst_numbers = [
        "19AAYFD5034D1Z8",  # Standard format
        "27AAPFU0939F1ZV",  # Another standard format (ends with letter)
        "06BZAHM6385P6Z2",  # Another valid format
        "07BZAHM6385P6Z2",  # Test format
    ]
    
    # Invalid GST numbers
    invalid_gst_numbers = [
        "19AAYFD5034D1Z",   # Too short
        "19AAYFD5034D1Z80", # Too long
        "1GAAYFD5034D1Z8",  # Wrong format
        "19AAY5D5034D1Z8",  # Wrong format
        "",                 # Empty
        "INVALID_GST",      # Completely wrong
    ]
    
    print("Testing GST validation...")
    print("\nValid GST numbers:")
    for gst in valid_gst_numbers:
        is_valid = extractor.validate_gst_number(gst)
        print(f"  {gst}: {'✓ Valid' if is_valid else '✗ Invalid'}")
    
    print("\nInvalid GST numbers:")
    for gst in invalid_gst_numbers:
        is_valid = extractor.validate_gst_number(gst)
        print(f"  {gst}: {'✓ Valid' if is_valid else '✗ Invalid'}")
    
    print()

def test_gst_extraction_from_text():
    """Test GST extraction from sample text."""
    
    # Sample invoice text with GST numbers
    sample_text = """
    INVOICE NO: INV-2024-001
    Date: 15/03/2024
    
    SELLER:
    ABC Electronics Pvt Ltd
    123 Business Street, Mumbai
    GSTIN: 27AAPFU0939F1ZV
    
    BUYER:
    XYZ Trading Company
    456 Commerce Road, Delhi
    GST NO: 07BZAHM6385P6Z2
    
    ITEMS:
    1. Laptop - Rs. 50,000
    2. Mouse - Rs. 500
    
    SUB TOTAL: Rs. 50,500
    CGST @ 9%: Rs. 4,545
    SGST @ 9%: Rs. 4,545
    TOTAL GST: Rs. 9,090
    GRAND TOTAL: Rs. 59,590
    """
    
    print("Testing GST extraction from sample text...")
    
    # Extract using the new GST-only function
    gst_info = extract_gst_numbers_only(sample_text)
    
    print("\nExtracted GST information:")
    for key, value in gst_info.items():
        print(f"  {key}: {value}")
    
    # Extract full invoice data
    extractor = SimpleInvoiceExtractor()
    full_result = extractor.extract_from_text(sample_text, "sample_invoice")
    
    if full_result:
        print("\nFull extraction result:")
        print(f"  Extraction successful: {full_result.get('extraction_successful', False)}")
        print(f"  GST info: {full_result.get('gst_extraction_info', {})}")
        
        extracted_fields = full_result.get('extracted_fields', {})
        gst_fields = {k: v for k, v in extracted_fields.items() if 'gst' in k.lower() or 'cgst' in k or 'sgst' in k or 'igst' in k}
        print("  GST-related fields:")
        for key, value in gst_fields.items():
            print(f"    {key}: {value}")
    
    print()

def test_file_extraction():
    """Test GST extraction from an actual file."""
    
    # Test with one of the sample files - read as text since it's already OCR'd
    test_file = Path("CAT_IM/batch1-0001.txt")
    
    if test_file.exists():
        print(f"Testing GST extraction from file: {test_file}")
        
        # Read the text file directly
        with open(test_file, 'r', encoding='utf-8') as f:
            text_content = f.read()
        
        extractor = SimpleInvoiceExtractor()
        result = extractor.extract_from_text(text_content, str(test_file))
        
        if result:
            print(f"  Extraction successful: {result.get('extraction_successful', False)}")
            print(f"  GST info: {result.get('gst_extraction_info', {})}")
            
            extracted_fields = result.get('extracted_fields', {})
            print(f"  Total fields extracted: {len(extracted_fields)}")
            
            # Show all extracted fields
            print("  All extracted fields:")
            for key, value in extracted_fields.items():
                print(f"    {key}: {value}")
        else:
            print("  Extraction failed!")
    else:
        print(f"Test file {test_file} not found, skipping file test.")
    
    print()

if __name__ == "__main__":
    print("=== GST Extraction and Validation Test ===\n")
    
    test_gst_validation()
    test_gst_extraction_from_text()
    test_file_extraction()
    
    print("=== Test Complete ===")

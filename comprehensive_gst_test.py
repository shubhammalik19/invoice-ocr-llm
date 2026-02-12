#!/usr/bin/env python3
"""
Comprehensive test for the optimized GST extraction functionality.
This script demonstrates the enhanced features for extracting GST numbers
from both seller and client/buyer in Indian invoices.
"""

import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from invoice_processor.core.extractor import SimpleInvoiceExtractor, extract_gst_numbers_only, extract_data_from_text

def test_comprehensive_gst_extraction():
    """Test with a comprehensive Indian invoice example."""
    
    # Sample Indian invoice with comprehensive GST information
    indian_invoice_text = """
    TAX INVOICE
    Invoice No: GST/2024/001
    Date: 15/03/2024
    
    SELLER (Bill From):
    M/s. Tech Solutions Pvt Ltd
    A-123, Industrial Area, Phase-II
    Chandigarh - 160002
    GSTIN: 04AABCT1234C1Z5
    PAN: AABCT1234C
    
    BUYER (Bill To):
    M/s. Digital Services Company
    B-456, Sector 15, Noida
    Uttar Pradesh - 201301
    GSTIN: 09AABCD5678E1F2
    PAN: AABCD5678E
    
    PLACE OF SUPPLY: Uttar Pradesh (09)
    
    ITEMS:
    Sr. Description                    HSN    Qty   Rate      Amount
    1.  Software Development Service   998314  1    100000.00  100000.00
    2.  Technical Support Service     998314  1     25000.00   25000.00
    
    TAXABLE VALUE:                                             125000.00
    
    GST DETAILS:
    CGST @ 9%:                                                  11250.00
    SGST @ 9%:                                                  11250.00
    Total GST:                                                  22500.00
    
    GRAND TOTAL:                                               147500.00
    
    Amount in Words: One Lakh Forty Seven Thousand Five Hundred Rupees Only
    
    Terms & Conditions:
    - Payment within 30 days
    - Subject to Chandigarh jurisdiction
    """
    
    print("=== Comprehensive GST Extraction Test ===\n")
    print("Testing with Indian invoice containing comprehensive GST information...\n")
    
    # Test complete extraction
    result = extract_data_from_text(indian_invoice_text, "comprehensive_indian_invoice")
    
    if result:
        print("✓ Extraction successful!")
        print(f"Extraction method: {result.get('extraction_method', 'unknown')}")
        print(f"GST extraction info: {result.get('gst_extraction_info', {})}")
        
        extracted_fields = result.get('extracted_fields', {})
        
        print(f"\nTotal fields extracted: {len(extracted_fields)}")
        print("\n--- BASIC INVOICE INFORMATION ---")
        basic_fields = ['invoice_number', 'invoice_date', 'seller_name', 'buyer_name']
        for field in basic_fields:
            if field in extracted_fields:
                print(f"{field.replace('_', ' ').title()}: {extracted_fields[field]}")
        
        print("\n--- GST NUMBERS ---")
        gst_fields = ['seller_gst', 'buyer_gst', 'seller_gst_valid', 'buyer_gst_valid']
        for field in gst_fields:
            if field in extracted_fields:
                print(f"{field.replace('_', ' ').title()}: {extracted_fields[field]}")
        
        print("\n--- GST TAX DETAILS ---")
        tax_fields = ['cgst_rate', 'cgst_amount', 'sgst_rate', 'sgst_amount', 'total_gst']
        for field in tax_fields:
            if field in extracted_fields:
                print(f"{field.replace('_', ' ').title()}: {extracted_fields[field]}")
        
        print("\n--- OTHER TAX IDS ---")
        other_fields = ['seller_tax_id', 'buyer_tax_id']
        for field in other_fields:
            if field in extracted_fields:
                print(f"{field.replace('_', ' ').title()}: {extracted_fields[field]}")
        
        print("\n--- AMOUNTS ---")
        amount_fields = ['total_amount', 'currency']
        for field in amount_fields:
            if field in extracted_fields:
                print(f"{field.replace('_', ' ').title()}: {extracted_fields[field]}")
        
        print("\n--- ALL EXTRACTED FIELDS ---")
        for key, value in sorted(extracted_fields.items()):
            print(f"{key}: {value}")
    
    else:
        print("✗ Extraction failed!")
    
    print("\n" + "="*50)
    
    # Test GST-only extraction
    print("\n--- GST-ONLY EXTRACTION ---")
    gst_only_result = extract_gst_numbers_only(indian_invoice_text)
    
    if gst_only_result:
        print(f"GST fields found: {len(gst_only_result)}")
        for key, value in sorted(gst_only_result.items()):
            print(f"{key}: {value}")
    else:
        print("No GST information extracted")

def test_edge_cases():
    """Test edge cases for GST extraction."""
    
    print("\n=== Edge Cases Test ===\n")
    
    # Test with malformed GST numbers
    malformed_gst_text = """
    Invoice: 001
    Seller GSTIN: 04AABCT1234C1Z  (too short)
    Buyer GST: 04AABCT1234C1Z555 (too long)
    Invalid GST: INVALID123
    """
    
    print("Testing with malformed GST numbers...")
    result = extract_data_from_text(malformed_gst_text, "malformed_gst_test")
    
    if result:
        extracted_fields = result.get('extracted_fields', {})
        print("GST validation results:")
        for key, value in extracted_fields.items():
            if 'gst' in key.lower():
                print(f"  {key}: {value}")
    
    # Test with no GST numbers
    no_gst_text = """
    Invoice: 002
    Seller: ABC Company
    Buyer: XYZ Company
    Amount: 1000
    """
    
    print("\nTesting with no GST numbers...")
    result = extract_data_from_text(no_gst_text, "no_gst_test")
    
    if result:
        gst_info = result.get('gst_extraction_info', {})
        if gst_info:
            print(f"  GST extraction info: {gst_info}")
        else:
            print("  No GST information found (as expected)")

if __name__ == "__main__":
    test_comprehensive_gst_extraction()
    test_edge_cases()
    print("\n=== All Tests Complete ===")

#!/usr/bin/env python3
"""
Test the improved template manager with validation data fixes.
"""

import sys
import os
import json
import logging
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

from invoice_processor.core.template_manager import SimpleTemplateManager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_problematic_cases():
    """Test the improved template manager on problematic cases from validation."""
    
    # Initialize template manager
    template_manager = SimpleTemplateManager()
    
    # Test cases from validation errors
    test_cases = [
        {
            'file': 'batch1-0005.jpg',
            'ocr_file': 'ocred/batch1-0005.txt',
            'expected_issues': ['Missing seller_name']
        },
        {
            'file': 'batch1-0006.jpg', 
            'ocr_file': 'ocred/batch1-0006.txt',
            'expected_issues': ['Missing seller_name']
        },
        {
            'file': 'batch1-0001.jpg',
            'ocr_file': 'ocred/batch1-0001.txt', 
            'expected_issues': ['Missing addresses', 'Missing items']
        }
    ]
    
    improvements = {
        'seller_names_fixed': 0,
        'addresses_extracted': 0,
        'items_extracted': 0,
        'totals_calculated': 0
    }
    
    for test_case in test_cases:
        logger.info(f"\n{'='*60}")
        logger.info(f"Testing: {test_case['file']}")
        logger.info(f"Expected issues: {test_case['expected_issues']}")
        
        # Read OCR text
        ocr_path = Path(test_case['ocr_file'])
        if not ocr_path.exists():
            logger.warning(f"OCR file not found: {ocr_path}")
            continue
            
        with open(ocr_path, 'r', encoding='utf-8') as f:
            ocr_text = f.read()
        
        logger.info(f"OCR text sample: {ocr_text[:200]}...")
        
        # Extract fields using improved template manager
        extracted_fields = template_manager.extract_fields(ocr_text)
        
        logger.info(f"Extracted {len(extracted_fields)} fields:")
        
        # Check improvements
        for field, value in extracted_fields.items():
            logger.info(f"  {field}: {value}")
            
        # Track improvements
        if 'seller_name' in extracted_fields and extracted_fields['seller_name']:
            improvements['seller_names_fixed'] += 1
            logger.info("✓ Seller name extracted successfully")
        else:
            logger.warning("✗ Seller name still missing")
            
        if 'seller_address' in extracted_fields or 'buyer_address' in extracted_fields:
            improvements['addresses_extracted'] += 1 
            logger.info("✓ Addresses extracted")
        else:
            logger.warning("✗ Addresses still missing")
            
        if 'items' in extracted_fields and extracted_fields['items']:
            improvements['items_extracted'] += 1
            logger.info(f"✓ Items extracted: {len(extracted_fields['items'])} items")
        else:
            logger.warning("✗ Items still missing")
            
        if 'net_total' in extracted_fields or 'gross_total' in extracted_fields:
            improvements['totals_calculated'] += 1
            logger.info("✓ Totals calculated")
        else:
            logger.warning("✗ Totals still missing")
    
    # Summary
    logger.info(f"\n{'='*60}")
    logger.info("IMPROVEMENT SUMMARY:")
    logger.info(f"Seller names fixed: {improvements['seller_names_fixed']}/{len(test_cases)}")
    logger.info(f"Addresses extracted: {improvements['addresses_extracted']}/{len(test_cases)}")
    logger.info(f"Items extracted: {improvements['items_extracted']}/{len(test_cases)}")
    logger.info(f"Totals calculated: {improvements['totals_calculated']}/{len(test_cases)}")
    
    return improvements

def test_specific_ocr_text():
    """Test with specific OCR text that was problematic."""
    
    template_manager = SimpleTemplateManager()
    
    # OCR text from batch1-0005 (missing seller name)
    test_text = """Invoice no: 89969473 Date of issue: 10/29/2016 -- Seller: Client: Johnson-Martin Delcon, Davila and Allen 3836 Moore Ports 355 King Lake Suite 071 North Michacl, MO 01844 South Haleyshire, KY 55765 Tax Id: 972-82-0713 Tax Id: 944-77-3882 IBAN: GB71GBDG68039919194335 -- ITEMS No. Description Qty UM Net price Networth VAT [%] Gross worth 1. W.kKd West Wine 2,00 each 27,00 54,00 10% 59,40 2. Fress Wine 150 Frutt Cider 2,00 each 279,00 558.00 10% 613,80 Acple Crusher Jukce Grape Stainless Maker Grapes New 3. Wine Rack Holder Iron Art 3,00 each 18,75 56.25 10% 61,87 Hangirg Racks Glass Cup Stemware Shelf Mounted 2 Color 4. Rust Proof Three Rows Tool 2,00 each 11,56 23,12 10% 25,43 Wine Glass Holder Sinple Iron Wire Home Hanging Rack 5. VTG 1970s MCM Brown Steel 1,00 each 34,00 34,00 10% 37,40 Tube Wail ar Desk Mounted 12-Wine Rack Bottle Ho'der ---] SUMMARY VAT [%] Net worth VAT Gross worth 10% 725,37 72,54 797,91 Total $ 725,37 $72,354 $ 797,91"""
    
    logger.info("Testing with problematic OCR text (batch1-0005)...")
    logger.info("This case was missing seller_name in the original extraction")
    
    fields = template_manager.extract_fields(test_text)
    
    logger.info(f"\nExtracted fields ({len(fields)} total):")
    for field, value in fields.items():
        logger.info(f"  {field}: {value}")
    
    # Check specific fixes
    fixes_applied = []
    
    if 'seller_name' in fields and fields['seller_name']:
        fixes_applied.append("✓ Seller name extracted")
    else:
        fixes_applied.append("✗ Seller name still missing")
        
    if 'buyer_name' in fields and fields['buyer_name']:
        fixes_applied.append("✓ Buyer name extracted")
    else:
        fixes_applied.append("✗ Buyer name missing")
        
    if 'seller_address' in fields and fields['seller_address']:
        fixes_applied.append("✓ Seller address extracted")
    else:
        fixes_applied.append("✗ Seller address missing")
        
    if 'buyer_address' in fields and fields['buyer_address']:
        fixes_applied.append("✓ Buyer address extracted")
    else:
        fixes_applied.append("✗ Buyer address missing")
        
    if 'items' in fields and fields['items']:
        fixes_applied.append(f"✓ Items extracted ({len(fields['items'])} items)")
    else:
        fixes_applied.append("✗ Items missing")
        
    if 'net_total' in fields and fields['net_total']:
        fixes_applied.append("✓ Net total calculated")
    else:
        fixes_applied.append("✗ Net total missing")
    
    logger.info(f"\nFixes applied:")
    for fix in fixes_applied:
        logger.info(f"  {fix}")
    
    return fields

if __name__ == "__main__":
    logger.info("Testing improved template manager...")
    
    # Test 1: Problematic cases from validation
    logger.info("\n" + "="*80)
    logger.info("TEST 1: Problematic cases from validation data")
    improvements = test_problematic_cases()
    
    # Test 2: Specific OCR text 
    logger.info("\n" + "="*80)
    logger.info("TEST 2: Specific OCR text that was problematic")
    specific_result = test_specific_ocr_text()
    
    logger.info(f"\n" + "="*80)
    logger.info("TESTING COMPLETE")
    logger.info("The template manager has been improved to better handle:")
    logger.info("- Complex seller/client name parsing")
    logger.info("- Address extraction from OCR text")
    logger.info("- Items and totals calculation")
    logger.info("- Missing field recovery")

#!/usr/bin/env python3
"""
Test script for debugging invoice data extraction.
Helps identify when seller/buyer information gets mixed up.
"""

import sys
from pathlib import Path
from invoice_processor.core.extractor import SimpleInvoiceExtractor

def test_single_image(image_path):
    """Test extraction on a single image and display results."""
    extractor = SimpleInvoiceExtractor()
    
    print(f"\n{'='*50}")
    print(f"Testing: {image_path.name}")
    print(f"{'='*50}")
    
    result = extractor.extract_from_file(image_path)
    
    if not result:
        print("❌ Extraction failed!")
        return False
    
    fields = result.get('extracted_fields', {})
    confidence = result.get('ocr_confidence', 0)
    
    print(f"OCR Confidence: {confidence:.1f}%")
    print(f"Fields extracted: {len(fields)}")
    
    # Check key fields
    key_fields = ['seller_name', 'buyer_name', 'invoice_number', 'total_amount']
    missing_fields = []
    
    print("\n📊 Key Fields:")
    for field in key_fields:
        if field in fields:
            print(f"  ✅ {field}: {fields[field]}")
        else:
            print(f"  ❌ {field}: MISSING")
            missing_fields.append(field)
    
    # Show all extracted fields
    print("\n📋 All Extracted Fields:")
    for field, value in fields.items():
        print(f"  {field}: {value}")
    
    # Validation checks
    print("\n🔍 Validation:")
    
    # Check if seller and buyer are different
    seller = fields.get('seller_name', '').lower()
    buyer = fields.get('buyer_name', '').lower()
    
    if seller and buyer:
        if seller == buyer:
            print("  ⚠️  WARNING: Seller and buyer names are identical!")
        elif seller in buyer or buyer in seller:
            print("  ⚠️  WARNING: Seller and buyer names overlap!")
        else:
            print("  ✅ Seller and buyer names are distinct")
    
    # Check total amount
    total = fields.get('total_amount')
    if total:
        try:
            amount = float(total)
            if amount < 1:
                print(f"  ⚠️  WARNING: Total amount seems too low: ${amount}")
            elif amount > 100000:
                print(f"  ⚠️  WARNING: Total amount seems too high: ${amount}")
            else:
                print(f"  ✅ Total amount looks reasonable: ${amount}")
        except ValueError:
            print(f"  ❌ Invalid total amount format: {total}")
    
    return len(missing_fields) == 0

def test_batch_images(folder_path, limit=5):
    """Test extraction on multiple images."""
    folder = Path(folder_path)
    
    if not folder.exists():
        print(f"❌ Folder not found: {folder}")
        return
    
    image_files = list(folder.glob("*.jpg")) + list(folder.glob("*.png"))
    
    if not image_files:
        print(f"❌ No image files found in: {folder}")
        return
    
    print(f"Found {len(image_files)} image files")
    
    successful = 0
    total_tested = min(limit, len(image_files))
    
    for i, image_path in enumerate(image_files[:limit]):
        if test_single_image(image_path):
            successful += 1
    
    print(f"\n{'='*50}")
    print(f"BATCH SUMMARY")
    print(f"{'='*50}")
    print(f"Total tested: {total_tested}")
    print(f"Successful: {successful}")
    print(f"Failed: {total_tested - successful}")
    print(f"Success rate: {(successful/total_tested)*100:.1f}%")

def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python test_extraction.py <image_file>")
        print("  python test_extraction.py <folder> [limit]")
        return
    
    path = Path(sys.argv[1])
    
    if path.is_file():
        test_single_image(path)
    elif path.is_dir():
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        test_batch_images(path, limit)
    else:
        print(f"❌ Path not found: {path}")

if __name__ == "__main__":
    main()

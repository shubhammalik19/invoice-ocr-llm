#!/usr/bin/env python3
"""
Simple script to create formatted text output for validation
Shows actual basic details vs OCR-fetched data and raw text for pattern recognition
"""

import json
from pathlib import Path
from datetime import datetime


def create_validation_txt():
    """Create formatted text file from JSON data for validation purposes."""
    
    # Input and output paths
    input_file = Path("jsonl_validation_output/beautified_jsonl_data.json")
    output_file = Path("jsonl_validation_output/ocr_validation_output.txt")
    
    if not input_file.exists():
        print(f"Error: {input_file} not found")
        return
    
    # Load JSON data
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Create output text
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("=" * 100 + "\n")
        f.write("OCR VALIDATION OUTPUT - PATTERN RECOGNITION\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 100 + "\n\n")
        
        f.write("PURPOSE: Check OCR accuracy vs actual data and recognize patterns\n")
        f.write("USAGE: Compare extracted data with source images for validation\n\n")
        
        # Process each record
        for i, record in enumerate(data, 1):
            f.write("=" * 80 + "\n")
            f.write(f"RECORD {i}: {record.get('source', 'Unknown')}\n")
            f.write("=" * 80 + "\n")
            
            # Basic extracted details
            structured = record.get('structured_data', {})
            doc_info = structured.get('document_info', {})
            seller = structured.get('seller', {})
            client = structured.get('client', {})
            totals = structured.get('totals', {})
            
            f.write("EXTRACTED DATA:\n")
            f.write("-" * 40 + "\n")
            f.write(f"Invoice Number: {doc_info.get('invoice_number', 'N/A')}\n")
            f.write(f"Date: {doc_info.get('date', 'N/A')}\n")
            f.write(f"Currency: {doc_info.get('currency', 'N/A')}\n")
            f.write(f"Document Type: {doc_info.get('document_type', 'N/A')}\n")
            f.write(f"Confidence Score: {doc_info.get('confidence_score', 'N/A')}%\n")
            f.write("\n")
            
            f.write("SELLER INFO:\n")
            f.write(f"Name: {seller.get('name', 'N/A')}\n")
            f.write(f"Tax ID: {seller.get('tax_id', 'N/A')}\n")
            f.write(f"IBAN: {seller.get('iban', 'N/A')}\n")
            f.write("\n")
            
            f.write("CLIENT INFO:\n")
            f.write(f"Name: {client.get('name', 'N/A')}\n")
            f.write(f"Tax ID: {client.get('tax_id', 'N/A')}\n")
            f.write("\n")
            
            f.write("AMOUNTS:\n")
            f.write(f"Final Amount: {totals.get('final_amount', 'N/A')}\n")
            f.write(f"Net Total: {totals.get('net_total', 'N/A')}\n")
            f.write(f"VAT Total: {totals.get('vat_total', 'N/A')}\n")
            f.write("\n")
            
            # Raw OCR text for pattern recognition
            f.write("RAW OCR TEXT (FOR PATTERN RECOGNITION):\n")
            f.write("-" * 50 + "\n")
            raw_text = record.get('text_sample', 'No raw text available')
            f.write(f"{raw_text}\n")
            f.write("\n")
            
            # Validation info
            validation = structured.get('validation', {})
            f.write("VALIDATION STATUS:\n")
            f.write("-" * 30 + "\n")
            f.write(f"Is Valid: {validation.get('is_valid', 'N/A')}\n")
            f.write(f"Completeness Score: {validation.get('completeness_score', 'N/A')}%\n")
            f.write(f"Quality Score: {validation.get('quality_score', 'N/A')}%\n")
            
            errors = validation.get('errors', [])
            warnings = validation.get('warnings', [])
            
            if errors:
                f.write("ERRORS:\n")
                for error in errors[:3]:  # Show first 3 errors
                    f.write(f"  • {error}\n")
            
            if warnings:
                f.write("WARNINGS:\n")
                for warning in warnings[:3]:  # Show first 3 warnings
                    f.write(f"  • {warning}\n")
            
            f.write("\n")
            f.write("MANUAL VALIDATION CHECKLIST:\n")
            f.write("□ Invoice number correct?\n")
            f.write("□ Date format and value correct?\n")
            f.write("□ Seller name accurate?\n")
            f.write("□ Client name accurate?\n")
            f.write("□ Final amount matches source?\n")
            f.write("□ Tax IDs properly extracted?\n")
            f.write("□ Any missing critical information?\n")
            f.write("\n")
            
            # Add separator between records
            if i < len(data):
                f.write("\n" + "~" * 100 + "\n\n")
        
        # Summary at the end
        f.write("\n" + "=" * 100 + "\n")
        f.write("SUMMARY FOR PATTERN RECOGNITION\n")
        f.write("=" * 100 + "\n")
        
        f.write(f"Total Records Processed: {len(data)}\n")
        
        # Count patterns
        invoice_numbers = []
        dates = []
        currencies = []
        amounts = []
        
        for record in data:
            structured = record.get('structured_data', {})
            doc_info = structured.get('document_info', {})
            totals = structured.get('totals', {})
            
            if doc_info.get('invoice_number'):
                invoice_numbers.append(str(doc_info['invoice_number']))
            if doc_info.get('date'):
                dates.append(str(doc_info['date']))
            if doc_info.get('currency'):
                currencies.append(str(doc_info['currency']))
            if totals.get('final_amount'):
                amounts.append(str(totals['final_amount']))
        
        f.write(f"\nPATTERN ANALYSIS:\n")
        f.write(f"Invoice Numbers Found: {len(invoice_numbers)}\n")
        f.write(f"Dates Found: {len(dates)}\n")
        f.write(f"Currencies Found: {len(currencies)}\n")
        f.write(f"Amounts Found: {len(amounts)}\n")
        f.write("\n")
        
        f.write("SAMPLE PATTERNS:\n")
        f.write(f"Invoice Numbers: {', '.join(invoice_numbers[:5])}\n")
        f.write(f"Date Formats: {', '.join(set(dates[:5]))}\n")
        f.write(f"Currencies: {', '.join(set(currencies))}\n")
        f.write(f"Sample Amounts: {', '.join(amounts[:5])}\n")
        
        f.write("\n" + "=" * 100 + "\n")
        f.write("END OF VALIDATION OUTPUT\n")
        f.write("=" * 100 + "\n")
    
    print(f"✅ Validation text file created: {output_file}")
    print(f"📄 Contains {len(data)} records for manual validation")
    print(f"🔍 Use this file to check OCR accuracy against source images")


if __name__ == "__main__":
    create_validation_txt()

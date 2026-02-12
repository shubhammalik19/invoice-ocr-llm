#!/usr/bin/env python3
"""
Invoice Text Display Utility
Simple comparison between actual invoice data and OCR fetched data
"""

import json
import re
from pathlib import Path
from typing import Dict
import sys

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class InvoiceTextDisplay:
    """Class to handle simple comparison display of invoice data."""
    
    def clean_text(self, text: str) -> str:
        """Clean text for better readability."""
        if not text:
            return "N/A"
        
        text = re.sub(r'\s+', ' ', text.strip())
        if len(text) > 80:
            text = text[:77] + "..."
        return text
    
    def extract_from_ocr_text(self, raw_text: str) -> Dict:
        """Extract basic info from raw OCR text."""
        if not raw_text:
            return {"invoice": "N/A", "seller": "N/A", "buyer": "N/A", "amount": "N/A"}
        
        # Extract invoice number
        invoice_match = re.search(r'Invoice no[:\s]*(\d+)', raw_text, re.IGNORECASE)
        invoice = invoice_match.group(1) if invoice_match else "N/A"
        
        # Extract seller (after "Seller:")
        seller_match = re.search(r'Seller[:\s]+(.*?)(?:Client|Tax|IBAN|--|$)', raw_text, re.IGNORECASE | re.DOTALL)
        seller = self.clean_text(seller_match.group(1)) if seller_match else "N/A"
        
        # Extract client/buyer (after "Client:")
        client_match = re.search(r'Client[:\s]+(.*?)(?:Tax|--|ITEMS|$)', raw_text, re.IGNORECASE | re.DOTALL)
        buyer = self.clean_text(client_match.group(1)) if client_match else "N/A"
        
        # Extract total amount (look for Total $ pattern)
        amount_match = re.search(r'Total\s*\$?\s*([\d,]+\.?\d*)', raw_text, re.IGNORECASE)
        amount = amount_match.group(1) if amount_match else "N/A"
        
        return {
            "invoice": invoice,
            "seller": seller,
            "buyer": buyer,
            "amount": amount
        }
    
    def display_comparison(self, data: Dict) -> str:
        """Create comparison display between actual and fetched data."""
        output_lines = []
        
        # Get structured data
        if 'structured_data' in data:
            structured = data['structured_data']
        else:
            structured = data
        
        # Extract actual data from structured JSON
        doc_info = structured.get('document_info', {})
        seller_info = structured.get('seller', {})
        client_info = structured.get('client', {})
        totals_info = structured.get('totals', {})
        
        actual_invoice = str(doc_info.get('invoice_number', 'N/A'))
        actual_seller = self.clean_text(str(seller_info.get('name', 'N/A')))
        actual_buyer = self.clean_text(str(client_info.get('name', 'N/A')))
        actual_amount = str(totals_info.get('final_amount', 'N/A'))
        
        # Extract data from raw OCR text
        raw_text = data.get('text_sample', '')
        ocr_data = self.extract_from_ocr_text(raw_text)
        
        # Create comparison display
        output_lines.append("=" * 80)
        output_lines.append(f"FILE: {data.get('source', 'Unknown')}")
        output_lines.append("=" * 80)
        output_lines.append("")
        
        output_lines.append("ACTUAL (from structured JSON):")
        output_lines.append("-" * 40)
        output_lines.append(f"Invoice : {actual_invoice}")
        output_lines.append(f"Seller  : {actual_seller}")
        output_lines.append(f"Buyer   : {actual_buyer}")
        output_lines.append(f"Amount  : {actual_amount}")
        output_lines.append("")
        
        output_lines.append("FETCHED FROM OCR:")
        output_lines.append("-" * 40)
        output_lines.append(f"Invoice : {ocr_data['invoice']}")
        output_lines.append(f"Seller  : {ocr_data['seller']}")
        output_lines.append(f"Buyer   : {ocr_data['buyer']}")
        output_lines.append(f"Amount  : {ocr_data['amount']}")
        output_lines.append("")
        
        output_lines.append("RAW OCR TEXT:")
        output_lines.append("-" * 40)
        output_lines.append(raw_text[:200] + "..." if len(raw_text) > 200 else raw_text)
        output_lines.append("")
        output_lines.append("=" * 80)
        
        return "\n".join(output_lines)
    
    
    def process_json_file(self, file_path: str) -> str:
        """Process a JSON file and return comparison display."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return self.display_comparison(data)
        except Exception as e:
            return f"Error processing file {file_path}: {str(e)}"
    
    def process_jsonl_file(self, file_path: str) -> None:
        """Process JSONL file and create text output."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle both single dict and list of dicts
            if isinstance(data, dict):
                records = [data]
            else:
                records = data
            
            output_file = "jsonl_validation_output/comparison_output.txt"
            
            with open(output_file, 'w', encoding='utf-8') as out:
                out.write("INVOICE COMPARISON REPORT\n")
                out.write("=" * 80 + "\n")
                out.write(f"Total Records: {len(records)}\n\n")
                
                for i, record in enumerate(records, 1):
                    out.write(f"RECORD {i}:\n")
                    out.write(self.display_comparison(record))
                    out.write("\n\n")
            
            print(f"✅ Comparison output created: {output_file}")
            print(f"📄 Processed {len(records)} records")
            
        except Exception as e:
            print(f"Error processing JSONL file: {e}")


def main():
    """Main function."""
    display = InvoiceTextDisplay()
    
    if len(sys.argv) > 1:
        input_path = sys.argv[1]
        
        if Path(input_path).is_file():
            if input_path.endswith('.json'):
                if 'beautified_jsonl_data.json' in input_path:
                    display.process_jsonl_file(input_path)
                else:
                    print(display.process_json_file(input_path))
            else:
                print("Please provide a JSON file.")
        else:
            print(f"Error: File '{input_path}' does not exist.")
    else:
        # Default: process beautified_jsonl_data.json if available
        default_file = Path(__file__).parent / "jsonl_validation_output" / "beautified_jsonl_data.json"
        if default_file.exists():
            print("Processing default JSONL file...")
            display.process_jsonl_file(str(default_file))
        else:
            # Process cat.json as fallback
            sample_file = Path(__file__).parent / "cat.json"
            if sample_file.exists():
                print("Processing sample file: cat.json")
                print(display.process_json_file(str(sample_file)))
            else:
                print("Usage: python only_text.py <json_file>")


if __name__ == "__main__":
    main()

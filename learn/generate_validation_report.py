#!/usr/bin/env python3
"""
JSONL Validation Text Generator
Creates comprehensive text validation reports for OCR and extraction validation.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from collections import Counter, defaultdict
from typing import Dict, List, Any
import sys

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class ValidationTextGenerator:
    """Generate text-based validation reports for invoice processing."""
    
    def __init__(self, output_dir: str = None):
        self.output_dir = Path(output_dir or "jsonl_validation_output")
        self.patterns = {
            'invoice_number': [],
            'dates': [],
            'amounts': [],
            'tax_ids': [],
            'ibans': [],
            'currencies': []
        }
        self.issues = {
            'missing_fields': defaultdict(int),
            'invalid_formats': defaultdict(list),
            'low_confidence': [],
            'ocr_artifacts': []
        }
        self.stats = {
            'total_records': 0,
            'valid_records': 0,
            'avg_confidence': 0,
            'avg_completeness': 0
        }
    
    def analyze_invoice_numbers(self, records: List[Dict]) -> Dict:
        """Analyze invoice number patterns."""
        patterns = {
            'numeric_only': 0,
            'alphanumeric': 0,
            'with_special_chars': 0,
            'lengths': Counter(),
            'formats': Counter(),
            'examples': []
        }
        
        for record in records:
            inv_num = self.get_nested_value(record, ['structured_data', 'document_info', 'invoice_number'])
            if inv_num:
                inv_str = str(inv_num)
                patterns['examples'].append(inv_str)
                patterns['lengths'][len(inv_str)] += 1
                
                if inv_str.isdigit():
                    patterns['numeric_only'] += 1
                elif inv_str.isalnum():
                    patterns['alphanumeric'] += 1
                else:
                    patterns['with_special_chars'] += 1
                
                # Detect format patterns
                if re.match(r'^\d{8,9}$', inv_str):
                    patterns['formats']['8-9_digits'] += 1
                elif re.match(r'^\d+$', inv_str):
                    patterns['formats']['numeric'] += 1
                elif re.match(r'^[A-Z]+\d+$', inv_str):
                    patterns['formats']['letters_numbers'] += 1
                else:
                    patterns['formats']['other'] += 1
        
        return patterns
    
    def analyze_date_patterns(self, records: List[Dict]) -> Dict:
        """Analyze date format patterns."""
        patterns = {
            'formats': Counter(),
            'valid_dates': 0,
            'invalid_dates': 0,
            'missing_dates': 0,
            'examples': [],
            'issues': []
        }
        
        date_formats = [
            (r'\d{2}/\d{2}/\d{4}', 'MM/DD/YYYY'),
            (r'\d{2}-\d{2}-\d{4}', 'MM-DD-YYYY'),
            (r'\d{4}-\d{2}-\d{2}', 'YYYY-MM-DD'),
            (r'\d{1,2}/\d{1,2}/\d{4}', 'M/D/YYYY'),
        ]
        
        for record in records:
            date_str = self.get_nested_value(record, ['structured_data', 'document_info', 'date'])
            if not date_str or date_str in ['', '——', 'None']:
                patterns['missing_dates'] += 1
                continue
            
            patterns['examples'].append(str(date_str))
            matched = False
            
            for pattern, format_name in date_formats:
                if re.match(pattern, str(date_str)):
                    patterns['formats'][format_name] += 1
                    patterns['valid_dates'] += 1
                    matched = True
                    break
            
            if not matched:
                patterns['invalid_dates'] += 1
                patterns['issues'].append(f"Invalid date format: {date_str}")
        
        return patterns
    
    def analyze_amounts(self, records: List[Dict]) -> Dict:
        """Analyze amount patterns and formats."""
        patterns = {
            'currencies': Counter(),
            'valid_amounts': 0,
            'invalid_amounts': 0,
            'zero_amounts': 0,
            'large_amounts': 0,
            'decimal_places': Counter(),
            'examples': [],
            'issues': []
        }
        
        for record in records:
            # Check multiple amount fields
            amount_fields = [
                ['structured_data', 'totals', 'final_amount'],
                ['structured_data', 'totals', 'gross_total'],
                ['total_amount'],
                ['subtotal']
            ]
            
            currency = self.get_nested_value(record, ['structured_data', 'document_info', 'currency'])
            if currency:
                patterns['currencies'][currency] += 1
            
            for field_path in amount_fields:
                amount = self.get_nested_value(record, field_path)
                if amount:
                    amount_str = str(amount)
                    patterns['examples'].append(amount_str)
                    
                    try:
                        # Clean amount string
                        clean_amount = re.sub(r'[,\s]', '', amount_str)
                        amount_float = float(clean_amount)
                        
                        patterns['valid_amounts'] += 1
                        
                        if amount_float == 0:
                            patterns['zero_amounts'] += 1
                        elif amount_float > 100000:
                            patterns['large_amounts'] += 1
                        
                        # Check decimal places
                        if '.' in clean_amount:
                            decimal_places = len(clean_amount.split('.')[1])
                            patterns['decimal_places'][decimal_places] += 1
                        else:
                            patterns['decimal_places'][0] += 1
                        
                    except ValueError:
                        patterns['invalid_amounts'] += 1
                        patterns['issues'].append(f"Invalid amount: {amount_str}")
                    break
        
        return patterns
    
    def analyze_tax_ids(self, records: List[Dict]) -> Dict:
        """Analyze tax ID patterns."""
        patterns = {
            'formats': Counter(),
            'examples': [],
            'valid_count': 0,
            'invalid_count': 0,
            'missing_count': 0
        }
        
        tax_id_patterns = [
            (r'\d{3}-\d{2}-\d{4}', 'US_SSN_Format'),
            (r'\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}', 'GSTIN_Format'),
            (r'[A-Z]{2}\d+', 'Generic_AlphaNumeric'),
        ]
        
        for record in records:
            tax_id_fields = [
                ['structured_data', 'seller', 'tax_id'],
                ['structured_data', 'client', 'tax_id']
            ]
            
            for field_path in tax_id_fields:
                tax_id = self.get_nested_value(record, field_path)
                if not tax_id or tax_id.strip() == '':
                    patterns['missing_count'] += 1
                    continue
                
                patterns['examples'].append(str(tax_id))
                matched = False
                
                for pattern, format_name in tax_id_patterns:
                    if re.match(pattern, str(tax_id)):
                        patterns['formats'][format_name] += 1
                        patterns['valid_count'] += 1
                        matched = True
                        break
                
                if not matched:
                    patterns['invalid_count'] += 1
        
        return patterns
    
    def detect_ocr_issues(self, records: List[Dict]) -> List[str]:
        """Detect common OCR issues in the data."""
        issues = []
        
        for record in records:
            # Check for common OCR artifacts
            text_fields = [
                self.get_nested_value(record, ['structured_data', 'seller', 'name']),
                self.get_nested_value(record, ['structured_data', 'client', 'name']),
                self.get_nested_value(record, ['text_sample'])
            ]
            
            for text in text_fields:
                if text:
                    text_str = str(text)
                    
                    # Check for excessive repetition
                    if len(text_str) > 50 and len(set(text_str.split())) < len(text_str.split()) * 0.3:
                        issues.append(f"Excessive repetition detected: {text_str[:100]}...")
                    
                    # Check for random characters
                    if re.search(r'[^\w\s\-.,/()&]+', text_str):
                        issues.append(f"Special characters detected: {text_str[:100]}...")
                    
                    # Check for mixed languages (basic check)
                    if re.search(r'[^\x00-\x7F]', text_str):
                        issues.append(f"Non-ASCII characters: {text_str[:100]}...")
        
        return issues[:20]  # Limit to first 20 issues
    
    def get_nested_value(self, data: Dict, path: List[str]) -> Any:
        """Safely get nested dictionary values."""
        current = data
        for key in path:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        return current
    
    def generate_validation_report(self, json_file_path: str) -> str:
        """Generate comprehensive validation report."""
        try:
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if isinstance(data, dict):
                records = [data]
            else:
                records = data
            
            self.stats['total_records'] = len(records)
            
            # Analyze patterns
            invoice_patterns = self.analyze_invoice_numbers(records)
            date_patterns = self.analyze_date_patterns(records)
            amount_patterns = self.analyze_amounts(records)
            tax_id_patterns = self.analyze_tax_ids(records)
            ocr_issues = self.detect_ocr_issues(records)
            
            # Calculate statistics
            confidence_scores = []
            completeness_scores = []
            
            for record in records:
                conf = self.get_nested_value(record, ['structured_data', 'document_info', 'confidence_score'])
                if conf:
                    confidence_scores.append(float(conf))
                
                comp = self.get_nested_value(record, ['structured_data', 'validation', 'completeness_score'])
                if comp:
                    completeness_scores.append(float(comp))
            
            if confidence_scores:
                self.stats['avg_confidence'] = sum(confidence_scores) / len(confidence_scores)
            if completeness_scores:
                self.stats['avg_completeness'] = sum(completeness_scores) / len(completeness_scores)
            
            # Generate report
            report = self.create_text_report(
                invoice_patterns, date_patterns, amount_patterns, 
                tax_id_patterns, ocr_issues
            )
            
            return report
            
        except Exception as e:
            return f"Error processing file: {str(e)}"
    
    def create_text_report(self, invoice_patterns, date_patterns, amount_patterns, 
                          tax_id_patterns, ocr_issues) -> str:
        """Create the formatted text report."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        report_lines = [
            "=" * 80,
            "INVOICE PROCESSING VALIDATION REPORT - DETAILED ANALYSIS",
            f"Generated on: {timestamp}",
            "=" * 80,
            "",
            "PROCESSING STATISTICS:",
            f"Total Records Processed: {self.stats['total_records']}",
            f"Average Confidence Score: {self.stats['avg_confidence']:.2f}%",
            f"Average Completeness Score: {self.stats['avg_completeness']:.2f}%",
            "",
            "=" * 80,
            "INVOICE NUMBER ANALYSIS",
            "=" * 80,
            f"Total Invoice Numbers: {len(invoice_patterns['examples'])}",
            f"Numeric Only: {invoice_patterns['numeric_only']}",
            f"Alphanumeric: {invoice_patterns['alphanumeric']}",
            f"With Special Characters: {invoice_patterns['with_special_chars']}",
            "",
            "Common Lengths:",
        ]
        
        for length, count in invoice_patterns['lengths'].most_common(5):
            report_lines.append(f"  {length} digits: {count} occurrences")
        
        report_lines.extend([
            "",
            "Format Distribution:",
        ])
        
        for format_type, count in invoice_patterns['formats'].most_common():
            report_lines.append(f"  {format_type}: {count}")
        
        report_lines.extend([
            "",
            "Sample Invoice Numbers:",
        ])
        
        for example in invoice_patterns['examples'][:10]:
            report_lines.append(f"  {example}")
        
        report_lines.extend([
            "",
            "=" * 80,
            "DATE PATTERN ANALYSIS",
            "=" * 80,
            f"Valid Dates: {date_patterns['valid_dates']}",
            f"Invalid Dates: {date_patterns['invalid_dates']}",
            f"Missing Dates: {date_patterns['missing_dates']}",
            "",
            "Date Format Distribution:",
        ])
        
        for format_type, count in date_patterns['formats'].most_common():
            report_lines.append(f"  {format_type}: {count}")
        
        if date_patterns['issues']:
            report_lines.extend([
                "",
                "Date Issues Found:",
            ])
            for issue in date_patterns['issues'][:10]:
                report_lines.append(f"  • {issue}")
        
        report_lines.extend([
            "",
            "=" * 80,
            "AMOUNT ANALYSIS",
            "=" * 80,
            f"Valid Amounts: {amount_patterns['valid_amounts']}",
            f"Invalid Amounts: {amount_patterns['invalid_amounts']}",
            f"Zero Amounts: {amount_patterns['zero_amounts']}",
            f"Large Amounts (>100K): {amount_patterns['large_amounts']}",
            "",
            "Currency Distribution:",
        ])
        
        for currency, count in amount_patterns['currencies'].most_common():
            report_lines.append(f"  {currency}: {count}")
        
        report_lines.extend([
            "",
            "Decimal Places Distribution:",
        ])
        
        for places, count in amount_patterns['decimal_places'].most_common():
            report_lines.append(f"  {places} decimal places: {count}")
        
        report_lines.extend([
            "",
            "=" * 80,
            "TAX ID ANALYSIS",
            "=" * 80,
            f"Valid Tax IDs: {tax_id_patterns['valid_count']}",
            f"Invalid Tax IDs: {tax_id_patterns['invalid_count']}",
            f"Missing Tax IDs: {tax_id_patterns['missing_count']}",
            "",
            "Tax ID Format Distribution:",
        ])
        
        for format_type, count in tax_id_patterns['formats'].most_common():
            report_lines.append(f"  {format_type}: {count}")
        
        if ocr_issues:
            report_lines.extend([
                "",
                "=" * 80,
                "OCR ISSUES DETECTED",
                "=" * 80,
                f"Total Issues Found: {len(ocr_issues)}",
                "",
                "Sample Issues:",
            ])
            
            for issue in ocr_issues[:10]:
                report_lines.append(f"  • {issue}")
        
        report_lines.extend([
            "",
            "=" * 80,
            "VALIDATION RECOMMENDATIONS",
            "=" * 80,
            "",
            "HIGH PRIORITY:",
            "• Review records with confidence scores < 70%",
            "• Validate all invalid date formats",
            "• Check zero or extremely large amounts",
            "• Verify tax ID format compliance",
            "",
            "MEDIUM PRIORITY:",
            "• Standardize date formats across all records",
            "• Implement currency validation",
            "• Review OCR artifacts in text fields",
            "",
            "LOW PRIORITY:",
            "• Optimize invoice number pattern recognition",
            "• Enhance decimal place consistency",
            "• Improve text field cleanup",
            "",
            "=" * 80,
            "END OF DETAILED VALIDATION REPORT",
            "=" * 80
        ])
        
        return "\n".join(report_lines)


def main():
    """Main function to generate validation reports."""
    generator = ValidationTextGenerator()
    
    # Default input file
    input_file = Path(__file__).parent / "jsonl_validation_output" / "beautified_jsonl_data.json"
    output_file = Path(__file__).parent / "jsonl_validation_output" / "detailed_validation_report.txt"
    
    if len(sys.argv) > 1:
        input_file = Path(sys.argv[1])
    
    if not input_file.exists():
        print(f"Error: Input file {input_file} not found.")
        return
    
    print(f"Generating validation report from: {input_file}")
    print(f"Output will be saved to: {output_file}")
    
    report = generator.generate_validation_report(str(input_file))
    
    # Save the report
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"✅ Validation report generated successfully!")
    print(f"📄 Report saved to: {output_file}")
    
    # Also display a summary
    print("\n" + "=" * 60)
    print("QUICK SUMMARY:")
    print("=" * 60)
    print(report.split("PROCESSING STATISTICS:")[1].split("=" * 80)[0])


if __name__ == "__main__":
    main()

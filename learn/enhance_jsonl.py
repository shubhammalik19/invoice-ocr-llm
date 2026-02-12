#!/usr/bin/env python3
"""
JSONL Validation CSV Generator

This script analyzes JSONL invoice data and creates CSV validation reports
focusing on JSON data quality, validation metrics, and compliance assessment.
"""

import json
import csv
import re
from pathlib import Path
from datetime import datetime

class JSONLValidationAnalyzer:
    def __init__(self, jsonl_file: str, output_dir: str = None):
        self.jsonl_file = Path(jsonl_file)
        self.output_dir = Path(output_dir) if output_dir else self.jsonl_file.parent
        
        # Create CSV validation output folder and paths
        self.validation_output_dir = self.output_dir / "jsonl_validation_output"
        self.validation_output_dir.mkdir(parents=True, exist_ok=True)
        
        self.validation_summary_csv = self.validation_output_dir / "validation_summary.csv"
        self.quality_metrics_csv = self.validation_output_dir / "quality_metrics.csv"
        self.compliance_report_csv = self.validation_output_dir / "compliance_report.csv"
        self.field_completeness_csv = self.validation_output_dir / "field_completeness.csv"
        self.validation_errors_csv = self.validation_output_dir / "validation_errors.csv"
        self.beautified_json_file = self.validation_output_dir / "beautified_jsonl_data.json"
        
    def load_jsonl_data(self):
        """Load JSONL data and return as list of records"""
        print(f"Loading JSONL data from {self.jsonl_file}...")
        jsonl_records = []
        
        with open(self.jsonl_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    if line.strip():  # Skip empty lines
                        record = json.loads(line.strip())
                        record['line_number'] = line_num
                        jsonl_records.append(record)
                except json.JSONDecodeError as e:
                    print(f"Warning: Invalid JSON on line {line_num}: {e}")
                    continue
        
        print(f"Loaded {len(jsonl_records)} JSONL records")
        return jsonl_records

    def extract_validation_metrics(self, jsonl_record):
        """Extract validation metrics from a JSONL record"""
        try:
            source = jsonl_record.get('source', 'unknown')
            structured_data = jsonl_record.get('structured_data', {})
            validation = jsonl_record.get('validation', {})
            
            # Basic record info
            metrics = {
                'source_file': source,
                'line_number': jsonl_record.get('line_number', 0),
                'processing_success': jsonl_record.get('success', False),
                'processing_time': jsonl_record.get('processing_time', 0),
                'timestamp': jsonl_record.get('timestamp', ''),
            }
            
            # Document info
            doc_info = structured_data.get('document_info', {})
            metrics.update({
                'invoice_number': doc_info.get('invoice_number', ''),
                'invoice_date': doc_info.get('date', ''),
                'document_type': doc_info.get('document_type', ''),
                'currency': doc_info.get('currency', ''),
                'confidence_score': doc_info.get('confidence_score', 0),
                'fields_extracted': doc_info.get('fields_extracted', 0),
            })
            
            # Validation metrics
            metrics.update({
                'is_valid': validation.get('is_valid', False),
                'completeness_score': validation.get('completeness_score', 0),
                'quality_score': validation.get('quality_score', 0),
                'error_count': len(validation.get('errors', [])),
                'warning_count': len(validation.get('warnings', [])),
                'errors': '; '.join(validation.get('errors', [])),
                'warnings': '; '.join(validation.get('warnings', [])),
            })
            
            # Tax compliance
            tax_compliance = validation.get('tax_compliance', {})
            metrics.update({
                'gst_compliant': tax_compliance.get('gst_compliant', False),
                'tds_compliant': tax_compliance.get('tds_compliant', False),
                'gstin_valid': tax_compliance.get('gstin_valid', False),
            })
            
            # Seller info completeness
            seller = structured_data.get('seller', {})
            metrics.update({
                'seller_name_present': bool(seller.get('name')),
                'seller_address_present': bool(seller.get('address')),
                'seller_tax_id_present': bool(seller.get('tax_id')),
                'seller_iban_present': bool(seller.get('iban')),
            })
            
            # Client info completeness
            client = structured_data.get('client', {})
            metrics.update({
                'client_name_present': bool(client.get('name')),
                'client_address_present': bool(client.get('address')),
                'client_tax_id_present': bool(client.get('tax_id')),
            })
            
            # Financial info completeness
            totals = structured_data.get('totals', {})
            metrics.update({
                'net_total_present': bool(totals.get('net_total')),
                'vat_total_present': bool(totals.get('vat_total')),
                'gross_total_present': bool(totals.get('gross_total')),
                'final_amount_present': bool(totals.get('final_amount')),
            })
            
            # Items info
            items = structured_data.get('items', [])
            metrics.update({
                'items_count': len(items) if items else 0,
                'has_items': bool(items),
            })
            
            return metrics
            
        except Exception as e:
            print(f"Error extracting validation metrics: {e}")
            return None

    def analyze_jsonl_validation(self):
        """Analyze JSONL data and create validation CSV reports"""
        print("Analyzing JSONL validation data...")
        
        # Load JSONL data
        jsonl_records = self.load_jsonl_data()
        
        validation_metrics = []
        quality_metrics = []
        compliance_data = []
        field_completeness = []
        validation_errors = []
        
        for record in jsonl_records:
            metrics = self.extract_validation_metrics(record)
            if metrics:
                validation_metrics.append(metrics)
                
                # Extract specific data for different reports
                quality_metrics.append({
                    'source_file': metrics['source_file'],
                    'confidence_score': metrics['confidence_score'],
                    'completeness_score': metrics['completeness_score'],
                    'quality_score': metrics['quality_score'],
                    'fields_extracted': metrics['fields_extracted'],
                    'processing_time': metrics['processing_time'],
                })
                
                compliance_data.append({
                    'source_file': metrics['source_file'],
                    'gst_compliant': metrics['gst_compliant'],
                    'tds_compliant': metrics['tds_compliant'],
                    'gstin_valid': metrics['gstin_valid'],
                    'is_valid': metrics['is_valid'],
                    'error_count': metrics['error_count'],
                    'warning_count': metrics['warning_count'],
                })
                
                field_completeness.append({
                    'source_file': metrics['source_file'],
                    'seller_name_present': metrics['seller_name_present'],
                    'seller_address_present': metrics['seller_address_present'],
                    'seller_tax_id_present': metrics['seller_tax_id_present'],
                    'client_name_present': metrics['client_name_present'],
                    'client_address_present': metrics['client_address_present'],
                    'client_tax_id_present': metrics['client_tax_id_present'],
                    'final_amount_present': metrics['final_amount_present'],
                    'has_items': metrics['has_items'],
                    'items_count': metrics['items_count'],
                })
                
                if metrics['errors'] or metrics['warnings']:
                    validation_errors.append({
                        'source_file': metrics['source_file'],
                        'is_valid': metrics['is_valid'],
                        'error_count': metrics['error_count'],
                        'warning_count': metrics['warning_count'],
                        'errors': metrics['errors'],
                        'warnings': metrics['warnings'],
                    })
        
        # Generate CSV reports
        self.save_validation_summary_csv(validation_metrics)
        self.save_quality_metrics_csv(quality_metrics)
        self.save_compliance_report_csv(compliance_data)
        self.save_field_completeness_csv(field_completeness)
        self.save_validation_errors_csv(validation_errors)
        
        # Generate beautified JSON file
        self.save_beautified_json(jsonl_records)
        
        # Print summary
        print(f"\nJSONL Validation Analysis Complete!")
        print(f"Processed {len(validation_metrics)} records")
        print(f"Valid records: {sum(1 for m in validation_metrics if m['is_valid'])}")
        print(f"Records with errors: {sum(1 for m in validation_metrics if m['error_count'] > 0)}")
        print(f"Records with warnings: {sum(1 for m in validation_metrics if m['warning_count'] > 0)}")
        print(f"GST compliant: {sum(1 for m in validation_metrics if m['gst_compliant'])}")
        if validation_metrics:
            print(f"Average quality score: {sum(m['quality_score'] for m in validation_metrics) / len(validation_metrics):.1f}")
    
    def save_validation_summary_csv(self, validation_metrics):
        """Save validation summary to CSV"""
        if not validation_metrics:
            return
            
        with open(self.validation_summary_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=validation_metrics[0].keys())
            writer.writeheader()
            writer.writerows(validation_metrics)
        
        print(f"Validation summary saved: {self.validation_summary_csv}")
    
    def save_quality_metrics_csv(self, quality_metrics):
        """Save quality metrics to CSV"""
        if not quality_metrics:
            return
            
        with open(self.quality_metrics_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=quality_metrics[0].keys())
            writer.writeheader()
            writer.writerows(quality_metrics)
        
        print(f"Quality metrics saved: {self.quality_metrics_csv}")
    
    def save_compliance_report_csv(self, compliance_data):
        """Save compliance report to CSV"""
        if not compliance_data:
            return
            
        with open(self.compliance_report_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=compliance_data[0].keys())
            writer.writeheader()
            writer.writerows(compliance_data)
        
        print(f"Compliance report saved: {self.compliance_report_csv}")
    
    def save_field_completeness_csv(self, field_completeness):
        """Save field completeness report to CSV"""
        if not field_completeness:
            return
            
        with open(self.field_completeness_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=field_completeness[0].keys())
            writer.writeheader()
            writer.writerows(field_completeness)
        
        print(f"Field completeness saved: {self.field_completeness_csv}")
    
    def save_validation_errors_csv(self, validation_errors):
        """Save validation errors to CSV"""
        if not validation_errors:
            return
            
        with open(self.validation_errors_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=validation_errors[0].keys())
            writer.writeheader()
            writer.writerows(validation_errors)
        
        print(f"Validation errors saved: {self.validation_errors_csv}")
    
    def save_beautified_json(self, jsonl_records):
        """Save all JSONL records as a beautified JSON file"""
        if not jsonl_records:
            return
        
        # Remove line_number field before saving as it's only for internal tracking
        clean_records = []
        for record in jsonl_records:
            clean_record = {k: v for k, v in record.items() if k != 'line_number'}
            clean_records.append(clean_record)
        
        try:
            with open(self.beautified_json_file, 'w', encoding='utf-8') as f:
                json.dump(clean_records, f, indent=2, ensure_ascii=False, sort_keys=True)
            
            print(f"Beautified JSON saved: {self.beautified_json_file}")
            print(f"Total records in JSON: {len(clean_records)}")
            
        except Exception as e:
            print(f"Error saving beautified JSON: {e}")


def main():
    """Main function for JSONL validation analysis"""
    jsonl_file = "/home/shubham/laravel/invoicecat/invoice_ocrpdf_tesracet/learn/transport_training.jsonl"
    output_dir = "/home/shubham/laravel/invoicecat/invoice_ocrpdf_tesracet/learn"
    
    analyzer = JSONLValidationAnalyzer(jsonl_file, output_dir)
    analyzer.analyze_jsonl_validation()
    
    print(f"\nJSONL VALIDATION ANALYSIS COMPLETE!")
    print(f"Source data: {jsonl_file}")
    print(f"Output directory: {analyzer.validation_output_dir}")
    print(f"\nGenerated validation reports:")
    print(f"  - Validation summary: {analyzer.validation_summary_csv}")
    print(f"  - Quality metrics: {analyzer.quality_metrics_csv}")
    print(f"  - Compliance report: {analyzer.compliance_report_csv}")
    print(f"  - Field completeness: {analyzer.field_completeness_csv}")
    print(f"  - Validation errors: {analyzer.validation_errors_csv}")
    print(f"  - Beautified JSON: {analyzer.beautified_json_file}")
    print(f"\nKey validation metrics analyzed:")
    print(f"  - JSON data validation status")
    print(f"  - Quality and completeness scores")
    print(f"  - GST and tax compliance")
    print(f"  - Field presence and completeness")
    print(f"  - Error and warning analysis")
    print(f"  - Processing performance metrics")

if __name__ == "__main__":
    main()

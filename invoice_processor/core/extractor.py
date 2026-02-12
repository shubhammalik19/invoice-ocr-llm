"""
Simple data extraction for invoice processing.
Basic field extraction using simple regex patterns and OCR text.
"""

import re
from pathlib import Path
from typing import Optional, Dict, Any
import logging
from .ocr_processor import SimpleOCRProcessor
from .template_manager import SimpleTemplateManager


class SimpleInvoiceExtractor:
    """
    Simple invoice extractor - no complex logic, just basic field extraction.
    Enhanced with GST number extraction and validation for Indian invoices.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.ocr_processor = SimpleOCRProcessor()
        self.template_manager = SimpleTemplateManager()
    
    def validate_gst_number(self, gst_number: str) -> bool:
        """
        Validate Indian GST number format.
        
        Args:
            gst_number: GST number to validate
            
        Returns:
            True if valid GST format, False otherwise
        """
        if not gst_number:
            return False
        
        # Remove any spaces or hyphens
        gst_clean = gst_number.replace(' ', '').replace('-', '').upper()
        
        # Check length
        if len(gst_clean) != 15:
            return False
        
        # Check format: 2 digits + 5 letters + 4 digits + 1 letter + 1 digit + 1 letter + 1 digit
        # More flexible pattern to handle variations
        pattern = r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][0-9][A-Z][0-9]$'
        
        # Also accept some variations where last character might be number
        pattern_alt = r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][A-Z0-9][A-Z][A-Z0-9]$'
        
        return bool(re.match(pattern, gst_clean)) or bool(re.match(pattern_alt, gst_clean))
    
    def extract_and_validate_gst(self, extracted_fields: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract and validate GST numbers, clean up invalid ones.
        
        Args:
            extracted_fields: Fields extracted from invoice
            
        Returns:
            Updated fields with validated GST numbers
        """
        validated_fields = extracted_fields.copy()
        
        # Validate seller GST
        if 'seller_gst' in validated_fields:
            if self.validate_gst_number(validated_fields['seller_gst']):
                # Clean and format
                validated_fields['seller_gst'] = validated_fields['seller_gst'].replace(' ', '').replace('-', '').upper()
                validated_fields['seller_gst_valid'] = True
            else:
                # Keep original but mark as invalid
                validated_fields['seller_gst_valid'] = False
                self.logger.warning(f"Invalid seller GST format: {validated_fields['seller_gst']}")
        
        # Validate buyer GST
        if 'buyer_gst' in validated_fields:
            if self.validate_gst_number(validated_fields['buyer_gst']):
                # Clean and format
                validated_fields['buyer_gst'] = validated_fields['buyer_gst'].replace(' ', '').replace('-', '').upper()
                validated_fields['buyer_gst_valid'] = True
            else:
                # Keep original but mark as invalid
                validated_fields['buyer_gst_valid'] = False
                self.logger.warning(f"Invalid buyer GST format: {validated_fields['buyer_gst']}")
        
        return validated_fields
    
    def extract_from_file(self, file_path: Path, use_preprocessing: bool = True) -> Optional[Dict[str, Any]]:
        """
        Extract data from invoice file - simple approach with GST validation.
        
        Args:
            file_path: Path to invoice file
            use_preprocessing: Whether to apply basic preprocessing
            
        Returns:
            Dict with extracted fields or None if failed
        """
        try:
            self.logger.info(f"Extracting data from {file_path.name}")
            
            # Step 1: Get OCR text
            ocr_result = self.ocr_processor.process_file(file_path, use_preprocessing=use_preprocessing)
            
            if not ocr_result or not ocr_result.get('text'):
                self.logger.warning(f"No OCR text extracted from {file_path.name}")
                return None
            
            # Step 2: Extract fields using simple patterns
            extracted_fields = self.template_manager.extract_fields(ocr_result['text'])
            
            # Step 3: Validate and clean GST numbers
            validated_fields = self.extract_and_validate_gst(extracted_fields)
            
            # Step 4: Format result
            result = self.template_manager.format_extraction_result(validated_fields, ocr_result)
            result['source_file'] = str(file_path)
            result['extraction_method'] = 'simple_ocr_extraction_with_gst'
            
            # Add GST validation summary
            gst_info = {}
            if 'seller_gst' in validated_fields:
                gst_info['seller_gst_found'] = True
                gst_info['seller_gst_valid'] = validated_fields.get('seller_gst_valid', False)
            if 'buyer_gst' in validated_fields:
                gst_info['buyer_gst_found'] = True
                gst_info['buyer_gst_valid'] = validated_fields.get('buyer_gst_valid', False)
            
            result['gst_extraction_info'] = gst_info
            
            self.logger.info(f"Extracted {len(validated_fields)} fields from {file_path.name}")
            if gst_info:
                self.logger.info(f"GST extraction summary: {gst_info}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Extraction failed for {file_path}: {e}")
            return None
    
    def extract_from_text(self, ocr_text: str, source_name: str = "text_input") -> Optional[Dict[str, Any]]:
        """
        Extract data from OCR text directly with GST validation.
        
        Args:
            ocr_text: Raw OCR text
            source_name: Name/identifier for the source
            
        Returns:
            Dict with extracted fields or None if failed
        """
        try:
            if not ocr_text or not ocr_text.strip():
                self.logger.warning(f"No OCR text provided for {source_name}")
                return None
            
            # Extract fields using simple patterns
            extracted_fields = self.template_manager.extract_fields(ocr_text)
            
            # Validate and clean GST numbers
            validated_fields = self.extract_and_validate_gst(extracted_fields)
            
            # Create mock OCR result for formatting
            ocr_result = {
                'text': ocr_text,
                'confidence': 85.0,  # Default confidence
                'method': 'direct_text_input'
            }
            
            # Format result
            result = self.template_manager.format_extraction_result(validated_fields, ocr_result)
            result['source_file'] = source_name
            result['extraction_method'] = 'simple_text_extraction_with_gst'
            
            # Add GST validation summary
            gst_info = {}
            if 'seller_gst' in validated_fields:
                gst_info['seller_gst_found'] = True
                gst_info['seller_gst_valid'] = validated_fields.get('seller_gst_valid', False)
            if 'buyer_gst' in validated_fields:
                gst_info['buyer_gst_found'] = True
                gst_info['buyer_gst_valid'] = validated_fields.get('buyer_gst_valid', False)
            
            result['gst_extraction_info'] = gst_info
            
            self.logger.info(f"Extracted {len(validated_fields)} fields from {source_name}")
            if gst_info:
                self.logger.info(f"GST extraction summary: {gst_info}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Text extraction failed for {source_name}: {e}")
            return None


# Simple function interfaces for compatibility
def extract_from_invoice_file(file_path: Path, use_preprocessing: bool = True) -> Optional[Dict[str, Any]]:
    """
    Simple function to extract data from invoice file.
    
    Args:
        file_path: Path to invoice file
        use_preprocessing: Whether to apply basic preprocessing
        
    Returns:
        Dict with extracted data or None if failed
    """
    extractor = SimpleInvoiceExtractor()
    return extractor.extract_from_file(file_path, use_preprocessing=use_preprocessing)


def extract_data_from_text(text: str, source_name: str = "text_input") -> Optional[Dict[str, Any]]:
    """
    Simple function to extract data from OCR text.
    
    Args:
        text: OCR text to extract from
        source_name: Name/identifier for the source
        
    Returns:
        Dict with extracted data or None if failed
    """
    extractor = SimpleInvoiceExtractor()
    return extractor.extract_from_text(text, source_name)


def extract_gst_numbers_only(text: str) -> Dict[str, Any]:
    """
    Extract only GST-related information from text.
    
    Args:
        text: OCR text to extract GST numbers from
        
    Returns:
        Dict with GST-related fields only
    """
    extractor = SimpleInvoiceExtractor()
    template_manager = SimpleTemplateManager()
    
    # Extract all fields but focus on GST
    all_fields = template_manager.extract_fields(text)
    
    # Filter only GST-related fields
    gst_fields = {}
    gst_related_keys = [
        'seller_gst', 'buyer_gst', 'cgst_rate', 'cgst_amount', 
        'sgst_rate', 'sgst_amount', 'igst_rate', 'igst_amount',
        'total_gst', 'tds_rate', 'tds_amount', 'tds_section'
    ]
    
    for key in gst_related_keys:
        if key in all_fields:
            gst_fields[key] = all_fields[key]
    
    # Validate GST numbers
    validated_gst = extractor.extract_and_validate_gst(gst_fields)
    
    return validated_gst


if __name__ == "__main__":
    # Example usage
    import sys
    
    if len(sys.argv) > 1:
        file_path = Path(sys.argv[1])
        if file_path.exists():
            result = extract_from_invoice_file(file_path)
            if result:
                print("Extraction successful!")
                print(f"Fields found: {len(result.get('extracted_fields', {}))}")
                print(f"OCR confidence: {result.get('ocr_confidence', 0):.1f}%")
                print("\nExtracted fields:")
                for field, value in result.get('extracted_fields', {}).items():
                    print(f"  {field}: {value}")
            else:
                print("Extraction failed!")
        else:
            print(f"File not found: {file_path}")
    else:
        print("Usage: python extractor.py <invoice_file_path>")

"""
OCR Text Sanitization Module

Provides functions to clean and normalize OCR text for better 
template matching and field extraction in invoice processing.
"""

import re
import logging
from typing import Optional, Dict


def get_logger(name: str) -> logging.Logger:
    """Get or create a logger for the module"""
    return logging.getLogger(name)


def sanitize_ocr_text(text: str) -> str:
    """
    Sanitize OCR text to improve template matching and field extraction accuracy
    
    COMMON OCR ISSUES FIXED:
    - Inconsistent spacing in numbers (6 204,19 -> 6204.19)
    - Mixed decimal separators (European comma to US period)
    - OCR artifacts and special characters
    - Multiple whitespace and line breaks
    - Currency symbol variations
    - Character recognition errors (0/O, 1/l, etc.)
    
    BENEFITS:
    - Better template matching success rates
    - More accurate number/amount extraction
    - Consistent text format for all processing
    - Reduces template-specific regex complexity
    """
    if not text or not isinstance(text, str):
        return ""
    
    logger = get_logger("text_sanitization")
    original_length = len(text)
    
    # Step 1: Fix common OCR character recognition errors
    char_fixes = {
        # Special character cleanup
        '\u201a': ',',  # Wrong comma character (‚)
        '\u2019': "'",  # Wrong apostrophe (')
        '\u201c': '"',  # Wrong quote (")
        '\u201d': '"',  # Wrong quote (")
        '\u2013': '-',  # En dash to hyphen (–)
        '\u2014': '-',  # Em dash to hyphen (—)
    }
    
    sanitized = text
    
    # Apply character fixes for special characters
    for wrong, correct in char_fixes.items():
        sanitized = sanitized.replace(wrong, correct)
    
    # Fix OCR character confusion in numeric contexts only
    # Letter O to zero (in numeric contexts)
    sanitized = re.sub(r'(?<=[\d$€£₹])\s*O\s*(?=[\d,.])', '0', sanitized)
    # Lowercase L to one (in numeric contexts)
    sanitized = re.sub(r'(?<=[\d$€£₹])\s*l\s*(?=[\d,.])', '1', sanitized)
    # Uppercase I to one (in numeric contexts)
    sanitized = re.sub(r'(?<=[\d$€£₹])\s*I\s*(?=[\d,.])', '1', sanitized)
    # S to 5 (in numeric contexts)
    sanitized = re.sub(r'(?<=[\d$€£₹])\s*S\s*(?=[\d,.])', '5', sanitized)
    # G to 6 (in numeric contexts)
    sanitized = re.sub(r'(?<=[\d$€£₹])\s*G\s*(?=[\d,.])', '6', sanitized)
    
    # Step 2: Normalize whitespace and line breaks
    # Remove problematic whitespace characters
    sanitized = re.sub(r'[\f\v\x0b]', ' ', sanitized)  # Form feed, vertical tab
    sanitized = re.sub(r'\r\n|\r|\n', '\n', sanitized)  # Normalize line endings
    sanitized = re.sub(r'[ \t]+', ' ', sanitized)  # Multiple spaces/tabs to single space
    
    # Step 3: Fix number formatting (most critical for amount extraction)
    
    # Fix spaced numbers: "6 204,19" -> "6204,19" 
    # Pattern: digit + spaces + digits (2-3 digits) + optional decimal
    sanitized = re.sub(r'(\d)\s+(\d{2,3})(?=[,.]|\s|$)', r'\1\2', sanitized)
    
    # Fix multiple-spaced numbers: "5 640,17" -> "5640,17" 
    sanitized = re.sub(r'(\d)\s+(\d{3})\s*([,.]\d{2})', r'\1\2\3', sanitized)
    
    # Fix 4-digit spaced numbers: "6 860,45" -> "6860,45"
    sanitized = re.sub(r'(\d)\s+(\d{3})([,.]\d{2})', r'\1\2\3', sanitized)
    
    # Normalize decimal separators for your locale
    # European format (6204,19) to US format (6204.19)
    # Only convert comma to period if it's followed by exactly 2 digits and end of number
    sanitized = re.sub(r'(\d),(\d{2})(?!\d)', r'\1.\2', sanitized)
    
    # Step 4: Clean currency and monetary formatting
    
    # Normalize currency symbols and spacing
    currency_patterns = [
        (r'\$\s+', '$'),  # "$ 100" -> "$100"
        (r'€\s+', '€'),   # "€ 100" -> "€100"
        (r'£\s+', '£'),   # "£ 100" -> "£100"
        (r'₹\s+', '₹'),   # "₹ 100" -> "₹100"
        (r'Rs\.\s*', 'Rs '),  # "Rs. 100" -> "Rs 100"
        (r'USD\s*', 'USD '),  # "USD100" -> "USD 100"
    ]
    
    for pattern, replacement in currency_patterns:
        sanitized = re.sub(pattern, replacement, sanitized)
    
    # Step 5: Fix common invoice field formatting
    
    # Normalize invoice number patterns
    sanitized = re.sub(r'Invoice\s+no[\.:]\s*', 'Invoice no: ', sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r'Bill\s+no[\.:]\s*', 'Bill no: ', sanitized, flags=re.IGNORECASE)
    
    # Normalize date patterns
    sanitized = re.sub(r'Date\s+of\s+issue[\.:]\s*', 'Date of issue: ', sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r'Date[\.:]\s*', 'Date: ', sanitized, flags=re.IGNORECASE)
    
    # Step 6: Fix table formatting issues
    
    # Clean up table separators and alignment
    sanitized = re.sub(r'\|\s*\|', '|', sanitized)  # Double pipes
    sanitized = re.sub(r'\s*\|\s*', ' | ', sanitized)  # Normalize pipe spacing
    
    # Step 7: Remove excessive spacing while preserving structure
    
    # Remove trailing whitespace from lines
    lines = sanitized.split('\n')
    lines = [line.rstrip() for line in lines]
    
    # Remove completely empty lines (but keep single empty lines for structure)
    cleaned_lines = []
    prev_empty = False
    for line in lines:
        if line.strip():
            cleaned_lines.append(line)
            prev_empty = False
        elif not prev_empty:
            cleaned_lines.append('')
            prev_empty = True
    
    sanitized = '\n'.join(cleaned_lines)
    
    # Step 8: Final cleanup
    
    # Remove any remaining multiple spaces
    sanitized = re.sub(r'  +', ' ', sanitized)
    
    # Trim leading/trailing whitespace
    sanitized = sanitized.strip()
    
    # Log the sanitization results
    final_length = len(sanitized)
    char_reduction = original_length - final_length
    
    if char_reduction > 0:
        logger.debug(f"Text sanitization removed {char_reduction} characters ({char_reduction/original_length*100:.1f}% reduction)")
    
    # Log some key improvements for debugging
    number_patterns_found = len(re.findall(r'\d+[.,]\d{2}', sanitized))
    if number_patterns_found > 0:
        logger.debug(f"Found {number_patterns_found} properly formatted monetary amounts after sanitization")
    
    return sanitized


def sanitize_amount_field(amount_text: str) -> str:
    """
    Specialized sanitization for amount/monetary fields
    
    SPECIFIC AMOUNT ISSUES:
    - Handles "6 204,19" -> "6204.19"
    - Handles "6 236,77" -> "6236.77"  
    - Handles "6,236.77" -> "6236.77"
    - Removes currency symbols for numeric processing
    - Standardizes decimal format
    - Cleans up OCR spacing in numbers
    """
    if not amount_text or not isinstance(amount_text, str):
        return ""
    
    # Remove any non-numeric characters except spaces, commas, periods
    cleaned = re.sub(r'[^\d\s,.]', '', amount_text.strip())
    
    # Fix spaced numbers in European format: "6 204,19" -> "6204,19"
    cleaned = re.sub(r'(\d)\s+(\d{2,3})(?=[,.]|\s|$)', r'\1\2', cleaned)
    
    # Fix multiple space-separated groups: "6 236 77" -> "623677"
    cleaned = re.sub(r'(\d)\s+(\d)', r'\1\2', cleaned)
    
    # Convert European decimal (comma) to US decimal (period)
    # Only if comma is followed by exactly 2 digits at end
    cleaned = re.sub(r'(\d),(\d{2})(?!\d)', r'\1.\2', cleaned)
    
    # Handle US format with comma thousands separator: "6,236.77" -> "6236.77"
    cleaned = re.sub(r'(\d),(\d{3})', r'\1\2', cleaned)
    
    # Remove any remaining spaces
    cleaned = re.sub(r'\s+', '', cleaned)
    
    return cleaned


def validate_sanitization(original: str, sanitized: str) -> Dict:
    """
    Validate that sanitization didn't break important information
    
    VALIDATION CHECKS:
    - Key numbers (invoice numbers, amounts) preserved
    - Important keywords still present
    - Structure maintained
    - No over-sanitization
    """
    validation_results = {
        "length_change_percent": ((len(sanitized) - len(original)) / len(original) * 100) if original else 0,
        "invoice_numbers_preserved": len(re.findall(r'\d{6,}', original)) == len(re.findall(r'\d{6,}', sanitized)),
        "dates_preserved": len(re.findall(r'\d{1,2}/\d{1,2}/\d{4}', original)) == len(re.findall(r'\d{1,2}/\d{1,2}/\d{4}', sanitized)),
        "amounts_preserved": len(re.findall(r'\d+[.,]\d{2}', original)) <= len(re.findall(r'\d+[.,]\d{2}', sanitized)),
        "keywords_preserved": all(keyword in sanitized.lower() for keyword in ['invoice', 'total', 'date'] if keyword in original.lower())
    }
    
    validation_results["overall_quality"] = sum(validation_results.values()) / len(validation_results)
    
    return validation_results


# Test function for development
def test_sanitization():
    """Test the sanitization functions with sample OCR text"""
    test_cases = [
        "Invoice no: 51109338",
        "Date of issue: 04/13/2013", 
        "Total $ 5 640,17 $ 564,02 $ 6 204,19",
        "6 204,19",
        "Andrews, Kirby and Valdez"
    ]
    
    print("Testing OCR text sanitization:")
    print("=" * 50)
    
    for test_text in test_cases:
        sanitized = sanitize_ocr_text(test_text)
        print(f"Original:  '{test_text}'")
        print(f"Sanitized: '{sanitized}'")
        print("-" * 30)
    
    # Test amount sanitization specifically
    amount_tests = ["6 204,19", "$ 5 640,17", "€ 1 234,56"]
    print("\nTesting amount sanitization:")
    print("=" * 50)
    
    for amount in amount_tests:
        cleaned = sanitize_amount_field(amount)
        print(f"Amount: '{amount}' -> '{cleaned}'")


if __name__ == "__main__":
    test_sanitization()
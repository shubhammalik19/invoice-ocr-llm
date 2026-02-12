"""
LLM-powered template manager - uses Ollama to extract invoice fields.
Replaced regex-based extraction with LLM for better accuracy and format flexibility.
"""

import re
import json
import time
from typing import Dict, Any, Optional
import logging
import ollama


class SimpleTemplateManager:
    """
    LLM-powered template manager for invoice field extraction.
    Uses Ollama with Llama 3.2 3B model to replace regex-based parsing.
    """
    
    def __init__(self, model_name: str = "llama3.2:3b", ollama_host: str = "http://localhost:11434"):
        self.logger = logging.getLogger(__name__)
        self.model_name = model_name
        self.ollama_host = ollama_host
        self.ollama_client = ollama.Client(host=ollama_host)
        
        # Test connection to Ollama
        self._test_ollama_connection()
    
    def _test_ollama_connection(self) -> bool:
        """Test if Ollama is available and the model is loaded."""
        try:
            # Try to list models to test connection
            models_response = self.ollama_client.list()
            available_models = [model.get('name', '') for model in models_response.get('models', [])]
            
            # Check if our model is available (handle both 'llama3.2:latest' and 'llama3.2:3b')
            model_available = False
            for model in available_models:
                if self.model_name in model or model.startswith('llama3.2'):
                    model_available = True
                    # Update model name to exact match
                    if model.startswith('llama3.2'):
                        self.model_name = model
                    break
            
            if not model_available:
                self.logger.warning(f"Model {self.model_name} not found. Available models: {available_models}")
                self.logger.info(f"Attempting to pull model {self.model_name}...")
                # Try to pull the model
                self.ollama_client.pull(self.model_name)
                self.logger.info(f"Model {self.model_name} pulled successfully")
            
            return True
        except Exception as e:
            self.logger.error(f"Ollama connection failed: {e}")
            self.logger.warning("Falling back to simple regex extraction")
            return False
    
    def extract_fields(self, ocr_text: str) -> Dict[str, Any]:
        """
        Extract invoice fields using LLM-based approach.
        Falls back to simple regex if LLM is unavailable.
        
        Args:
            ocr_text: Raw OCR text from invoice
            
        Returns:
            Dict with extracted fields
        """
        if not ocr_text:
            return {}
        
        try:
            # Try LLM-based extraction first
            llm_result = self._extract_with_llm(ocr_text)
            if llm_result and len(llm_result) > 3:  # Valid result has at least a few fields
                self.logger.info(f"LLM extracted {len(llm_result)} fields")
                return llm_result
        except Exception as e:
            self.logger.error(f"LLM extraction failed: {e}")
        
        # Fallback to simple regex extraction
        self.logger.info("Using fallback regex extraction")
        return self._extract_with_regex_fallback(ocr_text)
    
    def _extract_with_llm(self, ocr_text: str) -> Dict[str, Any]:
        """Extract fields using Ollama LLM."""
        prompt = self._create_extraction_prompt(ocr_text)
        
        try:
            start_time = time.time()
            
            response = self.ollama_client.chat(
                model=self.model_name,
                messages=[
                    {
                        'role': 'system',
                        'content': 'You are an expert invoice data extraction AI. Extract structured data from OCR text and return valid JSON only.'
                    },
                    {
                        'role': 'user', 
                        'content': prompt
                    }
                ],
                options={
                    'temperature': 0.1,  # Low temperature for consistent extraction
                    'top_p': 0.9,
                    'num_predict': 500  # Limit response length
                }
            )
            
            processing_time = time.time() - start_time
            self.logger.info(f"LLM processing took {processing_time:.2f}s")
            
            # Extract JSON from response
            response_text = response['message']['content'].strip()
            
            # Find JSON in response (handle cases where LLM adds explanation)
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(0)
                result = json.loads(json_text)
                
                # Validate and clean the result
                return self._validate_and_clean_result(result)
            else:
                self.logger.error("No JSON found in LLM response")
                return {}
                
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse LLM JSON response: {e}")
            return {}
        except Exception as e:
            self.logger.error(f"LLM request failed: {e}")
            return {}
    
    def _create_extraction_prompt(self, ocr_text: str) -> str:
        """Create a few-shot prompt for invoice field extraction."""
        
        # Limit OCR text length to avoid token limits
        if len(ocr_text) > 2000:
            ocr_text = ocr_text[:2000] + "..."
        
        prompt = f"""Extract structured data from this invoice OCR text. Return ONLY valid JSON with these fields:

REQUIRED OUTPUT FORMAT:
{{
  "invoice_number": "invoice number or null",
  "invoice_date": "date in MM/DD/YYYY format or null", 
  "seller_name": "seller company name or null",
  "buyer_name": "buyer/client company name or null",
  "seller_address": "seller address or null",
  "buyer_address": "buyer address or null",
  "total_amount": "final total amount as string or null",
  "currency": "USD/EUR/GBP etc or null",
  "items_count": "number of line items or null"
}}

EXAMPLES:

Example 1:
OCR: "Invoice no: 51109338 Date of issue: 04/13/2013 -- Seller: Client: Andrews, Kirby and Valdez Becker Ltd 58861 Gonzalez Prairie 8012 Stewart Summit..."
JSON: {{"invoice_number": "51109338", "invoice_date": "04/13/2013", "seller_name": "Andrews, Kirby and Valdez", "buyer_name": "Becker Ltd", "seller_address": "58861 Gonzalez Prairie", "buyer_address": "8012 Stewart Summit", "total_amount": "6204.19", "currency": "USD", "items_count": "7"}}

Example 2:
OCR: "Invoice no: 89969473 Date of issue: 10/29/2016 -- Seller: Client: Johnson-Martin Delcon, Davila and Allen 3836 Moore Ports 355 King Lake..."
JSON: {{"invoice_number": "89969473", "invoice_date": "10/29/2016", "seller_name": "Johnson-Martin", "buyer_name": "Delcon, Davila and Allen", "seller_address": "3836 Moore Ports", "buyer_address": "355 King Lake Suite 071", "total_amount": "797.91", "currency": "USD", "items_count": "5"}}

Example 3:
OCR: "Invoice no: 99314100 Date of issue: 06/25/2014 -- Seller: Client: Michael, Farrell and Lee Collins, Barrett and Schroeder 95360 Washington Inlet..."
JSON: {{"invoice_number": "99314100", "invoice_date": "06/25/2014", "seller_name": "Michael, Farrell and Lee", "buyer_name": "Collins, Barrett and Schroeder", "seller_address": "95360 Washington Inlet", "buyer_address": "2314 Beard Via", "total_amount": "6573.33", "currency": "USD", "items_count": "2"}}

PARSING RULES:
1. Seller/Client section often shows: "Seller: Client: [Company1] [Company2] [Address1] [Address2]"
2. Split company names at business suffixes (Ltd, LLC, Inc, PLC) or "and" keywords
3. First company is usually seller, second is buyer
4. Extract numerical total from SUMMARY or Total sections
5. Count items from numbered list in ITEMS section
6. Use null for missing fields, never empty strings

NOW EXTRACT FROM THIS INVOICE:
{ocr_text}

Return ONLY the JSON object:"""
        
        return prompt
    
    def _validate_and_clean_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean the LLM extraction result."""
        try:
            cleaned = {}
            
            # Define expected fields with validation
            field_validators = {
                'invoice_number': lambda x: str(x).strip() if x and str(x).strip() else None,
                'invoice_date': lambda x: str(x).strip() if x and str(x).strip() else None,
                'seller_name': lambda x: str(x).strip()[:100] if x and str(x).strip() else None,
                'buyer_name': lambda x: str(x).strip()[:100] if x and str(x).strip() else None,
                'seller_address': lambda x: str(x).strip()[:200] if x and str(x).strip() else None,
                'buyer_address': lambda x: str(x).strip()[:200] if x and str(x).strip() else None,
                'total_amount': lambda x: self._validate_amount(x),
                'currency': lambda x: str(x).upper().strip() if x and str(x).strip() else None,
                'items_count': lambda x: self._validate_integer(x)
            }
            
            # Apply validators
            for field, validator in field_validators.items():
                if field in result:
                    try:
                        cleaned_value = validator(result[field])
                        if cleaned_value is not None:
                            cleaned[field] = cleaned_value
                    except Exception as e:
                        self.logger.warning(f"Failed to validate field {field}: {e}")
            
            return cleaned
            
        except Exception as e:
            self.logger.error(f"Result validation failed: {e}")
            return result  # Return original if validation fails
    
    def _validate_amount(self, amount: Any) -> Optional[str]:
        """Validate and format amount field."""
        if not amount:
            return None
        
        amount_str = str(amount).strip()
        if not amount_str or amount_str.lower() == 'null':
            return None
        
        # Remove currency symbols and clean up
        amount_str = re.sub(r'[^\d.,]', '', amount_str)
        if not amount_str:
            return None
        
        # Handle European format (comma as decimal)
        if amount_str.count(',') == 1 and amount_str.count('.') == 0:
            amount_str = amount_str.replace(',', '.')
        elif amount_str.count(',') > 1:
            # Multiple commas - probably thousands separators
            amount_str = amount_str.replace(',', '')
        
        try:
            amount_val = float(amount_str)
            if 0.01 <= amount_val <= 10000000:  # Reasonable range
                return f"{amount_val:.2f}"
        except ValueError:
            pass
        
        return None
    
    def _validate_integer(self, value: Any) -> Optional[str]:
        """Validate integer field."""
        if not value:
            return None
        
        try:
            int_val = int(float(str(value)))
            if 0 <= int_val <= 1000:  # Reasonable range for item count
                return str(int_val)
        except (ValueError, TypeError):
            pass
        
        return None
    
    def _extract_with_regex_fallback(self, ocr_text: str) -> Dict[str, Any]:
        """
        Simple regex fallback when LLM is unavailable.
        Basic extraction with minimal regex patterns.
        """
        fields = {}
        text = ocr_text
        
        try:
            # Extract invoice number
            invoice_match = re.search(r"invoice\s*no:?\s*([A-Z0-9\-/]+)", text, re.IGNORECASE)
            if invoice_match:
                fields['invoice_number'] = invoice_match.group(1).strip()
            
            # Extract date
            date_match = re.search(r"date\s*of\s*issue:?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})", text, re.IGNORECASE)
            if date_match:
                fields['invoice_date'] = date_match.group(1).strip()
            
            # Simple seller/client extraction
            seller_client_match = re.search(r"seller:\s*client:\s*([^-]+?)(?=\s*tax\s*id:|$)", text, re.IGNORECASE)
            if seller_client_match:
                companies_text = seller_client_match.group(1).strip()
                # Simple split on "and" or company suffixes
                if ' and ' in companies_text:
                    parts = companies_text.split(' and ', 1)
                    fields['seller_name'] = parts[0].strip()[:100]
                    if len(parts) > 1:
                        fields['buyer_name'] = parts[1].strip()[:100]
            
            # Extract total amount
            total_match = re.search(r"total\s*\$?\s*([0-9,]+\.?\d{0,2})", text, re.IGNORECASE)
            if total_match:
                amount_str = total_match.group(1).replace(',', '')
                try:
                    amount_val = float(amount_str)
                    if 1.00 <= amount_val <= 10000000:
                        fields['total_amount'] = f"{amount_val:.2f}"
                except ValueError:
                    pass
            
            # Extract currency
            currency_match = re.search(r"(\$|USD|EUR|INR|GBP|€|₹|£)", text, re.IGNORECASE)
            if currency_match:
                currency_map = {'$': 'USD', '€': 'EUR', '₹': 'INR', '£': 'GBP'}
                fields['currency'] = currency_map.get(currency_match.group(1), currency_match.group(1).upper())
            
            self.logger.info(f"Regex fallback extracted {len(fields)} fields")
            return fields
            
        except Exception as e:
            self.logger.error(f"Regex fallback failed: {e}")
            return {}
    
    def format_extraction_result(self, fields: Dict[str, Any], ocr_result: Dict) -> Dict[str, Any]:
        """
        Format the final extraction result.
        
        Args:
            fields: Extracted fields
            ocr_result: OCR processing result
            
        Returns:
            Formatted result dict
        """
        return {
            'extracted_fields': fields,
            'ocr_confidence': ocr_result.get('confidence', 0),
            'ocr_method': ocr_result.get('method', 'unknown'),
            'raw_text': ocr_result.get('text', ''),
            'extraction_successful': len(fields) > 0,
            'extraction_method': 'llm' if len(fields) > 3 else 'regex_fallback'
        }
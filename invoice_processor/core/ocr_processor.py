"""
Simple OCR processor for extracting text from invoices using Tesseract.
Basic approach like the OpenCV notebook - simple and effective.
"""

import pytesseract
import cv2
import numpy as np
from PIL import Image
import fitz  # PyMuPDF
from pathlib import Path
import io
import re
from typing import Dict, List, Union
import logging
from .image_preprocessor import preprocess_image_basic


class SimpleOCRProcessor:
    """
    Simple OCR processor focused only on extracting text from invoices.
    No complex logic, just basic Tesseract OCR like the notebook.
    """
    
    def __init__(self, lang="eng+hin"):
        self.lang = lang
        self.logger = logging.getLogger(__name__)
        
        # Basic PSM candidates from notebook approach
        self.psm_candidates = [6, 4, 11, 12]  # 6=block, 4=multi-column, 11/12=sparse
    
    def ocr_text_and_conf(self, img: np.ndarray, psm: int, lang: str = "eng+hin"):
        """
        Basic OCR function like the notebook - simple and straightforward.
        Returns text, mean confidence, and config used.
        """
        cfg = f"--oem 3 --psm {psm} -l {lang}"
        
        try:
            # Get OCR data as DataFrame
            import pandas as pd
            dfx = pytesseract.image_to_data(img, config=cfg, output_type=pytesseract.Output.DATAFRAME)
            
            # Filter valid text entries
            dfx = dfx[(dfx.conf != -1) & (dfx.text.notnull())].copy()
            
            if len(dfx) == 0:
                return "", -1, cfg
            
            dfx['conf'] = dfx['conf'].astype(float)
            
            # Sort by document structure to preserve layout - simple approach
            text = " ".join(dfx.sort_values(['page_num','block_num','par_num','line_num','word_num']).text.tolist())
            
            return text, float(dfx.conf.mean()), cfg
            
        except Exception as e:
            self.logger.error(f"OCR failed with PSM {psm}: {e}")
            return "", -1, cfg
    
    def extract_text_simple(self, image: np.ndarray):
        """
        Simple text extraction using the notebook approach.
        Test different PSM modes and pick the best result.
        """
        try:
            results = []
            
            # Test each PSM candidate like in the notebook
            for psm in self.psm_candidates:
                text, conf, cfg = self.ocr_text_and_conf(image, psm, self.lang)
                results.append((psm, conf, cfg, text))
            
            if not results:
                return {
                    'text': '',
                    'confidence': 0,
                    'psm': None,
                    'method': 'no_results'
                }
            
            # Pick best by confidence like in notebook
            best = max(results, key=lambda z: z[1])
            best_psm, best_conf, best_cfg, best_text = best
            
            # Apply simple text normalization like notebook
            normalized_text = self._normalize_ocr_text(best_text)
            
            return {
                'text': normalized_text,
                'confidence': float(best_conf),
                'psm': best_psm,
                'config': best_cfg,
                'method': f'simple_psm_{best_psm}'
            }
            
        except Exception as e:
            self.logger.error(f"Simple OCR extraction failed: {e}")
            return {
                'text': '',
                'confidence': 0,
                'method': 'extraction_error',
                'error': str(e)
            }
    
    def _normalize_ocr_text(self, text: str) -> str:
        """
        Simple text normalization like the notebook.
        Fix common OCR artifacts.
        """
        if not text:
            return ""
        
        try:
            norm = text
            
            # Fix common OCR character substitutions from notebook
            norm = norm.replace("—", "-").replace("–", "-")
            norm = norm.replace("Involce", "Invoice")
            norm = norm.replace("Tas Id", "Tax Id")
            
            # Clean up whitespace like notebook
            norm = re.sub(r"[ \t]+", " ", norm)
            norm = re.sub(r"\s+\n", "\n", norm)
            
            return norm.strip()
            
        except Exception as e:
            self.logger.debug(f"Text normalization failed: {e}")
            return text
    
    def process_pdf(self, pdf_path: Path) -> Dict:
        """
        Simple PDF processing - try text extraction first, then OCR.
        """
        try:
            doc = fitz.open(pdf_path)
            
            # Try text extraction first
            extracted_text = ""
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text = page.get_text()
                if text.strip():
                    extracted_text += f"--- Page {page_num + 1} ---\n{text}\n"
            
            # Check if extracted text is useful
            if len(extracted_text.strip()) > 50:
                doc.close()
                return {
                    'text': extracted_text.strip(),
                    'confidence': 95.0,
                    'method': 'pdf_text_extraction',
                    'source': str(pdf_path)
                }
            
            # Fallback to OCR
            self.logger.info(f"Using OCR for PDF: {pdf_path.name}")
            
            combined_text = ""
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                
                # Convert page to image
                mat = fitz.Matrix(2.0, 2.0)  # 2x zoom
                pix = page.get_pixmap(matrix=mat)
                img_data = pix.pil_tobytes(format="PNG")
                
                # Convert to numpy array
                img = Image.open(io.BytesIO(img_data))
                img_array = np.array(img)
                
                # OCR the page
                page_result = self.extract_text_simple(img_array)
                if page_result['text']:
                    combined_text += f"\n--- Page {page_num + 1} ---\n{page_result['text']}\n"
            
            doc.close()
            
            return {
                'text': combined_text.strip(),
                'confidence': 80.0,
                'method': 'pdf_ocr',
                'source': str(pdf_path)
            }
            
        except Exception as e:
            self.logger.error(f"Error processing PDF {pdf_path}: {e}")
            return {
                'text': '',
                'confidence': 0,
                'method': 'pdf_error',
                'source': str(pdf_path),
                'error': str(e)
            }
    
    def process_image(self, image_path: Path, use_preprocessing: bool = True) -> Dict:
        """
        Simple image processing - load image and run OCR.
        """
        try:
            if use_preprocessing:
                # Use basic preprocessing from image_preprocessor
                img_array = preprocess_image_basic(image_path)
            else:
                # Load raw image
                img = Image.open(image_path)
                img_array = np.array(img)
                if len(img_array.shape) == 3:
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            
            # Run simple OCR
            result = self.extract_text_simple(img_array)
            result['method'] = f"image_{result.get('method', 'simple')}"
            result['source'] = str(image_path)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error processing image {image_path}: {e}")
            return {
                'text': '',
                'confidence': 0,
                'method': 'image_error',
                'source': str(image_path),
                'error': str(e)
            }
    
    def process_file(self, file_path: Union[str, Path], use_preprocessing: bool = True) -> Dict:
        """
        Main method to process any file - simple approach.
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            return {
                'text': '',
                'confidence': 0,
                'method': 'file_not_found',
                'source': str(file_path),
                'error': f"File not found: {file_path}"
            }
        
        if file_path.suffix.lower() == '.pdf':
            return self.process_pdf(file_path)
        elif file_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp']:
            return self.process_image(file_path, use_preprocessing=use_preprocessing)
        else:
            return {
                'text': '',
                'confidence': 0,
                'method': 'unsupported_format',
                'source': str(file_path),
                'error': f"Unsupported file format: {file_path.suffix}"
            }


# Simple function interface
def extract_text_from_invoice(file_path: Union[str, Path], 
                            lang: str = "eng+hin",
                            use_preprocessing: bool = True) -> Dict:
    """
    Simple function to extract text from invoice file.
    
    Args:
        file_path: Path to invoice file
        lang: Language for OCR (eng, hin, eng+hin)
        use_preprocessing: Whether to apply basic preprocessing
    
    Returns:
        Dict with 'text', 'confidence', 'method' and source info
    """
    processor = SimpleOCRProcessor(lang=lang)
    return processor.process_file(file_path, use_preprocessing=use_preprocessing)


# Simple batch processing
def process_invoice_batch(file_paths: List[Union[str, Path]], 
                         lang: str = "eng+hin",
                         use_preprocessing: bool = True) -> List[Dict]:
    """
    Process multiple invoice files.
    """
    processor = SimpleOCRProcessor(lang=lang)
    results = []
    
    for file_path in file_paths:
        result = processor.process_file(file_path, use_preprocessing=use_preprocessing)
        results.append(result)
    
    return results


if __name__ == "__main__":
    # Example usage like the notebook
    result = extract_text_from_invoice("invoice.pdf")
    print(f"Method: {result['method']}")
    print(f"PSM used: {result.get('psm', 'N/A')}")
    print(f"Confidence: {result['confidence']:.1f}%")
    print(f"Text length: {len(result['text'])}")
    print(f"Preview: {result['text'][:500]}")
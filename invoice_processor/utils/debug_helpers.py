"""
Debug and analysis functions for invoice processing.
"""

import yaml
import pdfplumber
from pathlib import Path
from typing import Optional
from invoice_processor.logging_config import get_logger, log_error


def debug_ocr_output(pdf_path: Path, sample_length: int = 10000) -> Optional[str]:
    """
    Extract and analyze OCR text with quality assessment
    Handles both actual PDFs and OCR text files with .pdf extension
    """
    logger = get_logger("debug")
    
    try:
        # First, try to read as a text file (OCR output)
        try:
            with open(pdf_path, 'r', encoding='utf-8') as f:
                # Try to read a small sample first to check if it's text
                sample = f.read(100)
                f.seek(0)  # Reset to beginning
                
                # Check if it looks like plain text (not binary PDF)
                if sample.startswith('%PDF'):
                    # It's a real PDF, continue to PDF processing
                    pass
                else:
                    # Check if most characters are printable (allowing newlines and tabs)
                    printable_chars = sum(1 for c in sample if c.isprintable() or c in '\n\r\t')
                    if printable_chars / len(sample) > 0.8 if sample else False:
                        logger.debug(f"Reading {pdf_path.name} as OCR text file")
                        full_text = f.read()
                        
                        # Basic quality assessment for text files
                        if full_text:
                            word_count = len(full_text.split())
                            char_count = len(full_text)
                            digit_ratio = sum(c.isdigit() for c in full_text) / char_count if char_count > 0 else 0
                            alpha_ratio = sum(c.isalpha() for c in full_text) / char_count if char_count > 0 else 0
                            
                            quality_score = min(alpha_ratio + digit_ratio * 0.5, 1.0)
                            
                            logger.info(f"OCR Quality Assessment for {pdf_path.name}:")
                            logger.info(f"  📊 Total words: {word_count}")
                            logger.info(f"  📊 Total characters: {char_count}")
                            logger.info(f"  📊 Alpha ratio: {alpha_ratio:.2f}")
                            logger.info(f"  📊 Digit ratio: {digit_ratio:.2f}")
                            logger.info(f"  📊 Quality score: {quality_score:.2f}")
                            
                            if quality_score < 0.3:
                                logger.warning(f"⚠️ LOW OCR QUALITY detected for {pdf_path.name}")
                            elif quality_score < 0.6:
                                logger.info(f"📋 MEDIUM OCR QUALITY for {pdf_path.name}")
                            else:
                                logger.info(f"✅ GOOD OCR QUALITY for {pdf_path.name}")
                        
                        logger.debug(f"OCR Text Sample from {pdf_path.name}:")
                        logger.debug("=" * 50)
                        logger.debug(full_text[:sample_length] + ("..." if len(full_text) > sample_length else ""))
                        logger.debug("=" * 50)
                        
                        return full_text
        except (UnicodeDecodeError, Exception):
            # If reading as text fails, continue to PDF reading
            pass
        
        # If it's not a text file, try to read as actual PDF
        logger.debug(f"Reading {pdf_path.name} as actual PDF file")
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            page_stats = []
            
            for page_num, page in enumerate(pdf.pages[:3]):  # First 3 pages
                page_text = page.extract_text() or ""
                full_text += f"\n--- PAGE {page_num + 1} ---\n{page_text}\n"
                
                # Calculate per-page quality metrics
                if page_text:
                    word_count = len(page_text.split())
                    char_count = len(page_text)
                    digit_ratio = sum(c.isdigit() for c in page_text) / char_count if char_count > 0 else 0
                    alpha_ratio = sum(c.isalpha() for c in page_text) / char_count if char_count > 0 else 0
                    space_ratio = page_text.count(' ') / char_count if char_count > 0 else 0
                    
                    page_stats.append({
                        'page': page_num + 1,
                        'word_count': word_count,
                        'char_count': char_count,
                        'digit_ratio': digit_ratio,
                        'alpha_ratio': alpha_ratio,
                        'space_ratio': space_ratio
                    })
            
            # Overall quality assessment
            total_words = sum(stat['word_count'] for stat in page_stats)
            total_chars = sum(stat['char_count'] for stat in page_stats)
            
            if total_chars > 0:
                avg_digit_ratio = sum(stat['digit_ratio'] for stat in page_stats) / len(page_stats)
                avg_alpha_ratio = sum(stat['alpha_ratio'] for stat in page_stats) / len(page_stats)
                
                # Quality score calculation
                quality_score = min(avg_alpha_ratio + avg_digit_ratio * 0.5, 1.0)
                
                logger.info(f"OCR Quality Assessment for {pdf_path.name}:")
                logger.info(f"  📊 Total words: {total_words}")
                logger.info(f"  📊 Total characters: {total_chars}")
                logger.info(f"  📊 Average alpha ratio: {avg_alpha_ratio:.2f}")
                logger.info(f"  📊 Average digit ratio: {avg_digit_ratio:.2f}")
                logger.info(f"  📊 Quality score: {quality_score:.2f}")
                
                # Quality-based warnings and recommendations
                if quality_score < 0.3:
                    logger.warning(f"⚠️ LOW OCR QUALITY detected for {pdf_path.name}")
                    logger.warning("💡 Recommendations:")
                    logger.warning("   - Try image preprocessing (contrast, denoising)")
                    logger.warning("   - Check if image resolution is too low")
                    logger.warning("   - Consider manual review for this document")
                elif quality_score < 0.6:
                    logger.info(f"📋 MEDIUM OCR QUALITY for {pdf_path.name}")
                    logger.info("💡 Consider template matching with lower confidence threshold")
                else:
                    logger.info(f"✅ GOOD OCR QUALITY for {pdf_path.name}")
            
            # Debug output
            logger.debug(f"OCR Text Sample from {pdf_path.name}:")
            logger.debug("=" * 50)
            logger.debug(full_text[:sample_length] + ("..." if len(full_text) > sample_length else ""))
            logger.debug("=" * 50)
            
            return full_text
            
    except Exception as e:
        # Log warning instead of error for text files that can't be read as PDFs
        logger.warning(f"Could not extract debug text from {pdf_path.name}: {e}")
        return None


def analyze_template_requirements(template_dir: Path):
    """Analyze what templates are looking for"""
    logger = get_logger("template_analysis")
    
    try:
        template_files = list(template_dir.glob("*.yml")) + list(template_dir.glob("*.yaml"))
        
        logger.info(f"Analyzing {len(template_files)} template files...")
        
        for template_file in template_files:
            try:
                with open(template_file, 'r', encoding='utf-8') as f:
                    template_data = yaml.safe_load(f)
                
                template_name = template_data.get('template_name', template_file.stem)
                issuer = template_data.get('issuer', 'Unknown')
                
                logger.info(f"Template: {template_name} (for {issuer})")
                
                # Show required keywords
                if 'keywords' in template_data:
                    keywords = template_data['keywords']
                    logger.debug(f"  Required keywords: {keywords}")
                
                # Show field patterns
                if 'fields' in template_data:
                    fields = template_data['fields']
                    logger.debug(f"  Extracts fields: {list(fields.keys())}")
                    
            except Exception as e:
                logger.warning(f"Could not analyze template {template_file.name}: {e}")
                
    except Exception as e:
        log_error(e, "Template analysis failed")

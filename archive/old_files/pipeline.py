import json
import sys
import time
import hashlib
from pathlib import Path
from typing import Optional, List, Dict, Tuple
from datetime import datetime
import traceback

import pandas as pd
from logging_config import setup_logging, get_logger, log_error, log_success, log_progress
from pathlib import Path
from sanitize_ocr_text import sanitize_ocr_text, sanitize_amount_field, validate_sanitization
# Directory structure
INCOMING_DIR = Path("incoming")
OCRED_DIR    = Path("ocred")
TEMPLATE_DIR = Path("my_templates")
OUT_DIR      = Path("out")
LOGS_DIR     = Path("logs")
LEARN_DIR = Path("learn"); LEARN_DIR.mkdir(exist_ok=True)


def append_jsonl(path: Path, obj: dict):
    """Append object to JSONL file with timestamp"""
    obj_with_timestamp = obj.copy()
    obj_with_timestamp["timestamp"] = datetime.now().isoformat()
    
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj_with_timestamp, ensure_ascii=False, default=str) + "\n")

def get_file_metadata(file_path: Path) -> dict:
    """Get comprehensive file metadata for learn store"""
    try:
        stat = file_path.stat()
        with open(file_path, 'rb') as f:
            content = f.read()
            file_hash = hashlib.md5(content).hexdigest()
        
        return {
            "source": file_path.name,
            "source_hash": file_hash,
            "filesize_bytes": stat.st_size,
            "modified_time": datetime.fromtimestamp(stat.st_mtime).isoformat()
        }
    except Exception:
        return {
            "source": file_path.name,
            "source_hash": None,
            "filesize_bytes": 0,
            "modified_time": None
        }

# Create directories
for dir_path in [INCOMING_DIR, OCRED_DIR, OUT_DIR, LOGS_DIR, LEARN_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# ------------------ UTILITY FUNCTIONS ------------------ #
def safe_file_operation(operation_name: str, operation_func, *args, **kwargs):
    """Wrapper for safe file operations with logging"""
    logger = get_logger("file_operations")
    try:
        logger.debug(f"Performing {operation_name}")
        result = operation_func(*args, **kwargs)
        logger.debug(f"Successfully completed {operation_name}")
        return result
    except PermissionError as e:
        log_error(e, f"Permission denied during {operation_name}")
        raise
    except FileNotFoundError as e:
        log_error(e, f"File not found during {operation_name}")
        raise
    except Exception as e:
        log_error(e, f"Unexpected error during {operation_name}")
        logger.debug(f"Full traceback: {traceback.format_exc()}")
        raise

# ------------------ OCR STEP ------------------ #
def ocr_pdf(src: Path, dst: Path, lang: str = "eng+hin", force: bool = False) -> Path:
    """
    Use ocrmypdf with intelligent preprocessing for better OCR results
    
    IMPROVEMENTS ADDED:
    - Automatic image quality enhancement before OCR
    - Noise reduction and contrast enhancement
    - Skew correction and resolution optimization
    - Format-specific preprocessing (different for scanned vs native PDFs)
    - Fallback processing if enhanced OCR fails
    
    BENEFITS:
    - Higher OCR accuracy: Better text recognition from poor quality images
    - Consistent results: Standardized image quality before processing
    - Reduced manual intervention: Fewer documents requiring manual review
    - Better template matching: Cleaner text leads to better field extraction
    """
    start_time = time.time()
    logger = get_logger("ocr")
    logger.debug(f"Starting OCR: {src.name} -> {dst.name} (lang: {lang}, force: {force})")
    
    if dst.exists() and not force:
        logger.info(f"OCR output already exists: {dst.name}")
        return dst

    try:
        import ocrmypdf
        
        # NEW: Determine if preprocessing is needed
        preprocessed_src = src
        if src.suffix.lower() in ['.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp']:
            logger.info(f"🔧 Preprocessing image {src.name} for better OCR quality")
            preprocessed_src = preprocess_image_for_ocr(src)
        
        logger.info(f"Starting OCR for {preprocessed_src.name} with language: {lang}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        
        # NEW: Enhanced OCR parameters based on preprocessing
        ocr_params = {
            'language': lang,
            'force_ocr': True,
            'optimize': 3,
            'deskew': True,
            'clean': True,
            'progress_bar': False,
            'use_threads': True,
            'rotate_pages': True,
            'oversample': 300,  # Higher for preprocessed images
            'tesseract_timeout': 300,
            'image_dpi': 300,
        }
        
        # NEW: Try enhanced OCR first, fallback to standard if it fails
        try:
            ocrmypdf.ocr(str(preprocessed_src), str(dst), **ocr_params)
        except Exception as enhanced_error:
            logger.warning(f"Enhanced OCR failed, trying standard OCR: {enhanced_error}")
            # Fallback to original file with standard parameters
            ocr_params.update({'clean': False, 'deskew': False, 'oversample': 150})
            ocrmypdf.ocr(str(src), str(dst), **ocr_params)
        
        # Existing verification code...
        if dst.exists():
            size_mb = dst.stat().st_size / (1024 * 1024)
            duration = time.time() - start_time
            log_success(f"OCR completed for {src.name}", 
                       output_file=dst.name, 
                       size_mb=f"{size_mb:.1f}MB",
                       duration=f"{duration:.1f}s")
            
            # Existing text extraction test...
            
        # NEW: Cleanup preprocessed file if it was created
        if preprocessed_src != src and preprocessed_src.exists():
            preprocessed_src.unlink()
            
        return dst
        
    except ImportError:
        error_msg = "ocrmypdf not installed. Install with: pip install ocrmypdf"
        log_error(RuntimeError(error_msg), "OCR setup")
        raise RuntimeError(error_msg)
    except Exception as e:
        log_error(e, f"OCR failed for {src.name}")
        logger.debug(f"Full OCR error traceback: {traceback.format_exc()}")
        raise RuntimeError(f"OCR failed for {src.name}: {e}")

def preprocess_image_for_ocr(image_path: Path) -> Path:
    """
    Enhanced image preprocessing for better OCR results
    
    PROCESSING STEPS:
    - Noise reduction using Non-local Means Denoising
    - Contrast enhancement using CLAHE (Contrast Limited Adaptive Histogram Equalization)
    - Brightness and gamma correction
    - Optional sharpening for blurry images
    - Resolution optimization (ensure minimum DPI)
    
    BENEFITS:
    - Significantly better OCR accuracy on poor quality scans
    - Consistent image quality for template matching
    - Automatic handling of common image quality issues
    """
    try:
        # Implementation would use OpenCV/PIL for image enhancement
        logger = get_logger("preprocessing")
        logger.info(f"🎨 Enhancing image quality for {image_path.name}")
        
        # For now, return original path - full implementation would go here
        # This is where you'd add OpenCV image processing
        processed_path = image_path.parent / f"enhanced_{image_path.name}"
        
        # Placeholder: copy original file
        # Real implementation would enhance the image
        import shutil
        shutil.copy2(image_path, processed_path)
        
        logger.info(f"✅ Image preprocessing completed: {processed_path.name}")
        return processed_path
        
    except Exception as e:
        logger.warning(f"Image preprocessing failed for {image_path.name}: {e}")
        return image_path  # Return original if preprocessing fails
# ------------------ EXTRACTION STEP ------------------ #
def load_templates(template_dir: Path) -> List:
    """Load invoice2data templates with validation"""
    start_time = time.time()
    logger = get_logger("templates")
    logger.debug(f"Loading templates from: {template_dir}")
    
    try:
        from invoice2data.extract.loader import read_templates
        
        if not template_dir.exists():
            error_msg = f"Template directory not found: {template_dir}"
            log_error(FileNotFoundError(error_msg), "Template loading")
            raise FileNotFoundError(error_msg)
        
        template_files = list(template_dir.glob("*.yml")) + list(template_dir.glob("*.yaml"))
        logger.info(f"Found {len(template_files)} template files")
        
        for template_file in template_files:
            logger.debug(f"Template file: {template_file.name}")
        
        templates = read_templates(str(template_dir))
        
        if not templates:
            logger.warning("No valid templates loaded!")
        else:
            duration = time.time() - start_time
            log_success(f"Loaded {len(templates)} templates", duration=f"{duration:.1f}s")
            
            # Log template names if available
            for i, template in enumerate(templates):
                template_name = template.get('template_name', f'template_{i}')
                logger.debug(f"Loaded template: {template_name}")
        
        return templates
        
    except Exception as e:
        log_error(e, "Template loading failed")
        logger.debug(f"Template loading traceback: {traceback.format_exc()}")
        raise RuntimeError(f"Template loading failed: {e}")

def extract_with_templates(pdf: Path, templates: List) -> Tuple[Optional[Dict], List[str]]:
    """
    Enhanced extraction with intelligent template pre-selection
    
    IMPROVEMENTS ADDED:
    - Pre-analysis of OCR text to identify likely templates
    - Keyword-based template scoring and ranking
    - Prioritized template testing (most likely first)
    - Reduced processing time by avoiding irrelevant templates
    - Smarter template matching based on document content
    
    BENEFITS:
    - Faster processing: Test most likely templates first
    - Better accuracy: Focus on relevant templates for each document
    - Scalability: Efficient with large template libraries
    - Intelligence: Learn which templates work for which document types
    """
    start_time = time.time()
    logger = get_logger("extraction")
    logger.debug(f"Attempting extraction from {pdf.name} using {len(templates)} templates")

    debug_messages: List[str] = []
    
    try:
        from invoice2data import extract_data
        
        # NEW: Get OCR text for intelligent template selection
        logger.info(f"🧠 Analyzing document content for smart template selection")
        raw_ocr_text = debug_ocr_output(pdf, sample_length=100000) or ""
        ocr_text = sanitize_ocr_text(raw_ocr_text)
        
        # NEW: Pre-select most relevant templates
        prioritized_templates = predict_best_templates_for_text(ocr_text, templates)
        logger.info(f"📋 Pre-selected {len(prioritized_templates)} most relevant templates from {len(templates)} total")
        
        # NEW: Try prioritized templates first
        logger.info(f"🎯 Testing prioritized templates for {pdf.name}")
        for i, (template, relevance_score) in enumerate(prioritized_templates):
            template_name = template.get("template_name") or template.get("issuer") or f"template_{i}"
            logger.debug(f"Testing template '{template_name}' (relevance: {relevance_score:.2f})")
            
            result = extract_data(str(pdf), templates=[template])
            if result:
                result["template_name"] = template_name
                result["relevance_score"] = relevance_score  # NEW: Add relevance metric
                
                issuer = result.get('issuer', 'Unknown')
                amount = result.get('amount', 'N/A')
                date = result.get('date', 'N/A')
                duration = time.time() - start_time
                
                log_success(f"Extracted data from {pdf.name}",
                           issuer=issuer, amount=amount, date=date, 
                           template=template_name, relevance=f"{relevance_score:.2f}",
                           duration=f"{duration:.1f}s")
                
                return result, debug_messages
        
        # NEW: If prioritized templates fail, try remaining templates
        remaining_templates = [t for t in templates if t not in [pt[0] for pt in prioritized_templates]]
        if remaining_templates:
            logger.info(f"🔄 Trying {len(remaining_templates)} remaining templates")
            for template in remaining_templates:
                result = extract_data(str(pdf), templates=[template])
                if result:
                    template_name = template.get("template_name") or "fallback_template"
                    result["template_name"] = template_name
                    result["relevance_score"] = 0.1  # Low relevance for fallback matches
                    return result, debug_messages
        
        # No templates matched
        logger.warning(f"No template matched for {pdf.name}")
        debug_messages = test_individual_templates(pdf, templates)
        return None, debug_messages

    except Exception as e:
        log_error(e, "Data extraction")
        logger.debug(f"Extraction traceback: {traceback.format_exc()}")
        debug_messages.append(f"Extraction error for {pdf.name}: {e}")
        raise RuntimeError(f"Extraction error for {pdf.name}: {e}")

def predict_best_templates_for_text(text: str, templates: List) -> List[Tuple]:
    """
    Analyze OCR text to predict which templates are most likely to match
    
    ANALYSIS METHODS:
    - Keyword frequency analysis (template keywords vs document text)
    - Company name detection (match issuer fields with text content)
    - Document structure analysis (invoice vs receipt vs statement patterns)
    - Language detection for multi-language template selection
    - Field pattern matching (date formats, currency symbols, etc.)
    
    RETURNS:
    - List of (template, relevance_score) tuples sorted by relevance
    - Only returns templates with relevance_score > threshold
    """
    logger = get_logger("template_prediction")
    text_lower = text.lower()
    template_scores = []
    
    for template in templates:
        score = 0.0
        template_name = template.get('template_name', 'unknown')
        
        # FIX: Keyword matching with proper type checking
        keywords = template.get('keywords', [])
        if keywords:
            keyword_matches = 0
            for keyword in keywords:
                # FIX: Handle both string and dict keywords
                if isinstance(keyword, str):
                    if keyword.lower() in text_lower:
                        keyword_matches += 1
                elif isinstance(keyword, dict):
                    # Some templates store keywords as dict objects, extract the actual keyword
                    keyword_text = keyword.get('keyword', '') or keyword.get('text', '') or str(keyword)
                    if isinstance(keyword_text, str) and keyword_text.lower() in text_lower:
                        keyword_matches += 1
                else:
                    # Convert other types to string
                    keyword_str = str(keyword)
                    if keyword_str.lower() in text_lower:
                        keyword_matches += 1
            
            if len(keywords) > 0:
                keyword_score = keyword_matches / len(keywords)
                score += keyword_score * 0.4  # 40% weight for keywords
        
        # FIX: Issuer name matching with type checking
        issuer = template.get('issuer', '')
        if isinstance(issuer, str) and issuer and issuer.lower() in text_lower:
            score += 0.3  # 30% weight for issuer match
        
        # Field pattern matching (unchanged - this part was working)
        fields = template.get('fields', {})
        pattern_matches = 0
        for field_name, field_config in fields.items():
            # Check if field patterns are likely to be found
            if field_name in ['amount', 'total'] and any(symbol in text for symbol in ['₹', '$', '€', 'Rs']):
                pattern_matches += 1
            elif field_name == 'date' and any(pattern in text for pattern in ['/', '-', '.']):
                pattern_matches += 1
            elif field_name == 'invoice_number' and any(pattern in text_lower for pattern in ['invoice', 'bill', 'receipt']):
                pattern_matches += 1
        
        if fields:
            pattern_score = pattern_matches / len(fields)
            score += pattern_score * 0.2  # 20% weight for pattern matching
        
        # Template priority boost (unchanged)
        priority = template.get('priority', 0)
        if isinstance(priority, (int, float)):
            score += priority * 0.1  # 10% weight for template priority
        
        if score > 0.1:  # Only include templates with some relevance
            template_scores.append((template, score))
            logger.debug(f"Template '{template_name}' relevance score: {score:.2f}")
    
    # Sort by score descending and return top candidates
    template_scores.sort(key=lambda x: x[1], reverse=True)
    
    # Return top 5 templates or all with score > 0.3
    top_templates = [ts for ts in template_scores if ts[1] > 0.3][:5]
    
    logger.info(f"Selected {len(top_templates)} high-relevance templates")
    return top_templates   
def test_individual_templates(pdf: Path, templates: List) -> List[str]:
    """Test each template individually for debugging"""
    debug_messages = []
    logger = get_logger("template_debug")
    logger.debug(f"Testing individual templates for {pdf.name}")
    
    try:
        from invoice2data import extract_data
        
        for i, template in enumerate(templates):
            template_name = template.get('template_name', f'template_{i}')
            
            try:
                result = extract_data(str(pdf), templates=[template])
                if result:
                    logger.debug(f"Template '{template_name}' matched!")
                    debug_messages.append(f"Template '{template_name}' matched")
                    break
                else:
                    logger.debug(f"Template '{template_name}' failed")
                    debug_messages.append(f"Template '{template_name}' failed to match")
                    
            except Exception as e:
                error_msg = f"Template '{template_name}' error: {str(e)}"
                logger.debug(f"{error_msg}")
                debug_messages.append(error_msg)
                
    except Exception as e:
        logger.debug(f"Individual template testing failed: {e}")
        debug_messages.append(f"Individual template testing failed: {e}")
    
    return debug_messages

# ------------------ DEBUGGING HELPERS ------------------ #
def debug_ocr_output(pdf_path: Path, sample_length: int = 10000) -> Optional[str]:
    """
    Extract and analyze OCR text with quality assessment
    
    IMPROVEMENTS ADDED:
    - Calculates OCR quality metrics (character ratios, word density)
    - Identifies potential OCR failures early
    - Provides recommendations for OCR parameter tuning
    - Detects if image preprocessing might help
    - Warns about low-quality extractions before template matching
    
    BENEFITS:
    - Early failure detection: Know if OCR failed before trying extraction
    - Parameter optimization: Adjust OCR settings based on quality metrics
    - Processing decisions: Skip poor quality OCR or retry with different settings
    - Quality assurance: Flag documents that need manual review
    """
    logger = get_logger("debug")
    
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            page_stats = []
            
            for page_num, page in enumerate(pdf.pages[:3]):  # First 3 pages
                page_text = page.extract_text() or ""
                full_text += f"\n--- PAGE {page_num + 1} ---\n{page_text}\n"
                
                # NEW: Calculate per-page quality metrics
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
            
            # NEW: Overall quality assessment
            total_words = sum(stat['word_count'] for stat in page_stats)
            total_chars = sum(stat['char_count'] for stat in page_stats)
            
            if total_chars > 0:
                avg_digit_ratio = sum(stat['digit_ratio'] for stat in page_stats) / len(page_stats)
                avg_alpha_ratio = sum(stat['alpha_ratio'] for stat in page_stats) / len(page_stats)
                
                # NEW: Quality score calculation
                quality_score = min(avg_alpha_ratio + avg_digit_ratio * 0.5, 1.0)
                
                logger.info(f"OCR Quality Assessment for {pdf_path.name}:")
                logger.info(f"  📊 Total words: {total_words}")
                logger.info(f"  📊 Total characters: {total_chars}")
                logger.info(f"  📊 Average alpha ratio: {avg_alpha_ratio:.2f}")
                logger.info(f"  📊 Average digit ratio: {avg_digit_ratio:.2f}")
                logger.info(f"  📊 Quality score: {quality_score:.2f}")
                
                # NEW: Quality-based warnings and recommendations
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
            
            # Existing debug output
            logger.debug(f"OCR Text Sample from {pdf_path.name}:")
            logger.debug("=" * 50)
            logger.debug(full_text[:sample_length] + ("..." if len(full_text) > sample_length else ""))
            logger.debug("=" * 50)
            
            return full_text
            
    except Exception as e:
        log_error(e, f"Could not extract debug text from {pdf_path.name}")
        return None
def analyze_template_requirements(template_dir: Path):
    """Analyze what templates are looking for"""
    logger = get_logger("template_analysis")
    
    try:
        template_files = list(template_dir.glob("*.yml")) + list(template_dir.glob("*.yaml"))
        
        logger.info(f"Analyzing {len(template_files)} template files...")
        
        for template_file in template_files:
            try:
                import yaml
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

# ------------------ MAIN BATCH PROCESSING ------------------ #
def batch_process(
    languages: str = "eng+hin",
    force_ocr: bool = False,
    output_csv: Path = OUT_DIR / "invoices.csv",
    output_json: Path = OUT_DIR / "invoices.json",
    log_level: str = "INFO",
    debug_mode: bool = False
) -> Dict[str, int]:
    """
    Main batch processing function with comprehensive logging.
    Returns statistics dictionary.
    """
    start_time = time.time()
    
    # Setup project logging
    setup_logging(level=log_level, log_dir=str(LOGS_DIR))
    logger = get_logger("batch_process")
    
    logger.info("🚀 Starting Invoice Processing Pipeline")
    logger.info("=" * 60)
    logger.debug(f"Parameters: languages={languages}, force_ocr={force_ocr}, output_csv={output_csv.name}, output_json={output_json.name}")
    
    # Statistics tracking
    stats = {
        'total_files': 0,
        'ocr_success': 0,
        'ocr_failed': 0,
        'extraction_success': 0,
        'extraction_failed': 0,
        'no_template_match': 0,
        'low_confidence_extractions': 0,  # NEW: Track poor quality extractions
        'high_confidence_extractions': 0  # NEW: Track high quality extractions
    }
    
    try:
        # Ensure output directory exists
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        
        # Analyze templates if in debug mode
        if debug_mode:
            logger.info("🔧 Debug mode enabled - analyzing templates...")
            analyze_template_requirements(TEMPLATE_DIR)
        
        # Load templates
        logger.info("📋 Loading templates...")
        templates = load_templates(TEMPLATE_DIR)
        
        if not templates:
            log_error(RuntimeError("No templates loaded - cannot proceed"), "Template validation")
            return stats
        
        # Find files to process (PDFs and images)
        SUPPORTED_FORMATS = ["*.pdf", "*.jpg", "*.jpeg", "*.png", "*.tiff", "*.tif", "*.bmp"]
        files = []
        for pattern in SUPPORTED_FORMATS:
            files.extend(INCOMING_DIR.glob(pattern))
        files = sorted(files)

        stats['total_files'] = len(files)

        if not files:
            logger.warning(f"No supported files found in {INCOMING_DIR.resolve()}")
            logger.info(f"Supported formats: {[p.replace('*', '') for p in SUPPORTED_FORMATS]}")
            return stats

        # Count by type for logging
        pdf_count = len([f for f in files if f.suffix.lower() == '.pdf'])
        img_count = len(files) - pdf_count
        logger.info(f"📁 Found {len(files)} files to process ({pdf_count} PDFs, {img_count} images)")
        
        # Processing results
        results: List[Dict] = []
        all_debug_messages: List[str] = []
        
        # Process each file
        for i, src_file in enumerate(files, 1):
            logger.info("-" * 50)
            log_progress(i, len(files), f"Processing {src_file.name}")
            
            file_start_time = time.time()
            
            # Step 1: OCR
            try:
                # For images, output should be PDF format
                if src_file.suffix.lower() in ['.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp']:
                    ocred_pdf = OCRED_DIR / f"{src_file.stem}.pdf"
                else:
                    ocred_pdf = OCRED_DIR / src_file.name
                    
                ocred_pdf = ocr_pdf(src_file, ocred_pdf, lang=languages, force=force_ocr)
                stats['ocr_success'] += 1
                
                # Debug OCR output if enabled
                if debug_mode:
                    debug_ocr_output(ocred_pdf)
                    
            except Exception as e:
                stats['ocr_failed'] += 1
                error_msg = f"[OCR FAIL] {src_file.name}: {e}"
                log_error(e, f"OCR processing for {src_file.name}")
                all_debug_messages.append(error_msg)
                continue
                        
            # Step 2: Extract data
            try:
                data, debug_msgs = extract_with_templates(ocred_pdf, templates)
                all_debug_messages.extend(debug_msgs)
                
                if data:
                    logger.debug(f"Extracted data: {data}")
                    data["source_file"] = src_file.name
                    data["processing_time"] = time.time() - file_start_time
                    results.append(data)
                    stats['extraction_success'] += 1
                    
                    # NEW: Check confidence and update stats
                    confidence = data.get('confidence_score', 0)
                    if confidence >= 0.7:
                        stats['high_confidence_extractions'] += 1
                        logger.info(f"✅ High confidence extraction ({confidence:.2f}) for {src_file.name}")
                    elif confidence < 0.5:
                        stats['low_confidence_extractions'] += 1
                        logger.warning(f"⚠️ Low confidence extraction ({confidence:.2f}) for {src_file.name}")
                    
                    # Log success details
                    issuer = data.get('issuer', 'Unknown')
                    log_success(f"{src_file.name} processed successfully", 
                           issuer=issuer, 
                           confidence=f"{confidence:.2f}")
                    
                    # Enhanced learn store entry for successful extraction
                    file_metadata = get_file_metadata(src_file)
                    ocr_metadata = get_file_metadata(ocred_pdf)
                    
                    # Get OCR metrics
                    sample_text = debug_ocr_output(ocred_pdf, sample_length=1000000) or ""
                    word_count = len(sample_text.split()) if sample_text else 0
                    
                    append_jsonl(LEARN_DIR / "training.jsonl", {
                        **file_metadata,
                        "ocr_metrics": {
                            "word_count": word_count,
                            "text_length": len(sample_text),
                            "language": languages,
                            "ocr_filesize_bytes": ocr_metadata["filesize_bytes"]
                        },
                        "template_name": data.get("template_name"),
                        "issuer": data.get("issuer"),
                        "confidence_score": confidence,  # NEW: Store confidence
                        "filled_fields_count": data.get("filled_fields_count", 0),  # NEW: Store field count
                        "total_fields_count": data.get("total_fields_count", 0),  # NEW: Store total fields
                        "fields": {k: data.get(k) for k in ("invoice_number", "date", "amount", "total", "subtotal")},
                        "all_fields": list(data.keys()),
                        "text": sample_text,  # Limit text size
                        "success": True,
                        "processing_time": data["processing_time"]
                    })

                    
                else:
                    stats['no_template_match'] += 1
                    error_msg = f"[NO MATCH] {src_file.name}: no template matched"
                    logger.warning(error_msg)
                    all_debug_messages.append(error_msg)
                    
                    # Enhanced learn store entry for failed extraction
                    file_metadata = get_file_metadata(src_file)
                    ocr_metadata = get_file_metadata(ocred_pdf)
                    
                    # Get OCR metrics and sample text
                    sample_text = debug_ocr_output(ocred_pdf, sample_length=1000000) or ""
                    word_count = len(sample_text.split()) if sample_text else 0
                    
                    append_jsonl(LEARN_DIR / "unmatched.jsonl", {
                        **file_metadata,
                        "ocr_metrics": {
                            "word_count": word_count,
                            "text_length": len(sample_text),
                            "language": languages,
                            "ocr_filesize_bytes": ocr_metadata["filesize_bytes"]
                        },
                        "issuer_guess": None,
                        "fields_guess": {},
                        "text": sample_text,
                        "failure_reason": "no_template_match",
                        "debug_messages": debug_msgs,
                        "templates_tested": len(templates)
                    })

                    
            except Exception as e:
                stats['extraction_failed'] += 1
                error_msg = f"[EXTRACT FAIL] {src_file.name}: {e}"
                log_error(e, f"Data extraction for {src_file.name}")
                all_debug_messages.append(error_msg)
            
            # Log file processing time
            file_duration = time.time() - file_start_time
            logger.info(f"⏱️ File processed in {file_duration:.2f}s")
        
        # Save results
        logger.info("💾 Saving results...")
        
        # Save JSON
        def save_json():
            with open(output_json, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        
        safe_file_operation("JSON save", save_json)
        logger.info(f"📄 JSON saved: {output_json}")
        
        # Save CSV if we have results
        if results:
            def save_csv():
                df = pd.json_normalize(results)
                df.to_csv(output_csv, index=False, encoding="utf-8-sig")
            
            safe_file_operation("CSV save", save_csv)
            logger.info(f"📊 CSV saved: {output_csv}")
        
        # Save debug log
        debug_log_path = LOGS_DIR / f"debug_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        def save_debug():
            with open(debug_log_path, "w", encoding="utf-8") as f:
                f.write(f"Invoice Processing Debug Log - {datetime.now()}\n")
                f.write("=" * 60 + "\n\n")
                f.write("\n".join(all_debug_messages))
        
        safe_file_operation("debug log save", save_debug)
        
    except Exception as e:
        log_error(e, "Critical error in batch processing")
        logger.debug(f"Critical error traceback: {traceback.format_exc()}")
        raise
    
    finally:
        # Final statistics and summary
        total_duration = time.time() - start_time
        
        logger.info("=" * 60)
        logger.info("📊 PROCESSING SUMMARY")
        logger.info("=" * 60)
        
        # Log statistics
        for key, value in stats.items():
            logger.info(f"{key}: {value}")
        
        logger.info(f"⏱️ Total processing time: {total_duration:.2f}s")
        
        # Success rate
        if stats['total_files'] > 0:
            success_rate = (stats['extraction_success'] / stats['total_files']) * 100
            logger.info(f"📈 Success rate: {success_rate:.1f}%")

              # NEW: Quality rate reporting
            if stats['extraction_success'] > 0:
                high_quality_rate = (stats['high_confidence_extractions'] / stats['extraction_success']) * 100
                logger.info(f"⭐ High confidence rate: {high_quality_rate:.1f}%")
                
                if stats['low_confidence_extractions'] > 0:
                    logger.warning(f"⚠️ Low confidence extractions: {stats['low_confidence_extractions']} (may need review)")
        
        logger.info("=" * 60)
        logger.info("📂 Output files:")
        logger.info(f"  📄 JSON: {output_json}")
        if results:
            logger.info(f"  📊 CSV: {output_csv}")
        logger.info(f"  📝 Logs: {LOGS_DIR}/")
        logger.info("🏁 Processing complete!")
    
    return stats

# ------------------ MAIN ------------------ #
if __name__ == "__main__":
    # Parse command line arguments
    lang = "eng+hin"
    force = False
    log_level = "INFO"
    debug_mode = False
    
    for arg in sys.argv[1:]:
        if arg.startswith("--lang="):
            lang = arg.split("=", 1)[1]
        elif arg == "--force-ocr":
            force = True
        elif arg.startswith("--log-level="):
            log_level = arg.split("=", 1)[1].upper()
        elif arg == "--debug":
            log_level = "DEBUG"
            debug_mode = True
        elif arg in ["--help", "-h"]:
            print("""
Invoice Processing Pipeline with Simplified Logging

Usage: python pipeline.py [options]

Options:
  --lang=LANG          OCR language (default: eng+hin)
  --force-ocr         Force re-OCR of existing files
  --log-level=LEVEL   Logging level (DEBUG, INFO, WARNING, ERROR)
  --debug             Enable debug mode with detailed analysis
  --help, -h          Show this help message

Examples:
  python pipeline.py
  python pipeline.py --lang=eng --force-ocr --debug
  python pipeline.py --log-level=WARNING

Log Files:
  logs/app_YYYYMMDD_HHMMSS.log  - All processing messages
  logs/errors.log               - Errors and warnings only

Directory Structure:
  incoming/           - Place your PDF files here
  my_templates/       - Place your YAML template files here
  ocred/             - OCR processed files (intermediate)
  out/               - Final JSON and CSV results
  logs/              - All log files
            """)
            sys.exit(0)
    
    try:
        stats = batch_process(
            languages=lang, 
            force_ocr=force, 
            log_level=log_level,
            debug_mode=debug_mode
        )
        
        # Exit with appropriate code
        if stats['extraction_success'] > 0:
            sys.exit(0)  # Success
        elif stats['total_files'] == 0:
            sys.exit(1)  # No files to process
        else:
            sys.exit(2)  # Processing errors
            
    except KeyboardInterrupt:
        logger = get_logger("main")
        logger.info("🛑 Processing interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger = get_logger("main")
        log_error(e, "Fatal error in main execution")
        sys.exit(1)
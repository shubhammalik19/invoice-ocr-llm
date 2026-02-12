"""
Enhanced batch processing workflow for transport invoice processing with item-level extraction.
"""

import json
import sys
import time
import traceback
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime

from invoice_processor.logging_config import setup_logging, get_logger, log_error, log_success, log_progress
from ..config.settings import *
from ..utils.file_operations import append_jsonl, get_file_metadata, safe_file_operation
from ..utils.debug_helpers import debug_ocr_output, analyze_template_requirements
from .ocr_processor import extract_text_from_invoice
from .extractor import extract_from_invoice_file, extract_data_from_text


def structure_transport_data(raw_data: Dict) -> Dict:
    """
    Structure extracted data for transport API consumption
    """
    # Extract fields from simple extractor format
    extracted_fields = raw_data.get('extracted_fields', {})
    
    structured = {
        "document_info": {
            "invoice_number": extracted_fields.get("invoice_number"),
            "date": extracted_fields.get("invoice_date"),
            "document_type": "Transport Invoice",
            "currency": extracted_fields.get("currency", "USD"),
            "source_file": raw_data.get("source_file"),
            "processing_time": 0,
            "confidence_score": raw_data.get("ocr_confidence", 0)
        },
        
        "seller": {
            "name": extracted_fields.get("seller_name"),
            "address": "",  # Not extracted by simple approach
            "tax_id": extracted_fields.get("seller_tax_id"),
            "iban": extracted_fields.get("seller_iban")
        },
        
        "client": {
            "name": extracted_fields.get("buyer_name"),
            "address": "",  # Not extracted by simple approach
            "tax_id": ""  # Not extracted by simple approach
        },
        
        "items": [],  # Simple approach doesn't extract items
        
        "totals": {
            "net_total": None,
            "vat_total": None,
            "gross_total": None,
            "final_amount": extracted_fields.get("total_amount")
        },
        
        "metadata": {
            "template_used": "simple_extraction",
            "extraction_timestamp": datetime.now().isoformat(),
            "fields_extracted": len(extracted_fields)
        }
    }
    
    return structured


def validate_transport_data(data: Dict) -> Dict:
    """
    Validate extracted transport data including Indian tax compliance
    """
    validation_result = {
        "is_valid": True,
        "errors": [],
        "warnings": [],
        "completeness_score": 0,
        "quality_score": 0,
        "tax_compliance": {
            "gst_compliant": False,
            "tds_compliant": False,
            "gstin_valid": False
        }
    }
    
    # Required fields validation
    required_fields = {
        "invoice_number": data["document_info"].get("invoice_number"),
        "date": data["document_info"].get("date"),
        "seller_name": data["seller"].get("name"),
        "client_name": data["client"].get("name"),
        "final_amount": data["totals"].get("final_amount")
    }
    
    missing_required = [field for field, value in required_fields.items() if not value]
    if missing_required:
        validation_result["errors"].extend([f"Missing required field: {field}" for field in missing_required])
        validation_result["is_valid"] = False
    
    # Tax compliance validation
    tax_details = data.get("tax_details", {})
    
    # GST validation
    gst_data = tax_details.get("gst", {})
    if any(gst_data.values()):
        validation_result["tax_compliance"]["gst_compliant"] = True
        
    # GSTIN validation (basic format check)
    seller_gstin = data["seller"].get("gstin")
    client_gstin = data["client"].get("gstin")
    if seller_gstin and len(seller_gstin) == 15:
        validation_result["tax_compliance"]["gstin_valid"] = True
    elif client_gstin and len(client_gstin) == 15:
        validation_result["tax_compliance"]["gstin_valid"] = True
    
    # TDS validation
    tds_data = tax_details.get("tds", {})
    if tds_data.get("tds_amount"):
        validation_result["tax_compliance"]["tds_compliant"] = True
    
    # Optional but important fields
    important_fields = {
        "seller_address": data["seller"].get("address"),
        "client_address": data["client"].get("address"),
        "net_total": data["totals"].get("net_total"),
        "items": data.get("items", []),
        "gst_amount": gst_data.get("total_gst") or gst_data.get("cgst_amount") or gst_data.get("igst_amount")
    }
    
    missing_important = [field for field, value in important_fields.items() if not value]
    if missing_important:
        validation_result["warnings"].extend([f"Missing important field: {field}" for field in missing_important])
    
    # Tax compliance warnings
    if not validation_result["tax_compliance"]["gst_compliant"]:
        validation_result["warnings"].append("No GST information found")
    if not validation_result["tax_compliance"]["gstin_valid"]:
        validation_result["warnings"].append("No valid GSTIN found")
    
    # Calculate completeness score
    all_fields = len(required_fields) + len(important_fields)
    filled_fields = len([v for v in {**required_fields, **important_fields}.values() if v])
    validation_result["completeness_score"] = (filled_fields / all_fields) * 100 if all_fields > 0 else 0
    
    # Calculate quality score based on confidence, completeness, and tax compliance
    confidence = data["document_info"].get("confidence_score", 0)
    tax_score = sum(validation_result["tax_compliance"].values()) / 3 * 100  # Average of tax compliance flags
    validation_result["quality_score"] = (confidence * 0.4) + (validation_result["completeness_score"] * 0.4) + (tax_score * 0.2)
    
    return validation_result


def batch_process(
    languages: str = "eng+hin",
    force_ocr: bool = False,
    output_csv: Path = OUT_DIR / "transport_invoices.csv",
    output_json: Path = OUT_DIR / "transport_invoices.json",
    transport_api_json: Path = OUT_DIR / "transport_api_data.json",
    log_level: str = "INFO",
    debug_mode: bool = False
) -> Dict[str, int]:
    """
    Enhanced batch processing function for transport invoice processing.
    Returns statistics dictionary.
    """
    start_time = time.time()
    
    # Setup project logging
    setup_logging(level=log_level, log_dir=str(LOGS_DIR))
    logger = get_logger("transport_batch_process")
    
    logger.info("🚚 Starting Transport Invoice Processing Pipeline")
    logger.info("=" * 60)
    logger.debug(f"Parameters: languages={languages}, force_ocr={force_ocr}")
    
    # Initialize processing results before try block to avoid NameError
    raw_results: List[Dict] = []
    structured_results: List[Dict] = []
    transport_api_data: List[Dict] = []
    all_debug_messages: List[str] = []
    
    # Enhanced statistics tracking
    stats = {
        'total_files': 0,
        'ocr_success': 0,
        'ocr_failed': 0,
        'extraction_success': 0,
        'extraction_failed': 0,
        'no_template_match': 0,
        'low_confidence_extractions': 0,
        'high_confidence_extractions': 0,
        'valid_transport_data': 0,
        'invalid_transport_data': 0,
        'items_extracted': 0,
        'seller_data_extracted': 0,
        'client_data_extracted': 0
    }
    
    try:
        # Ensure output directory exists
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        
        # Analyze templates if in debug mode
        if debug_mode:
            logger.info("🔧 Debug mode enabled - analyzing templates...")
            analyze_template_requirements(TEMPLATE_DIR)
        
        # Load fuzzy patterns (replaces old template loading)
        logger.info("🧠 Loading fuzzy extraction patterns...")
        # Simple extraction approach - no template loading needed
        logger.info("Using simple extraction approach")
        
        # No template validation needed for simple approach
        
        # Find files to process
        SUPPORTED_FORMATS = ["*.pdf", "*.jpg", "*.jpeg", "*.png"]
        files = []
        for pattern in SUPPORTED_FORMATS:
            files.extend(INCOMING_DIR.glob(pattern))
        files = sorted(files)

        stats['total_files'] = len(files)

        if not files:
            logger.warning(f"No supported files found in {INCOMING_DIR.resolve()}")
            return stats

        # Count by type for logging
        pdf_count = len([f for f in files if f.suffix.lower() == '.pdf'])
        img_count = len(files) - pdf_count
        logger.info(f"📁 Found {len(files)} transport documents ({pdf_count} PDFs, {img_count} images)")
        
        # Process each file
        for i, src_file in enumerate(files, 1):
            logger.info("-" * 50)
            log_progress(i, len(files), f"Processing {src_file.name}")
            
            file_start_time = time.time()
            
            # Step 1: OCR or use existing OCR text
            try:
                # Check if OCR text already exists
                if src_file.suffix.lower() in ['.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp']:
                    ocred_file = OCRED_DIR / f"{src_file.stem}.txt"
                else:
                    ocred_file = OCRED_DIR / f"{src_file.stem}.txt"
                
                # Use existing OCR text if available and not forcing re-OCR
                if ocred_file.exists() and not force_ocr:
                    logger.info(f"📄 Using existing OCR text: {ocred_file.name}")
                    with open(ocred_file, 'r', encoding='utf-8') as f:
                        ocr_text = f.read()
                    
                    ocr_result = {
                        'text': ocr_text,
                        'confidence': 85.0,  # Default confidence for pre-processed files
                        'method': 'existing_ocr_text'
                    }
                    stats['ocr_success'] += 1
                else:
                    # Extract text using the new OCR processor
                    logger.info(f"🔍 Running OCR on: {src_file.name}")
                    ocr_result = extract_text_from_invoice(src_file, lang=languages)
                    
                    if ocr_result['text']:
                        # Save OCR text to file for future use
                        OCRED_DIR.mkdir(parents=True, exist_ok=True)
                        
                        with open(ocred_file, 'w', encoding='utf-8') as f:
                            f.write(ocr_result['text'])
                        
                        logger.info(f"💾 Saved OCR text to: {ocred_file.name}")
                        stats['ocr_success'] += 1
                    else:
                        raise Exception(f"No text extracted from {src_file.name}")
                
                ocred_pdf = ocred_file  # Use text file instead of PDF
                    
            except Exception as e:
                stats['ocr_failed'] += 1
                error_msg = f"[OCR FAIL] {src_file.name}: {e}"
                log_error(e, f"OCR processing for {src_file.name}")
                all_debug_messages.append(error_msg)
                continue
                        
            # Step 2: Extract data with simple processing
            try:
                # For already OCR'd text files, read and extract directly
                if ocred_pdf.suffix == '.txt':
                    with open(ocred_pdf, 'r', encoding='utf-8') as f:
                        ocr_text = f.read()
                    raw_data = extract_data_from_text(ocr_text, src_file.name)
                else:
                    # For PDF/image files, use file extraction
                    raw_data = extract_from_invoice_file(ocred_pdf, use_preprocessing=True)
                
                debug_msgs = []  # Simple approach doesn't have debug messages
                all_debug_messages.extend(debug_msgs)
                
                if raw_data:
                    # Add processing metadata
                    raw_data["source_file"] = src_file.name
                    raw_data["processing_time"] = time.time() - file_start_time
                    raw_results.append(raw_data)
                    
                    # Structure data for transport API
                    structured_data = structure_transport_data(raw_data)
                    structured_results.append(structured_data)
                    
                    # Validate transport data
                    validation = validate_transport_data(structured_data)
                    structured_data["validation"] = validation
                    
                    if validation["is_valid"]:
                        transport_api_data.append(structured_data)
                        stats['valid_transport_data'] += 1
                    else:
                        stats['invalid_transport_data'] += 1
                        logger.warning(f"Invalid transport data for {src_file.name}: {validation['errors']}")
                    
                    # Update detailed statistics
                    if structured_data["seller"]["name"]:
                        stats['seller_data_extracted'] += 1
                    if structured_data["client"]["name"]:
                        stats['client_data_extracted'] += 1
                    if structured_data["items"]:
                        stats['items_extracted'] += len(structured_data["items"])
                    
                    stats['extraction_success'] += 1
                    
                    # Check confidence and update stats
                    confidence = raw_data.get('confidence_score', 0)
                    if confidence >= 0.7:
                        stats['high_confidence_extractions'] += 1
                        logger.info(f"✅ High confidence extraction ({confidence:.2f}) for {src_file.name}")
                    elif confidence < 0.5:
                        stats['low_confidence_extractions'] += 1
                        logger.warning(f"⚠️ Low confidence extraction ({confidence:.2f}) for {src_file.name}")
                    
                    # Log success with transport-specific details
                    seller_name = structured_data["seller"]["name"] or "Unknown"
                    client_name = structured_data["client"]["name"] or "Unknown"
                    items_count = len(structured_data["items"])
                    
                    log_success(f"{src_file.name} processed successfully", 
                           seller=seller_name,
                           client=client_name,
                           items=f"{items_count} items",
                           confidence=f"{confidence:.2f}")
                    
                    # Enhanced learning data for transport invoices
                    file_metadata = get_file_metadata(src_file)
                    sample_text = ocr_result['text'] if ocr_result['text'] else ""
                    
                    append_jsonl(LEARN_DIR / "transport_training.jsonl", {
                        **file_metadata,
                        "structured_data": structured_data,
                        "validation": validation,
                        "template_name": raw_data.get("template_name"),
                        "text_sample": sample_text,
                        "success": True,
                        "processing_time": raw_data["processing_time"]
                    })
                    
                else:
                    stats['no_template_match'] += 1
                    error_msg = f"[NO MATCH] {src_file.name}: no template matched"
                    logger.warning(error_msg)
                    all_debug_messages.append(error_msg)
                    
                    # Store unmatched for analysis
                    file_metadata = get_file_metadata(src_file)
                    sample_text = ""
                    
                    append_jsonl(LEARN_DIR / "transport_unmatched.jsonl", {
                        **file_metadata,
                        "text_sample": sample_text,
                        "failure_reason": "no_template_match",
                        "debug_messages": debug_msgs,
                        "patterns_tested": 1  # Simple approach uses one pattern set
                    })
                    
            except Exception as e:
                stats['extraction_failed'] += 1
                error_msg = f"[EXTRACT FAIL] {src_file.name}: {e}"
                log_error(e, f"Data extraction for {src_file.name}")
                all_debug_messages.append(error_msg)
            
            # Log file processing time
            file_duration = time.time() - file_start_time
            logger.info(f"⏱️ File processed in {file_duration:.2f}s")
        
        # Save results in multiple formats
        logger.info("💾 Saving transport processing results...")
        
        # Save raw extraction results
        def save_raw_json():
            with open(output_json, "w", encoding="utf-8") as f:
                json.dump(raw_results, f, ensure_ascii=False, indent=2, default=str)
        
        safe_file_operation("Raw JSON save", save_raw_json)
        logger.info(f"📄 Raw JSON saved: {output_json}")
        
        # Save structured transport API data
        def save_transport_api():
            with open(transport_api_json, "w", encoding="utf-8") as f:
                json.dump(transport_api_data, f, ensure_ascii=False, indent=2, default=str)
        
        safe_file_operation("Transport API JSON save", save_transport_api)
        logger.info(f"🚚 Transport API JSON saved: {transport_api_json}")
        
        # Save CSV for analysis
        if structured_results:
            def save_csv():
                # Flatten structured data for CSV
                flattened_data = []
                for result in structured_results:
                    flat_row = {
                        "source_file": result["document_info"]["source_file"],
                        "invoice_number": result["document_info"]["invoice_number"],
                        "date": result["document_info"]["date"],
                        "seller_name": result["seller"]["name"],
                        "seller_address": result["seller"]["address"],
                        "client_name": result["client"]["name"],
                        "client_address": result["client"]["address"],
                        "net_total": result["totals"]["net_total"],
                        "vat_total": result["totals"]["vat_total"],
                        "gross_total": result["totals"]["gross_total"],
                        "final_amount": result["totals"]["final_amount"],
                        "items_count": len(result["items"]),
                        "confidence_score": result["document_info"]["confidence_score"],
                        "is_valid": result.get("validation", {}).get("is_valid", False),
                        "completeness_score": result.get("validation", {}).get("completeness_score", 0)
                    }
                    flattened_data.append(flat_row)
                
                df = pd.DataFrame(flattened_data)
                df.to_csv(output_csv, index=False, encoding="utf-8-sig")
            
            safe_file_operation("Transport CSV save", save_csv)
            logger.info(f"📊 Transport CSV saved: {output_csv}")
        
    except Exception as e:
        log_error(e, "Critical error in transport batch processing")
        logger.debug(f"Critical error traceback: {traceback.format_exc()}")
        raise
    
    finally:
        # Enhanced final statistics
        total_duration = time.time() - start_time
        
        logger.info("=" * 60)
        logger.info("📊 TRANSPORT PROCESSING SUMMARY")
        logger.info("=" * 60)
        
        # Log all statistics
        for key, value in stats.items():
            logger.info(f"{key}: {value}")
        
        logger.info(f"⏱️ Total processing time: {total_duration:.2f}s")
        
        # Transport-specific success rates
        if stats['total_files'] > 0:
            extraction_rate = (stats['extraction_success'] / stats['total_files']) * 100
            logger.info(f"📈 Extraction success rate: {extraction_rate:.1f}%")
            
            if stats['extraction_success'] > 0:
                validation_rate = (stats['valid_transport_data'] / stats['extraction_success']) * 100
                logger.info(f"✅ Data validation rate: {validation_rate:.1f}%")
                
                seller_rate = (stats['seller_data_extracted'] / stats['extraction_success']) * 100
                client_rate = (stats['client_data_extracted'] / stats['extraction_success']) * 100
                logger.info(f"🏢 Seller data extracted: {seller_rate:.1f}%")
                logger.info(f"👥 Client data extracted: {client_rate:.1f}%")
                logger.info(f"📦 Total items extracted: {stats['items_extracted']}")
        
        logger.info("=" * 60)
        logger.info("📂 Output files:")
        logger.info(f"  📄 Raw JSON: {output_json}")
        logger.info(f"  🚚 Transport API JSON: {transport_api_json}")
        if structured_results:
            logger.info(f"  📊 Analysis CSV: {output_csv}")
        logger.info(f"  📝 Logs: {LOGS_DIR}/")
        logger.info("🏁 Transport processing complete!")
    
    return stats
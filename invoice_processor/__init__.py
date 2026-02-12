"""
Invoice Processing Package

A comprehensive invoice processing pipeline with OCR, template matching,
and data extraction capabilities.
"""

__version__ = "1.0.0"
__author__ = "Invoice Processing Team"

from .core.batch_processor import batch_process

__all__ = ['batch_process']

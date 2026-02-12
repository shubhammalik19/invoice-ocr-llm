"""
Simple OpenCV image preprocessing for OCR - basic like the notebook.
"""

import cv2
import numpy as np
from pathlib import Path
import logging


def compute_skew_angle(img_bin):
    """
    img_bin: binary (black text on white) or white text on black is fine.
    Returns angle in degrees. Positive = clockwise to rotate back.
    """
    # Invert so text is white for morphology
    inv = 255 - img_bin

    # Emphasize long horizontal structures (text lines)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
    connected = cv2.morphologyEx(inv, cv2.MORPH_OPEN, kernel, iterations=1)

    # Hough transform to find line angles
    lines = cv2.HoughLines(connected, 1, np.pi/180, threshold=120)
    if lines is None:
        return 0.0

    angles = []
    for rho, theta in lines[:,0]:
        angle = (theta * 180/np.pi) - 90  # convert to degrees, horizontal ~ 0
        # keep only near-horizontal lines (within ~ +-30°)
        if -30 < angle < 30:
            angles.append(angle)

    if not angles:
        return 0.0

    # robust average (median) is safer than mean
    return float(np.median(angles))


def rotate_bound(image, angle_deg):
    (h, w) = image.shape[:2]
    cX, cY = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D((cX, cY), angle_deg, 1.0)

    # compute new bounds to avoid cropping
    cos = np.abs(M[0, 0])
    sin = np.abs(M[0, 1])
    nW = int((h * sin) + (w * cos))
    nH = int((h * cos) + (w * sin))

    # adjust matrix for translation
    M[0, 2] += (nW / 2) - cX
    M[1, 2] += (nH / 2) - cY

    return cv2.warpAffine(image, M, (nW, nH),
                          flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


def preprocess_image_basic(image_path: Path) -> np.ndarray:
    """
    Basic preprocessing pipeline like the notebook - simple and effective.
    
    Args:
        image_path: Path to input image
    
    Returns:
        Preprocessed image as numpy array
    """
    try:
        # Load image
        img_bgr = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if img_bgr is None:
            raise ValueError(f"Could not load image: {image_path}")
        
        # Convert to grayscale
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur (smooths small noise before thresholding)
        blur = cv2.GaussianBlur(gray, (3, 3), 0)
        
        # Detect and correct skew
        angle = compute_skew_angle(blur)
        if abs(angle) > 0.5:
            img_deskew = rotate_bound(img_bgr, -angle)
            gray = cv2.cvtColor(img_deskew, cv2.COLOR_BGR2GRAY)
            blur = cv2.GaussianBlur(gray, (3, 3), 0)
        
        # Apply adaptive thresholding
        thr_adapt = cv2.adaptiveThreshold(
            blur, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            35, 11
        )
        
        # Basic morphological cleanup
        k3 = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        clean = cv2.morphologyEx(thr_adapt, cv2.MORPH_OPEN, k3, iterations=1)
        clean = cv2.morphologyEx(clean, cv2.MORPH_CLOSE, k3, iterations=1)
        
        return clean
        
    except Exception as e:
        logging.error(f"Image preprocessing failed: {e}")
        # Return original grayscale if preprocessing fails
        img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        return img if img is not None else np.array([])


# Simple utility functions
def preprocess_image_for_ocr(image_path: Path, enable_preprocessing: bool = True) -> Path:
    """Simple function to preprocess an image for OCR."""
    return image_path  # Return original - preprocessing now done in memory


def cleanup_preprocessed_files(file_paths: list):
    """Clean up temporary preprocessed files - simplified."""
    pass  # No cleanup needed for in-memory processing
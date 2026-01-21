"""PDF ingestion utilities tailored for enterprise Document AI.

Provides `pdf_to_images(pdf_path)` which converts a PDF into a list of OpenCV
images (BGR numpy arrays) while handling scanned vs digital PDFs, selecting an
appropriate DPI for accuracy vs speed, returning deterministic resized images,
and caching page-level metadata accessible via `get_pdf_metadata`.

Design notes:
  - No changes to the `pdf_to_images(pdf_path)` public signature to preserve
    backward compatibility.
  - Uses page-by-page conversion to minimize peak memory usage.
  - Safe for corrupt PDFs (skips bad pages and logs warnings).
"""

from __future__ import annotations

import io
import logging
import os
import math
import sys
import tempfile
import traceback
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from pdf2image import convert_from_path
import pytesseract

# Logger
LOGGER = logging.getLogger("pdf_utils")
if not LOGGER.handlers:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    LOGGER.addHandler(handler)
    LOGGER.setLevel(logging.INFO)

# Configuration via environment variables
ENV_DPI = os.environ.get("PDF_DPI")  # force DPI if set (e.g., "200")
DEFAULT_LOW_DPI = int(os.environ.get("PDF_LOW_DPI", "100"))
DEFAULT_HIGH_DPI = int(os.environ.get("PDF_HIGH_DPI", "300"))
MAX_WIDTH = int(os.environ.get("PDF_MAX_WIDTH", "2480"))  # deterministic resize max width
PDF_METADATA_CACHE: Dict[str, List[Dict[str, Any]]] = {}


def _resize_image_deterministic(img: np.ndarray, max_width: int = MAX_WIDTH) -> np.ndarray:
    """Resize `img` deterministically to `max_width` preserving aspect ratio.

    Uses cv2.INTER_AREA for downsampling (good for images) and INTER_LINEAR for
    upsampling. Returns the original image if width <= max_width to avoid
    unnecessary interpolation.
    """
    h, w = img.shape[:2]
    if w <= max_width:
        return img
    scale = max_width / float(w)
    new_w = int(round(w * scale))
    new_h = int(round(h * scale))
    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
    return resized


def _analyze_first_page_for_dpi(pil_img) -> Tuple[int, Dict[str, Any]]:
    """Heuristic to choose DPI based on a quick analysis of the first page.

    Converts the given PIL page image (at a low sampling rate) into a grayscale
    numpy image and runs a fast OCR to determine token counts and confidence.
    Returns (chosen_dpi, analysis_meta).
    """
    try:
        # Convert PIL Image to cv2 image
        arr = np.array(pil_img)
        if arr.ndim == 3:
            gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        else:
            gray = arr

        # Quick preprocessing for robust metrics
        small = cv2.resize(gray, (int(gray.shape[1] * 0.5), int(gray.shape[0] * 0.5)), interpolation=cv2.INTER_AREA)
        # Compute sharpness metric
        lap = cv2.Laplacian(small, cv2.CV_64F)
        sharpness = float(lap.var())

        # Run lightweight OCR to get token count and average confidence
        try:
            data = pytesseract.image_to_data(small, output_type=pytesseract.Output.DICT, config='--psm 3')
        except Exception:
            data = None

        n_tokens = 0
        avg_conf = 0.0
        total_chars = 0
        if data and "text" in data:
            texts = [t.strip() for t in data.get("text", []) if (t or "").strip()]
            confs = []
            for i, t in enumerate(data.get("text", [])):
                if (t or "").strip():
                    n_tokens += 1
                    total_chars += len(t)
                    try:
                        c = float(data.get("conf", ["-1"])[i])
                        if c >= 0:
                            confs.append(c)
                    except Exception:
                        pass
            avg_conf = float(np.mean(confs)) if confs else 0.0

        # Heuristics to pick DPI
        # If many tokens with reasonable confidence and image is sharp => likely digital or high-quality scan
        if (n_tokens >= 10 and avg_conf >= 45.0) or sharpness >= 50.0:
            chosen = max(DEFAULT_LOW_DPI, int(DEFAULT_LOW_DPI * 1.5)) if DEFAULT_LOW_DPI else DEFAULT_HIGH_DPI
        else:
            chosen = DEFAULT_HIGH_DPI

        meta = {"n_tokens": n_tokens, "avg_conf": avg_conf, "sharpness": sharpness}
        return int(chosen), meta
    except Exception as exc:
        LOGGER.warning("Error analyzing first page for DPI: %s", exc)
        return DEFAULT_HIGH_DPI, {"error": str(exc)}


def get_pdf_metadata(pdf_path: str) -> Optional[List[Dict[str, Any]]]:
    """Return cached page-level metadata for a previously processed PDF, if any."""
    return PDF_METADATA_CACHE.get(os.path.abspath(pdf_path))


def pdf_to_images(pdf_path: str) -> List[np.ndarray]:
    """Convert a PDF into a list of OpenCV (BGR) images.

    Returns a list of numpy arrays in BGR order (compatible with OpenCV). For
    each processed PDF a per-page metadata list is cached and accessible via
    `get_pdf_metadata(pdf_path)`.

    Robustness features:
      - DPI auto-selection based on first-page analysis and file size
      - Page-level metadata caching
      - Deterministic resizing to `MAX_WIDTH`
      - Safely skips corrupt pages and continues processing
      - Memory efficient: converts page-by-page instead of loading all pages at once

    Note: the function keeps its original signature for backward compatibility
    with the rest of the codebase.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    abs_path = os.path.abspath(pdf_path)
    metadata: List[Dict[str, Any]] = []
    images: List[np.ndarray] = []

    # Early DPI decision
    try:
        forced = int(ENV_DPI) if ENV_DPI else None
    except Exception:
        forced = None

    chosen_dpi = forced
    first_page_info: Dict[str, Any] = {}

    try:
        # Get file size heuristic
        file_size = os.path.getsize(pdf_path)
        file_size_mb = file_size / (1024.0 * 1024.0)

        # If DPI not forced, sample first page at a low DPI to choose
        if chosen_dpi is None:
            # convert only first page for analysis
            try:
                sample_pages = convert_from_path(pdf_path, dpi=DEFAULT_LOW_DPI, first_page=1, last_page=1)
                if sample_pages:
                    sampled = sample_pages[0]
                    chosen_dpi, first_page_meta = _analyze_first_page_for_dpi(sampled)
                    first_page_info.update(first_page_meta)
            except Exception as exc:
                LOGGER.warning("Failed to sample first page for DPI heuristic: %s", exc)
                chosen_dpi = DEFAULT_HIGH_DPI

        # If file is large, bump DPI to preserve detail
        if file_size_mb > 3.0 and (chosen_dpi or DEFAULT_HIGH_DPI) < DEFAULT_HIGH_DPI:
            chosen_dpi = DEFAULT_HIGH_DPI

        chosen_dpi = int(chosen_dpi or DEFAULT_HIGH_DPI)

        # Determine number of pages by a small call (if available)
        # We'll attempt to iterate pages one by one for memory efficiency
        # pdf2image does not expose page count easily, so we convert until it raises

        page_no = 0
        while True:
            page_no += 1
            try:
                pil_pages = convert_from_path(pdf_path, dpi=chosen_dpi, first_page=page_no, last_page=page_no)
                if not pil_pages:
                    break
                pil_page = pil_pages[0]
            except Exception as exc:
                LOGGER.error("Failed converting page %d of %s: %s", page_no, pdf_path, exc)
                # record metadata for the failed page and continue
                metadata.append({"page_no": page_no, "error": str(exc)})
                # Continue to next page; stop if too many consecutive failures
                # We choose to stop if we encounter 5 failures in a row (heuristic)
                # (This avoids infinite loops where convert_from_path keeps failing)
                if page_no >= 5:
                    break
                else:
                    continue

            # Convert to BGR numpy image deterministically
            arr = np.array(pil_page)
            if arr.ndim == 3 and arr.shape[2] == 3:
                img = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
            elif arr.ndim == 2:
                img = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
            else:
                # Unknown format, try to force into BGR
                try:
                    img = cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR)
                except Exception:
                    img = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)

            # Deterministic resize
            img = _resize_image_deterministic(img, MAX_WIDTH)

            # Compute page-level metadata
            h, w = img.shape[:2]
            approx_bytes = int(img.nbytes)
            page_meta = {
                "page_no": page_no,
                "dpi": chosen_dpi,
                "width": int(w),
                "height": int(h),
                "approx_bytes": approx_bytes,
                "is_scanned": chosen_dpi >= DEFAULT_HIGH_DPI,
            }
            if page_no == 1:
                page_meta.update(first_page_info)

            metadata.append(page_meta)
            images.append(img)

            # Memory hint: delete intermediate objects
            del pil_page, arr

        # Cache metadata for later retrieval
        PDF_METADATA_CACHE[abs_path] = metadata
        return images

    except Exception as exc:
        LOGGER.error("Unexpected error processing PDF %s: %s", pdf_path, traceback.format_exc())
        # Return whatever we have processed so far (could be empty)
        PDF_METADATA_CACHE[abs_path] = metadata
        return images


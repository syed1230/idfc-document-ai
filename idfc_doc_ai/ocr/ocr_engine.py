"""Robust OCR engine wrapper based on pytesseract.

This module provides a single function `run_ocr(images)` that accepts a list of
OpenCV images (numpy arrays) and returns a list of token dictionaries with the
following schema:

    {
      "text": str,           # normalized Unicode text
      "bbox": [l, t, r, b],  # bounding box in pixel coordinates
      "confidence": float,   # token confidence (0.0 - 100.0)
      "page_no": int         # 1-based page number
    }

Enhancements:
  - Adaptive thresholding and denoising for improved OCR quality
  - Confidence filtering of tokens (configurable via environment variables)
  - Intelligent merging of broken words on the same line
  - Unicode normalization for multilingual text
  - Graceful handling of empty OCR outputs
  - Optional debug visualization hooks (save overlay images with bboxes)

Design notes:
  - Keeps pytesseract as the backend (CPU-only)
  - No experimental dependencies; only OpenCV and pytesseract
  - Safe defaults chosen for general invoice/quotation documents
"""

from __future__ import annotations

import os
import math
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import pytesseract

# Configuration via environment variables (keeps function signature stable)
CONF_THRESHOLD = float(os.environ.get("OCR_CONF_THRESHOLD", "30"))  # min token confidence
DEBUG_OCR = os.environ.get("OCR_DEBUG", "0") in ("1", "true", "True")
DEBUG_DIR = os.environ.get("OCR_DEBUG_DIR", "ocr_debug")
OCR_LANG = os.environ.get("OCR_LANG", "")  # e.g. 'eng+hin+guj' when available


def _normalize_text(text: str) -> str:
    """Unicode-normalize and clean OCR text.

    - Apply NFKC normalization to safely combine characters and diacritics
    - Collapse multiple whitespace characters to a single space
    - Strip leading/trailing punctuation-only tokens
    """
    if not text:
        return ""
    txt = unicodedata.normalize("NFKC", text)
    txt = re.sub(r"[\u00A0\s]+", " ", txt)  # collapse spaces including NBSP
    txt = txt.strip()
    # Remove control characters
    txt = "".join(ch for ch in txt if ord(ch) >= 32)
    return txt


def _preprocess_image_for_ocr(img: np.ndarray) -> np.ndarray:
    """Apply denoising + adaptive thresholding to improve OCR accuracy.

    Returns a binarized single-channel image suitable for pytesseract.
    """
    # Convert to grayscale
    if img.ndim == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = img.copy()

    # Denoise (preserve edges)
    denoised = cv2.fastNlMeansDenoising(gray, None, h=10, templateWindowSize=7, searchWindowSize=21)

    # Mild blur to reduce small artifacts
    blurred = cv2.GaussianBlur(denoised, (3, 3), 0)

    # Adaptive thresholding handles variable illumination common in scanned docs
    th = cv2.adaptiveThreshold(
        blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 9
    )

    # Morphological opening can help remove small noise
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 1))
    opened = cv2.morphologyEx(th, cv2.MORPH_OPEN, kernel)

    return opened


def _merge_line_tokens(tokens: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Merge tokens that belong to the same line and are likely broken parts.

    Strategy:
      - Assumes tokens are from the same page and sorted by left coordinate
      - Merge when horizontal gap between tokens is less than a fraction of
        the median token height (tunable heuristic)
      - Merge confidences by width-weighted average so longer tokens dominate
    """
    if not tokens:
        return []

    # Sort tokens by left coordinate
    tokens_sorted = sorted(tokens, key=lambda t: t["bbox"][0])
    heights = [t["bbox"][3] - t["bbox"][1] for t in tokens_sorted if (t["bbox"][3] - t["bbox"][1]) > 0]
    median_h = max(1.0, float(np.median(heights)) if heights else 10.0)
    gap_thresh = max(8, int(median_h * 0.5))

    merged: List[Dict[str, Any]] = []
    cur = tokens_sorted[0].copy()

    for nxt in tokens_sorted[1:]:
        cur_right = cur["bbox"][2]
        nxt_left = nxt["bbox"][0]
        gap = nxt_left - cur_right

        # Consider hyphenation (if cur text ends with '-') then join without space
        hyphenated = str(cur["text"]).rstrip().endswith("-")

        if gap <= gap_thresh or hyphenated:
            # Merge nxt into cur
            new_left = min(cur["bbox"][0], nxt["bbox"][0])
            new_top = min(cur["bbox"][1], nxt["bbox"][1])
            new_right = max(cur["bbox"][2], nxt["bbox"][2])
            new_bottom = max(cur["bbox"][3], nxt["bbox"][3])

            # Merge text
            if hyphenated:
                # remove trailing hyphen when merging
                merged_text = cur["text"].rstrip("-") + nxt["text"]
            else:
                merged_text = cur["text"] + " " + nxt["text"]

            # Weighted confidence by width
            cur_width = cur["bbox"][2] - cur["bbox"][0]
            nxt_width = nxt["bbox"][2] - nxt["bbox"][0]
            total_w = max(1, cur_width + nxt_width)
            merged_conf = (cur.get("confidence", 0.0) * cur_width + nxt.get("confidence", 0.0) * nxt_width) / total_w

            cur = {
                "text": merged_text,
                "bbox": [new_left, new_top, new_right, new_bottom],
                "confidence": float(merged_conf),
                "page_no": cur["page_no"],
            }
        else:
            # finalize current and start new
            merged.append(cur)
            cur = nxt.copy()

    merged.append(cur)
    return merged


def _draw_debug_overlay(img: np.ndarray, tokens: List[Dict[str, Any]], out_path: str) -> None:
    """Draw bounding boxes and confidence scores on a copy of `img` and save it."""
    vis = img.copy()
    if vis.ndim == 2:
        vis = cv2.cvtColor(vis, cv2.COLOR_GRAY2BGR)

    for t in tokens:
        l, top, r, b = map(int, t["bbox"])
        conf = t.get("confidence", 0.0)
        color = (0, 255, 0) if conf >= CONF_THRESHOLD else (0, 128, 255)
        cv2.rectangle(vis, (l, top), (r, b), color, 1)
        label = f"{t['text'][:40]} ({conf:.0f})"
        cv2.putText(vis, label, (l, max(12, top - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1, cv2.LINE_AA)

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    cv2.imwrite(out_path, vis)


def run_ocr(images: List[np.ndarray]) -> List[Dict[str, Any]]:
    """Run OCR on a list of images and return a normalized token list.

    Maintains backward compatibility with previous return type (list of dicts),
    but enhances each dict to include `confidence` and `page_no`.

    Notes:
      - Uses environment variables to configure thresholds and debug behavior
      - Handles empty or None images gracefully
    """
    results: List[Dict[str, Any]] = []

    if not images:
        return results

    for page_idx, img in enumerate(images):
        page_no = page_idx + 1
        if img is None:
            continue

        pre = _preprocess_image_for_ocr(img)

        # Build pytesseract kwargs safely: do not force languages unless provided
        pyt_args = {"output_type": pytesseract.Output.DICT}
        if OCR_LANG:
            pyt_args["lang"] = OCR_LANG

        data = pytesseract.image_to_data(pre, **pyt_args)

        # If OCR produced no text entries, continue gracefully
        if not data or "text" not in data or len(data["text"]) == 0:
            continue

        page_tokens: List[Dict[str, Any]] = []
        n = len(data["text"])
        for i in range(n):
            raw_text = (data["text"][i] or "").strip()
            if not raw_text:
                continue
            try:
                conf_raw = data.get("conf", [None] * n)[i]
                conf = float(conf_raw) if conf_raw not in (None, "", "-1") else -1.0
            except Exception:
                conf = -1.0

            left = int(data.get("left", [0] * n)[i] or 0)
            top = int(data.get("top", [0] * n)[i] or 0)
            width = int(data.get("width", [0] * n)[i] or 0)
            height = int(data.get("height", [0] * n)[i] or 0)

            # Normalize text safely
            norm_text = _normalize_text(raw_text)
            if not norm_text:
                continue

            token = {
                "text": norm_text,
                "bbox": [left, top, left + width, top + height],
                "confidence": conf if conf >= 0 else 0.0,
                "page_no": page_no,
            }
            page_tokens.append(token)

        # Group tokens by line using `block_num`, `par_num`, `line_num` when available
        grouped_by_line: Dict[Tuple[int, int, int], List[Dict[str, Any]]] = {}
        keys = ("block_num", "par_num", "line_num")
        if all(k in data for k in keys):
            for i in range(len(data["text"])):
                raw_text = (data["text"][i] or "").strip()
                if not raw_text:
                    continue
                bk = (int(data["block_num"][i] or 0), int(data["par_num"][i] or 0), int(data["line_num"][i] or 0))
                # find corresponding token in page_tokens by bbox matching heuristics
                left = int(data.get("left", [0])[i] or 0)
                top = int(data.get("top", [0])[i] or 0)
                width = int(data.get("width", [0])[i] or 0)
                height = int(data.get("height", [0])[i] or 0)
                bbox = [left, top, left + width, top + height]
                # find token with same bbox
                matched = None
                for tkn in page_tokens:
                    if tkn["bbox"] == bbox and tkn["page_no"] == page_no:
                        matched = tkn
                        break
                if matched is None:
                    # Fallback: create a token (should be rare)
                    try:
                        conf_raw = data.get("conf", [None])[i]
                        conf = float(conf_raw) if conf_raw not in (None, "", "-1") else 0.0
                    except Exception:
                        conf = 0.0
                    matched = {"text": _normalize_text(raw_text), "bbox": bbox, "confidence": conf, "page_no": page_no}
                    page_tokens.append(matched)
                grouped_by_line.setdefault(bk, []).append(matched)
        else:
            # If line metadata isn't available, put all tokens into a single line
            grouped_by_line[(0, 0, 0)] = page_tokens

        # For each line, merge broken tokens
        merged_tokens_line: List[Dict[str, Any]] = []
        for line_key, toks in grouped_by_line.items():
            merged = _merge_line_tokens(toks)
            merged_tokens_line.extend(merged)

        # After merging, apply confidence filtering
        filtered_tokens = [t for t in merged_tokens_line if t.get("confidence", 0.0) >= CONF_THRESHOLD or len(t.get("text", "")) > 1]

        # Add page tokens to results
        results.extend(filtered_tokens)

        # Debug visualization
        if DEBUG_OCR:
            os.makedirs(DEBUG_DIR, exist_ok=True)
            out_path = os.path.join(DEBUG_DIR, f"ocr_page_{page_no:03d}.png")
            try:
                _draw_debug_overlay(img, merged_tokens_line, out_path)
            except Exception:
                # Non-fatal for debugging step
                pass

    # Final sorting: deterministic by page_no then top then left
    results_sorted = sorted(results, key=lambda r: (r["page_no"], r["bbox"][1], r["bbox"][0]))
    return results_sorted


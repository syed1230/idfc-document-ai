import os
from rapidfuzz import fuzz
from utils.text_utils import normalize_text


def load_models(file_path: str) -> list:
    """Load vehicle models from master list file."""
    models = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            models = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Warning: Model file not found at {file_path}")
    return models


def extract_model(text: str) -> dict:
    """Extract vehicle model from text using fuzzy matching."""
    if not text:
        return {"vehicle_model": "", "confidence": 0.0}
    
    normalized_text = normalize_text(text)
    models_file = os.path.join(os.path.dirname(__file__), '..', 'data', 'master_lists', 'models.txt')
    models = load_models(models_file)
    
    if not models:
        return {"vehicle_model": "", "confidence": 0.0}
    
    best_match = None
    best_score = 0.0
    
    for model in models:
        normalized_model = normalize_text(model)
        
        if normalized_model in normalized_text or normalized_text in normalized_model:
            score = 0.95
        else:
            score = fuzz.ratio(normalized_model, normalized_text) / 100.0
        
        if score > best_score:
            best_score = score
            best_match = model
    
    if best_score >= 0.75:
        return {
            "vehicle_model": best_match,
            "confidence": round(best_score, 2)
        }
    else:
        return {
            "vehicle_model": "",
            "confidence": 0.0
        }
        _cached_models = []
        return _cached_models
    with open(MASTER, "r", encoding="utf-8") as fh:
        _cached_models = [line.strip() for line in fh if line.strip()]
    return _cached_models


_token_re = re.compile(r"[\w\-]+", flags=re.UNICODE)


def _normalize(text: str) -> str:
    return text.strip().lower()


def _tokenize(text: str) -> List[str]:
    return _token_re.findall(_normalize(text))


def _group_lines(ocr_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Group OCR tokens into approximate horizontal lines (per page ignored)

    Returns a list of lines: {'text': str, 'tokens': [token dicts], 'bbox': [l,t,r,b]}
    This is a lightweight grouping used to get contextual line-level text for
    matching. It's deterministic and relies on vertical proximity heuristics.
    """
    if not ocr_data:
        return []
    tokens = sorted(ocr_data, key=lambda t: (t.get("page_no", 1), t["bbox"][1], t["bbox"][0]))

    lines: List[Dict[str, Any]] = []
    cur_tokens: List[Dict[str, Any]] = []
    cur_top = None
    cur_bottom = None

    # Estimate line height from tokens
    heights = [t["bbox"][3] - t["bbox"][1] for t in tokens if (t["bbox"][3] - t["bbox"][1]) > 0]
    median_h = float(max(1.0, (sum(heights) / len(heights)) if heights else 10.0))
    vgap = max(8, int(median_h * 0.6))

    for t in tokens:
        top = int(t["bbox"][1])
        bottom = int(t["bbox"][3])
        if cur_top is None:
            cur_tokens = [t]
            cur_top = top
            cur_bottom = bottom
            continue
        if top - cur_bottom <= vgap:
            cur_tokens.append(t)
            cur_bottom = max(cur_bottom, bottom)
        else:
            text = " ".join([x["text"] for x in cur_tokens])
            left = min(x["bbox"][0] for x in cur_tokens)
            right = max(x["bbox"][2] for x in cur_tokens)
            lines.append({"text": text, "tokens": cur_tokens.copy(), "bbox": [left, cur_top, right, cur_bottom]})
            cur_tokens = [t]
            cur_top = top
            cur_bottom = bottom
    if cur_tokens:
        text = " ".join([x["text"] for x in cur_tokens])
        left = min(x["bbox"][0] for x in cur_tokens)
        right = max(x["bbox"][2] for x in cur_tokens)
        lines.append({"text": text, "tokens": cur_tokens.copy(), "bbox": [left, cur_top, right, cur_bottom]})
    return lines


def _score_model_against_line(model: str, line_text: str, line_tokens: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Score a model name candidate against a line of OCR text.

    Returns a dict with raw components and a normalized final score.
    """
    model_n = _normalize(model)
    line_n = _normalize(line_text)

    model_tokens = _tokenize(model_n)
    text_tokens = _tokenize(line_n)

    # Token-level exact matches
    token_matches = 0
    matched_spans = []
    for mtok in model_tokens:
        for tk in line_tokens:
            if _normalize(tk) == mtok:
                token_matches += 1
                # capture tokens that matched (for explainability)
                for token_dict in line_tokens:
                    pass
    token_match_score = (token_matches / len(model_tokens)) if model_tokens else 0.0

    # Substring presence (strong signal)
    substring_present = 1.0 if model_n in line_n else 0.0

    # Fuzzy match (token_set_ratio for robustness to ordering/ocr noise)
    fuzzy = float(fuzz.token_set_ratio(model_n, line_n)) / 100.0

    # Weighted aggregation
    raw = TOKEN_MATCH_WEIGHT * token_match_score + SUBSTRING_WEIGHT * substring_present + FUZZY_WEIGHT * fuzzy

    # Penalize short models unless substring exact match
    if len(model_n) < MIN_MODEL_LEN and substring_present < 1.0:
        raw *= SHORT_MODEL_PENALTY

    # Determine matched token spans for explainability
    matched_spans = []
    for t in line_tokens:
        mt = _normalize(t["text"])
        if any(mtok == mt for mtok in model_tokens) or (model_n in _normalize(t["text"])):
            matched_spans.append({"text": t["text"], "bbox": t["bbox"], "confidence": t.get("confidence", 0.0)})

    return {
        "token_match_score": token_match_score,
        "substring_present": bool(substring_present),
        "fuzzy": fuzzy,
        "raw_score": raw,
        "matched_spans": matched_spans,
    }


def extract_model(ocr_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Extract model names from OCR data with deterministic selection.

    Returns a dict with:
      - value: best model name (or None)
      - score: normalized confidence [0,1]
      - candidates: list of candidate dicts sorted by score (desc)
      - matched_spans: tokens that contributed to final match
    """
    models = _load_models()
    if not models:
        return {"value": None, "score": 0.0, "candidates": [], "matched_spans": []}

    if not ocr_data:
        return {"value": None, "score": 0.0, "candidates": [], "matched_spans": []}

    lines = _group_lines(ocr_data)
    full_text = " ".join([t.get("text", "") for t in ocr_data])

    candidate_results: List[Dict[str, Any]] = []

    for m in models:
        best_line_score = 0.0
        best_line_details = None
        # score against each line
        for ln in lines:
            details = _score_model_against_line(m, ln["text"], ln["tokens"])
            if details["raw_score"] > best_line_score:
                best_line_score = details["raw_score"]
                best_line_details = {**details, "line_text": ln["text"], "page_bbox": ln["bbox"]}
        # also score against full text as fallback
        full_fuzzy = float(fuzz.token_set_ratio(m.lower(), full_text.lower())) / 100.0
        combined_raw = max(best_line_score, FUZZY_WEIGHT * full_fuzzy + SUBSTRING_WEIGHT * (1.0 if m.lower() in full_text.lower() else 0.0))

        # Normalize to [0,1]
        final_score = max(0.0, min(1.0, combined_raw))

        candidate_results.append({"model": m, "score": round(final_score, 4), "details": best_line_details or {"line_text": None}})

    # sort candidates deterministically: score desc, then longer model name, then lexicographic
    candidate_results_sorted = sorted(candidate_results, key=lambda c: (-c["score"], -len(c["model"]), c["model"]))

    # filter out very low confidence candidates
    filtered = [c for c in candidate_results_sorted if c["score"] >= 0.01]

    # collate matched spans from top candidate
    matched_spans: List[Dict[str, Any]] = []
    best = filtered[0] if filtered else None
    if best and best.get("details"):
        dt = best["details"]
        if dt.get("matched_spans"):
            matched_spans = dt.get("matched_spans", [])

    chosen_value = best["model"] if best and best["score"] >= MIN_SCORE else None
    chosen_score = best["score"] if best else 0.0

    return {"value": chosen_value, "score": round(float(chosen_score), 4), "candidates": filtered, "matched_spans": matched_spans}


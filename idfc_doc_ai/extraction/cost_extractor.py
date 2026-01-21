import re


def extract_cost(text: str) -> dict:
    """Extract cost from text using regex patterns."""
    if not text:
        return {"cost": None, "confidence": 0.0}
    
    text_lower = text.lower()
    
    # Patterns for cost: "₹78,000", "Rs. 45000", "Amount: 120000", etc.
    patterns = [
        r'₹\s*([\d,]+(?:\.\d{2})?)',
        r'rs\.?\s*([\d,]+(?:\.\d{2})?)',
        r'amount\s*:?\s*([\d,]+(?:\.\d{2})?)',
        r'cost\s*:?\s*([\d,]+(?:\.\d{2})?)',
        r'price\s*:?\s*([\d,]+(?:\.\d{2})?)',
        r'([\d,]{4,}(?:\.\d{2})?)\s*(?:rs|rupees)',
    ]
    
    best_match = None
    best_score = 0.0
    
    for pattern in patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            try:
                # Remove commas and convert to integer
                value_str = matches[0].replace(',', '').replace(' ', '')
                value = int(float(value_str))
                
                # Higher confidence for patterns with explicit keywords
                if 'amount' in pattern or 'cost' in pattern or 'price' in pattern:
                    score = 0.90
                elif '₹' in pattern or 'rs' in pattern:
                    score = 0.85
                else:
                    score = 0.75
                
                if score > best_score:
                    best_score = score
                    best_match = value
            except ValueError:
                continue
    
    if best_match is not None:
        return {
            "cost": best_match,
            "confidence": round(best_score, 2)
        }
    else:
        return {
            "cost": None,
            "confidence": 0.0
        }
    candidates_out = sorted([{"value": c["value"], "raw": c["raw"], "score": c["score"], "line_text": c["line_text"]} for c in sorted_cands], key=lambda x: (-x["score"], -x["raw"]))

    return {"value": chosen_value, "score": round(float(chosen_score), 4), "candidates": candidates_out, "matched_spans": matched_spans, "within_tolerance": within_tolerance}


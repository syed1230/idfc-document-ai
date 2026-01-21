import re


def extract_hp(text: str) -> dict:
    """Extract horsepower from text using regex patterns."""
    if not text:
        return {"horse_power": None, "confidence": 0.0}
    
    text_lower = text.lower()
    
    # Patterns for horsepower: "50 HP", "8.2hp", "horse power 12", "bhp 50", etc.
    patterns = [
        r'(\d+(?:\.\d+)?)\s*hp\b',
        r'(\d+(?:\.\d+)?)\s*horse\s*power',
        r'(\d+(?:\.\d+)?)\s*bhp\b',
        r'\bhp\s*:?\s*(\d+(?:\.\d+)?)',
        r'\bhorse\s*power\s*:?\s*(\d+(?:\.\d+)?)',
    ]
    
    best_match = None
    best_score = 0.0
    
    for pattern in patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            # Take the first match
            try:
                value = float(matches[0])
                # Higher confidence for more specific patterns
                if 'horse power' in pattern:
                    score = 0.95
                elif 'bhp' in pattern:
                    score = 0.92
                else:
                    score = 0.85
                
                if score > best_score:
                    best_score = score
                    best_match = value
            except ValueError:
                continue
    
    if best_match is not None:
        return {
            "horse_power": best_match,
            "confidence": round(best_score, 2)
        }
    else:
        return {
            "horse_power": None,
            "confidence": 0.0
        }


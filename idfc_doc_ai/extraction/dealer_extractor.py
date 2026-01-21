import os
from rapidfuzz import fuzz
from utils.text_utils import normalize_text


def load_dealers(file_path: str) -> list:
    """Load dealer names from master list file."""
    dealers = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            dealers = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Warning: Dealer file not found at {file_path}")
    return dealers

def extract_dealer(text: str) -> dict:
    """Extract dealer name from text using fuzzy matching."""
    if not text:
        return {"dealer_name": "", "confidence": 0.0}
    
    normalized_text = normalize_text(text)
    dealers_file = os.path.join(os.path.dirname(__file__), '..', 'data', 'master_lists', 'dealers.txt')
    dealers = load_dealers(dealers_file)
    
    if not dealers:
        return {"dealer_name": "", "confidence": 0.0}
    
    best_match = None
    best_score = 0.0
    
    for dealer in dealers:
        normalized_dealer = normalize_text(dealer)
        
        if normalized_dealer in normalized_text or normalized_text in normalized_dealer:
            score = 0.95
        else:
            score = fuzz.ratio(normalized_dealer, normalized_text) / 100.0
        
        if score > best_score:
            best_score = score
            best_match = dealer
    
    if best_score >= 0.70:
        return {
            "dealer_name": best_match,
            "confidence": round(best_score, 2)
        }
    else:
        return {
            "dealer_name": "",
            "confidence": 0.0
        }


def detect_sign_and_stamp(text: str) -> dict:
    """Detect signature and stamp presence using text heuristics."""
    if not text:
        return {
            "signature_present": False,
            "stamp_present": False,
            "confidence": 0.0
        }
    
    text_lower = text.lower()
    
    # Keywords for signature
    signature_keywords = ["signature", "signed", "sign", "authorized", "autograph", "witness"]
    signature_present = any(keyword in text_lower for keyword in signature_keywords)
    
    # Keywords for stamp
    stamp_keywords = ["stamp", "seal", "official stamp", "certified", "sealed"]
    stamp_present = any(keyword in text_lower for keyword in stamp_keywords)
    
    # Confidence score (simple heuristic)
    confidence = 0.70 if (signature_present or stamp_present) else 0.5
    
    return {
        "signature_present": signature_present,
        "stamp_present": stamp_present,
        "confidence": confidence
    }

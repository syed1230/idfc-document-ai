def compute_overall_confidence(confidences: list) -> float:
    """
    Compute overall confidence score from a list of individual confidences.
    Returns average clamped between 0 and 1.
    """
    if not confidences or len(confidences) == 0:
        return 0.0
    
    # Filter out None values
    valid_confidences = [c for c in confidences if c is not None and isinstance(c, (int, float))]
    
    if not valid_confidences:
        return 0.0
    
    # Calculate average
    avg_confidence = sum(valid_confidences) / len(valid_confidences)
    
    # Clamp between 0 and 1
    overall_confidence = max(0.0, min(1.0, avg_confidence))
    
    return round(overall_confidence, 2)


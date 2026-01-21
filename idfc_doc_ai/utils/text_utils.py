import re
import string


def normalize_text(text: str) -> str:
    """Normalize OCR text by removing extra whitespace, lowercasing, and cleaning special characters."""
    if not text:
        return ""
    
    text = text.lower()
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'[^\w\s\.\,\-\₹]', '', text)
    
    return text


def split_lines(text: str) -> list:
    """Split text into lines and remove empty lines."""
    if not text:
        return []
    
    lines = text.split('\n')
    lines = [line.strip() for line in lines if line.strip()]
    
    return lines


def extract_numbers(text: str) -> list:
    """Extract all numeric values (integers and floats) from text."""
    if not text:
        return []
    
    numbers = re.findall(r'\d+(?:\.\d+)?', text)
    
    return [float(num) if '.' in num else int(num) for num in numbers]


def remove_currency(text: str) -> str:
    """Remove currency symbols and standardize text by removing Rs., ₹, and similar symbols."""
    if not text:
        return ""
    
    text = re.sub(r'[₹Rs\.\s]+', '', text)
    
    return text.strip()

# idfc-document-ai
AI system for extracting structured data from scanned vehicle-loan PDFs using OCR and intelligent post-processing (IIT Guwahati Hackathon – IDFC Track).

# IDFC Document AI

AI-powered system to extract structured fields from scanned vehicle-loan PDFs using OCR and intelligent post-processing.

This project is built for the IIT Guwahati Hackathon – IDFC GenAI Track.

## Problem Statement
Financial institutions process thousands of scanned vehicle-loan documents daily. Manual data extraction is slow, error-prone, and costly.  
This system automates extraction of key fields such as:

- Dealer Name  
- Vehicle Model  
- Horse Power  
- Cost  
- Signature & Stamp presence  

The solution converts unstructured PDFs into clean, structured JSON with confidence scores.

## Architecture
1. PDF → Images  
2. OCR using PaddleOCR  
3. Text Normalization  
4. Field-wise Intelligent Extraction  
5. Confidence Scoring  
6. JSON Output

## How to Run
```bash
pip install -r requirements.txt
python executable.py

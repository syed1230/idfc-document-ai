# IDFC Document AI - Vehicle Loan PDF Extraction

## Problem Statement

The IDFC Vehicle Loan Document AI system extracts structured information from scanned vehicle-loan PDFs using OCR and intelligent post-processing. The system automatically identifies:
- **Dealer Name** - Financer/dealer information
- **Vehicle Model** - Make and model of the vehicle
- **Horsepower (HP)** - Engine specifications
- **Cost** - Vehicle cost/loan amount
- **Signature & Stamp Detection** - Document authenticity markers

All outputs include confidence scores and are saved as structured JSON.

## Architecture

```
Input PDFs (input_docs/)
       ↓
   PDF to Images (pdf_utils.py)
       ↓
   OCR Engine (ocr_engine.py) → Raw Text
       ↓
   Text Normalization (text_utils.py)
       ↓
   Parallel Extraction:
   ├── extract_dealer → dealer_extractor.py
   ├── extract_model → model_extractor.py
   ├── extract_hp → hp_extractor.py
   ├── extract_cost → cost_extractor.py
   └── detect_signs → sign_stamp_detector.py
       ↓
   Confidence Computation (confidence.py)
       ↓
   Structured JSON Output (output/)
```

## Pipeline Flow

1. **Read PDFs** from `input_docs/` directory
2. **OCR Processing** - Convert images to text using PaddleOCR
3. **Text Cleaning** - Normalize OCR output, remove artifacts
4. **Field Extraction** - Run specialized extractors for each field:
   - Dealer: Fuzzy matching against master list
   - Model: Fuzzy matching against vehicle models
   - HP: Regex patterns + value validation
   - Cost: Regex for currency + number patterns
   - Signature/Stamp: Keyword detection in text
5. **Confidence Scoring** - Average individual confidences
6. **Save Results** - JSON per document + combined results.json

## How to Run

### Prerequisites
```bash
pip install -r requirements.txt
```

### Basic Usage
```bash
python executable.py --input input_docs --output output
```

### With Custom Paths
```bash
python executable.py --input /path/to/pdfs --output /path/to/output
```

### Example Output
```json
{
  "doc_id": "Document_Invoice_001",
  "dealer_name": "ABC Motors",
  "vehicle_model": "Hero Splendor Plus",
  "horse_power": 8.2,
  "cost": 78000,
  "signature_present": true,
  "stamp_present": false,
  "confidence": 0.87
}
```

## File Structure

- **executable.py** - Main pipeline orchestrator
- **ocr/ocr_engine.py** - OCR interface (PaddleOCR wrapper)
- **extraction/** - Field-specific extractors:
  - dealer_extractor.py (fuzzy matching)
  - model_extractor.py (fuzzy matching)
  - hp_extractor.py (regex patterns)
  - cost_extractor.py (currency detection)
  - sign_stamp_detector.py (keyword detection)
- **utils/** - Helper utilities:
  - text_utils.py (normalization, cleaning)
  - confidence.py (confidence aggregation)
  - pdf_utils.py (PDF to image conversion)
- **data/master_lists/** - Reference data:
  - dealers.txt (dealer names)
  - models.txt (vehicle models)

## Configuration

### Environment Variables
- `INPUT_DIR` - Input PDFs directory (default: input_docs)
- `OUTPUT_DIR` - Output results directory (default: output)

### Master Lists
Place dealer and vehicle model names in:
- `data/master_lists/dealers.txt` (one per line)
- `data/master_lists/models.txt` (one per line)

## Key Technologies

- **PaddleOCR** - Optical character recognition
- **RapidFuzz** - Fuzzy string matching
- **PDF2Image** - PDF to image conversion
- **Pillow** - Image processing
- **Python 3.7+** - Core language

## Confidence Scoring

Each extracted field has a confidence score (0.0 - 1.0):
- **0.90+** - High confidence, reliable extraction
- **0.70-0.89** - Medium confidence, review recommended
- **<0.70** - Low confidence, manual verification needed

Overall document confidence is the average of all field confidences.

## Limitations & Future Improvements

- Text-based signature/stamp detection (image-based would improve accuracy)
- Single-language support (easily extendable to multi-language)
- No handwritten text recognition (would require specialized models)
- Fuzzy matching thresholds are fixed (could be learned from labeled data)

## Hackathon Notes

This system is built for **IIT Guwahati Hackathon** with a focus on:
✓ Modularity - Each component is independent
✓ Explainability - Confidence scores & detailed extraction info
✓ Simplicity - No complex ML, uses deterministic algorithms
✓ Extensibility - Easy to add new fields or improve extractors

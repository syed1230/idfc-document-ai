import json
import os
import glob
from extraction.dealer_extractor import extract_dealer
from extraction.model_extractor import extract_model
from extraction.hp_extractor import extract_hp
from extraction.cost_extractor import extract_cost
from extraction.sign_stamp_detector import detect_sign_and_stamp
from utils.confidence import compute_overall_confidence
from utils.text_utils import normalize_text
from ocr.ocr_engine import ocr_pdf


def process_pdf_pipeline(pdf_path: str) -> dict:
    """Process a single PDF and extract structured fields."""
    try:
        # Extract text from PDF using OCR
        raw_text = ocr_pdf(pdf_path)
        cleaned_text = normalize_text(raw_text)
        
        # Extract all fields
        dealer_result = extract_dealer(cleaned_text)
        model_result = extract_model(cleaned_text)
        hp_result = extract_hp(cleaned_text)
        cost_result = extract_cost(cleaned_text)
        sign_stamp_result = detect_sign_and_stamp(cleaned_text)
        
        # Extract document ID from filename
        doc_name = os.path.splitext(os.path.basename(pdf_path))[0]
        doc_id = f"Document_{doc_name}"
        
        # Compute overall confidence
        confidences = [
            dealer_result.get("confidence", 0.0),
            model_result.get("confidence", 0.0),
            hp_result.get("confidence", 0.0),
            cost_result.get("confidence", 0.0),
            sign_stamp_result.get("confidence", 0.0),
        ]
        overall_confidence = compute_overall_confidence(confidences)
        
        # Structure the output
        output = {
            "doc_id": doc_id,
            "dealer_name": dealer_result.get("dealer_name", ""),
            "vehicle_model": model_result.get("vehicle_model", ""),
            "horse_power": hp_result.get("horse_power"),
            "cost": cost_result.get("cost"),
            "signature_present": sign_stamp_result.get("signature_present", False),
            "stamp_present": sign_stamp_result.get("stamp_present", False),
            "confidence": overall_confidence
        }
        
        return output
    except Exception as e:
        print(f"Error processing {pdf_path}: {str(e)}")
        return None


def run_pipeline(input_dir: str = "input_docs", output_dir: str = "output"):
    """Run pipeline on all PDFs in input directory."""
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Find all PDF files
    pdf_files = glob.glob(os.path.join(input_dir, "*.pdf"))
    
    if not pdf_files:
        print(f"No PDF files found in {input_dir}")
        return
    
    results = []
    
    for pdf_path in pdf_files:
        print(f"Processing: {pdf_path}")
        result = process_pdf_pipeline(pdf_path)
        
        if result:
            results.append(result)
            
            # Save individual results
            output_filename = os.path.splitext(os.path.basename(pdf_path))[0] + ".json"
            output_path = os.path.join(output_dir, output_filename)
            
            with open(output_path, 'w') as f:
                json.dump(result, f, indent=2)
            
            print(f"Saved: {output_path}")
    
    # Save combined results
    if results:
        combined_output_path = os.path.join(output_dir, "results.json")
        with open(combined_output_path, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"Combined results saved to: {combined_output_path}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="IDFC Document AI Pipeline")
    parser.add_argument("--input", default="input_docs", help="Input directory with PDFs")
    parser.add_argument("--output", default="output", help="Output directory for results")
    
    args = parser.parse_args()
    
    run_pipeline(args.input, args.output)
    return results_sorted


def write_atomic(output_dir: str, filename: str, data: Any) -> str:
    """Atomically write JSON output to disk and return the written path."""
    os.makedirs(output_dir, exist_ok=True)
    temp_path = os.path.join(output_dir, filename + ".tmp")
    final_path = os.path.join(output_dir, filename)
    with open(temp_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(temp_path, final_path)
    return final_path


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Document AI orchestration for invoices/quotations")
    p.add_argument("--input-dir", default=DEFAULT_INPUT_DIR, help="Directory containing input PDF files")
    p.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Directory to write outputs")
    p.add_argument("--output-file", default=DEFAULT_OUTPUT_FILE, help="Output JSON filename")
    p.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"], help="Log verbosity")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    """CLI-style main: orchestrates processing and writes output JSON file.

    Returns exit code (0 success, non-zero failure).
    """
    args = parse_args(argv)
    logger = setup_logging(getattr(logging, args.log_level))

    logger.info(json.dumps({"action": "start_batch", "input_dir": args.input_dir}))
    start = time.time()
    try:
        results = process_documents_in_dir(args.input_dir)
        written = write_atomic(args.output_dir, args.output_file, results)
        duration = round(time.time() - start, 4)
        # Summarize costs and latency
        total_cost = sum([r.get("cost_estimate_usd", 0.0) for r in results if isinstance(r, dict)])
        avg_time = float(sum([r.get("processing_time_sec", 0.0) for r in results]) / max(1, len(results)))
        logger.info(json.dumps({"action": "batch_complete", "duration_sec": duration, "documents": len(results), "total_cost_usd": round(total_cost, 6), "avg_processing_time_sec": round(avg_time, 4), "output": written}))
        return 0
    except KeyboardInterrupt:
        logger.warning(json.dumps({"action": "shutdown", "reason": "keyboard_interrupt"}))
        return 2
    except Exception:
        err = traceback.format_exc()
        logger.error(json.dumps({"action": "batch_failed", "error": err}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


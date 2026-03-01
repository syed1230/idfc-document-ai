<!-- ================= HEADER ================= -->

<h1 align="center">🚀 IDFC Document AI</h1>
<h3 align="center">Intelligent OCR-Based Vehicle Loan Document Processing System</h3>

<p align="center">
  🏦 Built for IIT Guwahati Hackathon – IDFC GenAI Track <br>
  🤖 AI Powered | 📄 OCR Driven | 📊 Structured JSON Output
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10-blue?style=for-the-badge&logo=python">
  <img src="https://img.shields.io/badge/OCR-PaddleOCR-green?style=for-the-badge">
  <img src="https://img.shields.io/badge/Status-Hackathon%20Project-orange?style=for-the-badge">
  <img src="https://img.shields.io/badge/Track-IDFC%20GenAI-red?style=for-the-badge">
</p>

<hr>

<!-- ================= OVERVIEW ================= -->

<h2>📌 Project Overview</h2>

<p>
<b>IDFC Document AI</b> is an AI-powered document intelligence system that automatically extracts structured information from scanned vehicle-loan PDFs.
</p>

<p>
Financial institutions process thousands of loan documents daily. Manual data entry is slow, costly, and error-prone.  
This system converts <b>unstructured scanned PDFs → clean structured JSON</b> using OCR and intelligent post-processing.
</p>

<hr>

<!-- ================= PROBLEM ================= -->

<h2>🎯 Problem Statement</h2>

<ul>
  <li>Manual extraction of vehicle-loan data is time-consuming</li>
  <li>High risk of human errors</li>
  <li>Operational cost is significant</li>
  <li>No structured automation for scanned documents</li>
</ul>

<p><b>Goal:</b> Automate end-to-end structured extraction from scanned PDFs.</p>

<hr>

<!-- ================= FEATURES ================= -->

<h2>✨ Key Features</h2>

<ul>
  <li>📄 Works on scanned PDFs (not just digital text)</li>
  <li>🧠 Intelligent field extraction using pattern logic</li>
  <li>✍️ Signature & Stamp presence detection</li>
  <li>📊 Confidence scoring for each extracted field</li>
  <li>📦 Clean structured JSON output</li>
  <li>⚡ Modular & scalable architecture</li>
</ul>

<hr>

<!-- ================= ARCHITECTURE ================= -->

<h2>🏗 System Architecture</h2>

<pre>
Scanned PDF
      ↓
PDF → Image Conversion
      ↓
OCR Engine (PaddleOCR)
      ↓
Text Normalization
      ↓
Intelligent Field Extraction
      ↓
Confidence Scoring
      ↓
Structured JSON Output
</pre>

<hr>

<!-- ================= PIPELINE ================= -->

<h2>🔄 Processing Pipeline</h2>

<ol>
  <li><b>PDF to Image Conversion</b> – Converts scanned PDFs into high-resolution images</li>
  <li><b>OCR Processing</b> – Extracts raw text using PaddleOCR</li>
  <li><b>Text Cleaning</b> – Removes noise and OCR artifacts</li>
  <li><b>Field Extraction</b> – Extracts Dealer Name, Vehicle Model, HP, Cost</li>
  <li><b>Signature & Stamp Detection</b> – Detects authenticity indicators</li>
  <li><b>Confidence Scoring</b> – Assigns reliability score to each field</li>
</ol>

<hr>

<!-- ================= SAMPLE OUTPUT ================= -->

<h2>📤 Sample JSON Output</h2>

<pre>
{
  "dealer_name": {
    "value": "ABC Motors",
    "confidence": 0.94
  },
  "vehicle_model": {
    "value": "Hyundai Creta",
    "confidence": 0.91
  },
  "horse_power": {
    "value": "115 HP",
    "confidence": 0.88
  },
  "cost": {
    "value": "₹10,50,000",
    "confidence": 0.96
  },
  "signature_present": true,
  "stamp_present": true
}
</pre>

<hr>

<!-- ================= TECH STACK ================= -->

<h2>⚙️ Tech Stack</h2>

<ul>
  <li>🐍 Python</li>
  <li>🔍 PaddleOCR</li>
  <li>🖼 OpenCV</li>
  <li>🧾 Regex & Text Processing</li>
  <li>📊 JSON Formatting</li>
</ul>

<hr>

<!-- ================= HOW TO RUN ================= -->

<h2>🚀 How to Run</h2>

<pre>
# Clone the repository
git clone https://github.com/your-username/idfc-document-ai.git

# Navigate into folder
cd idfc-document-ai

# Install dependencies
pip install -r requirements.txt

# Run the project
python executable.py
</pre>

<hr>

<!-- ================= FUTURE IMPROVEMENTS ================= -->

<h2>📈 Future Enhancements</h2>

<ul>
  <li>🔗 API Integration for real-time processing</li>
  <li>📊 Dashboard for document analytics</li>
  <li>☁️ Cloud deployment support</li>
  <li>🤖 ML-based signature verification model</li>
</ul>

<hr>

<!-- ================= IMPACT ================= -->

<h2>🏆 Impact</h2>

<p>
This system reduces manual effort, improves accuracy, and accelerates loan document processing for financial institutions.
</p>

<p align="center">
<b>AI + OCR + Intelligent Post Processing = Financial Automation 🚀</b>
</p>

<hr>

<p align="center">
Made with ❤️ for IIT Guwahati Hackathon – IDFC GenAI Track
</p>

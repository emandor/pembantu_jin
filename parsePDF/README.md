# parsePDF

Convert PDF files to Markdown using [Docling](https://www.docling.ai/).

## Setup

```bash
cd parsePDF
python3 -m venv .venv
source .venv/bin/activate
pip install docling
```

## Usage

```bash
# Activate venv
source .venv/bin/activate

# Convert a single PDF
python parse_pdf.py document.pdf

# Convert multiple PDFs
python parse_pdf.py file1.pdf file2.pdf

# Specify output directory
python parse_pdf.py document.pdf --output-dir ./output

# Use glob pattern
python parse_pdf.py "*.pdf"
```

## Output

Each PDF is converted to a `.md` file in the same directory (or the specified `--output-dir`).

Example: `report.pdf` → `report.md`

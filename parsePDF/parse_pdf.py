#!/usr/bin/env python3
"""Parse PDF files to Markdown using Docling."""

import argparse
import sys
from pathlib import Path


def parse_pdf(input_path: Path, output_dir: Path | None = None) -> Path:
    """Convert a single PDF to Markdown. Returns output path."""
    from docling.document_converter import DocumentConverter

    if not input_path.exists():
        raise FileNotFoundError(f"File not found: {input_path}")
    if input_path.suffix.lower() != ".pdf":
        raise ValueError(f"Not a PDF file: {input_path}")

    out_dir = output_dir or input_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    output_path = out_dir / f"{input_path.stem}.md"

    converter = DocumentConverter()
    result = converter.convert(str(input_path))

    md_content = result.document.export_to_markdown()
    output_path.write_text(md_content, encoding="utf-8")

    page_count = len(result.pages)
    print(f"  ✓ {input_path.name} → {output_path} ({page_count} pages)")
    return output_path


def main():
    parser = argparse.ArgumentParser(
        description="Parse PDF files to Markdown using Docling"
    )
    parser.add_argument(
        "input",
        nargs="+",
        help="PDF file path(s) to convert",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        type=Path,
        default=None,
        help="Output directory (default: same directory as input file)",
    )
    args = parser.parse_args()

    input_paths = []
    for pattern in args.input:
        p = Path(pattern)
        if p.exists():
            input_paths.append(p)
        else:
            # Try glob expansion
            matches = list(Path(".").glob(pattern))
            if matches:
                input_paths.extend(matches)
            else:
                print(f"  ✗ No file found: {pattern}", file=sys.stderr)

    if not input_paths:
        print("Error: No valid PDF files found.", file=sys.stderr)
        sys.exit(1)

    print(f"Converting {len(input_paths)} file(s)...\n")

    success = 0
    failed = 0
    for path in input_paths:
        try:
            parse_pdf(path, args.output_dir)
            success += 1
        except Exception as e:
            print(f"  ✗ {path.name}: {e}", file=sys.stderr)
            failed += 1

    print(f"\nDone: {success} converted, {failed} failed.")
    sys.exit(1 if failed > 0 else 0)


if __name__ == "__main__":
    main()

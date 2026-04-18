"""File download and text extraction for Moodle elearning resources."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import unquote, urlparse

from .schema import FILE_EXTRACTORS

if TYPE_CHECKING:
    from .models import MoodleConfig, ResourceInfo
    from .scraper import MoodleSession

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Cache / directory helpers
# ---------------------------------------------------------------------------

def ensure_cache_dir(config: MoodleConfig, course_id: str) -> Path:
    """Create and return the cache directory for a course."""
    base = Path(config.cache_dir).expanduser()
    course_dir = base / course_id
    course_dir.mkdir(parents=True, exist_ok=True)
    return course_dir


# ---------------------------------------------------------------------------
# Download
# ---------------------------------------------------------------------------

def _filename_from_response(resp, url: str) -> str:
    """Derive a filename from Content-Disposition header or the URL path."""
    cd = resp.headers.get("Content-Disposition", "")
    if cd:
        match = re.search(r'filename\*?=["\']?(?:UTF-8\'\')?([^"\';]+)', cd, re.IGNORECASE)
        if match:
            return unquote(match.group(1)).strip()

    # Fall back to the last path segment of the URL
    path = urlparse(url).path
    name = Path(path).name
    return unquote(name) if name else "download"


def download_file(
    session: MoodleSession,
    url: str,
    dest_dir: Path,
    max_size_mb: int = 50,
) -> Path | None:
    """Download a file into *dest_dir*, respecting max size and caching.

    Returns the local file path on success, or ``None`` on skip/failure.
    """
    try:
        resp = session._get_raw(url)
    except Exception as exc:
        logger.warning("Download failed for %s: %s", url, exc)
        return None

    filename = _filename_from_response(resp, url)
    dest = dest_dir / filename

    # Skip if already cached
    if dest.exists():
        logger.debug("Already cached: %s", dest)
        return dest

    # Check Content-Length before downloading fully
    content_length = resp.headers.get("Content-Length")
    if content_length and int(content_length) > max_size_mb * 1024 * 1024:
        logger.warning("Skipping %s — size %s exceeds %d MB limit", filename, content_length, max_size_mb)
        resp.close()
        return None

    # Stream to disk
    try:
        written = 0
        max_bytes = max_size_mb * 1024 * 1024
        with dest.open("wb") as fh:
            for chunk in resp.iter_content(chunk_size=8192):
                written += len(chunk)
                if written > max_bytes:
                    logger.warning("Skipping %s — exceeded %d MB during download", filename, max_size_mb)
                    fh.close()
                    dest.unlink(missing_ok=True)
                    return None
                fh.write(chunk)
        logger.info("Downloaded %s (%d bytes)", dest.name, written)
        return dest
    except Exception as exc:
        logger.warning("Error writing %s: %s", filename, exc)
        dest.unlink(missing_ok=True)
        return None
    finally:
        resp.close()


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

def extract_pdf_text(filepath: Path) -> str:
    """Extract text from a PDF using pdfplumber."""
    try:
        import pdfplumber  # type: ignore[import-untyped]
    except ImportError:
        logger.warning("pdfplumber not installed — cannot extract PDF text")
        return ""

    try:
        pages: list[str] = []
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages.append(text)
        return "\n\n".join(pages)
    except Exception as exc:
        logger.warning("PDF extraction failed for %s: %s", filepath.name, exc)
        return ""


def extract_docx_text(filepath: Path) -> str:
    """Extract text from a DOCX using python-docx."""
    try:
        import docx  # type: ignore[import-untyped]
    except ImportError:
        logger.warning("python-docx not installed — cannot extract DOCX text")
        return ""

    try:
        doc = docx.Document(str(filepath))
        return "\n".join(p.text for p in doc.paragraphs if p.text)
    except Exception as exc:
        logger.warning("DOCX extraction failed for %s: %s", filepath.name, exc)
        return ""


def extract_pptx_text(filepath: Path) -> str:
    """Extract text from a PPTX using python-pptx."""
    try:
        from pptx import Presentation  # type: ignore[import-untyped]
    except ImportError:
        logger.warning("python-pptx not installed — cannot extract PPTX text")
        return ""

    try:
        prs = Presentation(str(filepath))
        slides_text: list[str] = []
        for i, slide in enumerate(prs.slides, 1):
            parts: list[str] = [f"--- Slide {i} ---"]
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        text = paragraph.text.strip()
                        if text:
                            parts.append(text)
            slides_text.append("\n".join(parts))
        return "\n\n".join(slides_text)
    except Exception as exc:
        logger.warning("PPTX extraction failed for %s: %s", filepath.name, exc)
        return ""


def extract_text_file(filepath: Path) -> str:
    """Read a plain-text file."""
    try:
        return filepath.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        logger.warning("Text file read failed for %s: %s", filepath.name, exc)
        return ""


_EXTRACTOR_FUNCS = {
    "pdf": extract_pdf_text,
    "docx": extract_docx_text,
    "pptx": extract_pptx_text,
    "text": extract_text_file,
}


def extract_file_text(filepath: Path) -> str:
    """Detect file type by extension and dispatch to the appropriate extractor."""
    suffix = filepath.suffix.lower()
    extractor_key = FILE_EXTRACTORS.get(suffix)
    if not extractor_key:
        logger.debug("No extractor for %s files — skipping %s", suffix, filepath.name)
        return ""

    func = _EXTRACTOR_FUNCS.get(extractor_key)
    if not func:
        logger.warning("Unknown extractor key '%s' for %s", extractor_key, filepath.name)
        return ""

    return func(filepath)


# ---------------------------------------------------------------------------
# Batch download + extract
# ---------------------------------------------------------------------------

def download_and_extract(
    session: MoodleSession,
    resources: list[ResourceInfo],
    dest_dir: Path,
) -> dict[str, str]:
    """Download all resources and extract text content.

    Returns a mapping of ``{filename: extracted_text}`` for every file that
    was successfully downloaded and had extractable text.
    """
    results: dict[str, str] = {}
    max_size = session.config.max_file_size_mb

    for resource in resources:
        if not resource.url:
            continue

        local_path = download_file(session, resource.url, dest_dir, max_size_mb=max_size)
        if local_path is None:
            continue

        text = extract_file_text(local_path)
        if text:
            results[local_path.name] = text
            logger.info("Extracted text from %s (%d chars)", local_path.name, len(text))
        else:
            logger.debug("No text extracted from %s", local_path.name)

    return results

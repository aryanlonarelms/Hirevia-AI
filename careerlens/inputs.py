"""Extract PDFs and validate analysis input."""
import hashlib
import pymupdf as fitz
from careerlens.config import (
    MAX_PDF_BYTES, MAX_PAGES, MAX_RESUME_CHARS, MAX_JOB_CHARS,
    MIN_RESUME_CHARS, MIN_JOB_CHARS,
)


class ExtractionError(ValueError):
    pass


def pdf_to_text(data: bytes) -> tuple[str, int]:
    if not data or not data.startswith(b"%PDF-"):
        raise ExtractionError("Please upload a valid PDF file.")
    if len(data) > MAX_PDF_BYTES:
        raise ExtractionError("PDF is above the 100 MB upload limit.")
    try:
        with fitz.open(stream=data, filetype="pdf") as pdf:
            pages = len(pdf)
            if pages > MAX_PAGES:
                raise ExtractionError(
                    f"This demo processes at most {MAX_PAGES} pages. "
                    "Please upload a shorter, text-based resume."
                )
            text = "\n".join(page.get_text(sort=True) for page in pdf).strip()
    except ExtractionError:
        raise
    except Exception as exc:
        raise ExtractionError("Could not open the PDF. It may be corrupted or protected.") from exc
    if len(text) < MIN_RESUME_CHARS:
        raise ExtractionError("Very little text found. Scanned/image PDFs require OCR, which is not included.")
    if len(text) > MAX_RESUME_CHARS:
        raise ExtractionError(f"Resume text too long ({len(text):,} characters); max is {MAX_RESUME_CHARS:,}.")
    return text, pages


def validate_inputs(resume: str, job: str) -> None:
    if len(resume.strip()) < MIN_RESUME_CHARS:
        raise ValueError(f"Resume must have at least {MIN_RESUME_CHARS} text characters.")
    if len(job.strip()) < MIN_JOB_CHARS:
        raise ValueError(f"Job description must have at least {MIN_JOB_CHARS} text characters.")
    if len(resume) > MAX_RESUME_CHARS or len(job) > MAX_JOB_CHARS:
        raise ValueError("Text is too long. Shorten the resume or job description.")


def input_hash(resume: str, job: str) -> str:
    return hashlib.sha256((resume + "\n### JOB ###\n" + job).encode("utf-8")).hexdigest()

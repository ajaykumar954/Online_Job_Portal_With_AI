import os
import uuid
from pathlib import Path
from typing import Tuple
from fastapi import UploadFile, HTTPException
from loguru import logger
from config import settings
from src.utils.text_utils import clean_text

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB


def sanitize_filename(filename: str) -> str:
    """Strip dangerous characters and path traversal indicators."""
    base = os.path.basename(filename)
    # Remove any null bytes or path traversals
    clean = "".join(c for c in base if c.isalnum() or c in "._- ")
    return clean.strip() or "uploaded_document"


def validate_file_extension(filename: str) -> str:
    """Validate that the file extension is among allowed formats."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Only PDF (.pdf), Word (.docx), and Plain Text (.txt) are allowed.",
        )
    return ext


async def save_uploaded_file(file: UploadFile, destination_dir: str = settings.CV_DIR) -> Tuple[str, str, int]:
    """
    Safely save an uploaded file with a unique UUID-based filename.
    Returns: (original_filename, stored_file_path, file_size_bytes)
    """
    original_name = sanitize_filename(file.filename or "unknown.txt")
    ext = validate_file_extension(original_name)

    # Generate secure, unique filename to prevent overwriting or execution
    secure_filename = f"{uuid.uuid4().hex}{ext}"
    dest_path = (Path(destination_dir) / secure_filename).resolve()

    # Prevent path traversal
    base_dir = Path(destination_dir).resolve()
    if not str(dest_path).startswith(str(base_dir)):
        raise HTTPException(status_code=400, detail="Security violation: Path traversal detected.")

    base_dir.mkdir(parents=True, exist_ok=True)

    # Stream content to disk while enforcing maximum size limit
    size = 0
    with open(dest_path, "wb") as buffer:
        while chunk := await file.read(1024 * 64):  # 64KB chunks
            size += len(chunk)
            if size > MAX_FILE_SIZE_BYTES:
                buffer.close()
                if dest_path.exists():
                    dest_path.unlink()
                raise HTTPException(
                    status_code=413,
                    detail=f"File size exceeds maximum limit of {MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB.",
                )
            buffer.write(chunk)

    logger.info(f"Safely saved file '{original_name}' as '{secure_filename}' ({size} bytes).")
    return original_name, str(dest_path), size


def extract_text_from_file(file_path: str) -> str:
    """
    Extract raw text from PDF, DOCX, or TXT file based on extension.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found at path: {file_path}")

    ext = path.suffix.lower()

    if ext == ".txt":
        return _extract_txt(path)
    elif ext == ".pdf":
        return _extract_pdf(path)
    elif ext == ".docx":
        return _extract_docx(path)
    else:
        raise ValueError(f"Unsupported file extension: {ext}")


def _extract_txt(path: Path) -> str:
    """Extract plain text handling common encodings."""
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc) as f:
                return clean_text(f.read())
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Unable to decode text file with standard encodings: {path.name}")


def _extract_pdf(path: Path) -> str:
    """Extract text from PDF using pypdf, falling back to pdfplumber or PyPDF2."""
    text_parts = []
    
    # Attempt 1: pypdf
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
        if text_parts:
            return clean_text("\n".join(text_parts))
    except Exception as e1:
        logger.warning(f"pypdf extraction failed for {path.name}: {e1}, trying pdfplumber fallback.")

    # Attempt 2: pdfplumber
    try:
        import pdfplumber
        with pdfplumber.open(str(path)) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    text_parts.append(t)
        if text_parts:
            return clean_text("\n".join(text_parts))
    except Exception as e2:
        logger.warning(f"pdfplumber extraction failed for {path.name}: {e2}, trying PyPDF2 fallback.")

    # Attempt 3: PyPDF2
    try:
        import PyPDF2
        with open(path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    text_parts.append(t)
        if text_parts:
            return clean_text("\n".join(text_parts))
    except Exception as e3:
        logger.warning(f"PyPDF2 extraction failed for {path.name}: {e3}")

    if not text_parts:
        logger.error(f"Failed to extract any text from PDF {path.name}")
        raise ValueError(f"Error parsing PDF document: Unable to extract text content.")

    return clean_text("\n".join(text_parts))


def _extract_docx(path: Path) -> str:
    """Extract text from Word document using python-docx."""
    try:
        import docx
        doc = docx.Document(str(path))
        text_parts = []
        for p in doc.paragraphs:
            if p.text:
                text_parts.append(p.text)
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_text:
                    text_parts.append(" | ".join(row_text))
        full_text = "\n".join(text_parts)
        return clean_text(full_text)
    except Exception as e:
        logger.error(f"Failed to extract text from DOCX {path.name}: {e}")
        raise ValueError(f"Error parsing DOCX document: {str(e)}")

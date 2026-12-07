"""Tests for PDF and document processing."""

import pytest
from pathlib import Path
from src.utils.file_utils import extract_text_from_file


def test_text_file_extraction(tmp_path):
    """Test extracting text from a plain text file."""
    test_file = tmp_path / "sample.txt"
    test_file.write_text("Senior Software Engineer with Python and FastAPI experience.", encoding="utf-8")
    
    extracted = extract_text_from_file(test_file)
    assert "Senior Software Engineer" in extracted
    assert "Python" in extracted


def test_empty_or_unsupported_file(tmp_path):
    """Test error handling for unsupported file extensions."""
    test_file = tmp_path / "sample.xyz"
    test_file.write_text("Unknown format", encoding="utf-8")
    
    with pytest.raises(ValueError, match="Unsupported file extension"):
        extract_text_from_file(test_file)

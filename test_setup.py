"""Test setup and verification script."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from loguru import logger


async def test_imports():
    """Test that all required packages can be imported."""
    logger.info("Testing package imports...")
    
    try:
        # Core packages
        import fastapi
        import uvicorn
        import sqlalchemy
        import pydantic
        logger.info("✓ Core packages imported successfully")
        
        # AI/ML packages
        import transformers
        import sentence_transformers
        import spacy
        import sklearn
        import numpy
        import pandas
        logger.info("✓ AI/ML packages imported successfully")
        
        # PDF processing
        import PyPDF2
        import pdfplumber
        logger.info("✓ PDF processing packages imported successfully")
        
        # Utilities
        import aiofiles
        import httpx
        import jinja2
        logger.info("✓ Utility packages imported successfully")
        
        return True
        
    except ImportError as e:
        logger.error(f"✗ Import error: {e}")
        return False


async def test_spacy_model():
    """Test spaCy model availability."""
    logger.info("Testing spaCy model...")
    
    try:
        import spacy
        nlp = spacy.load("en_core_web_sm")
        
        # Test processing
        doc = nlp("John Doe is a software engineer at Google.")
        entities = [(ent.text, ent.label_) for ent in doc.ents]
        logger.info(f"✓ spaCy model loaded successfully. Found entities: {entities}")
        return True
        
    except OSError as e:
        logger.error(f"✗ spaCy model not found: {e}")
        logger.info("Run: python -m spacy download en_core_web_sm")
        return False
    except Exception as e:
        logger.error(f"✗ spaCy error: {e}")
        return False


async def test_sentence_transformers():
    """Test sentence transformers model."""
    logger.info("Testing sentence transformers...")
    
    try:
        from sentence_transformers import SentenceTransformer
        
        # This will download the model if not present
        model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Test encoding
        sentences = ["Python programming", "Software development"]
        embeddings = model.encode(sentences)
        
        logger.info(f"✓ Sentence transformers working. Embedding shape: {embeddings.shape}")
        return True
        
    except Exception as e:
        logger.error(f"✗ Sentence transformers error: {e}")
        return False


async def test_pdf_processing():
    """Test PDF processing capabilities."""
    logger.info("Testing PDF processing...")
    
    try:
        import PyPDF2
        import pdfplumber
        
        # Create a simple test
        logger.info("✓ PDF processing libraries available")
        return True
        
    except Exception as e:
        logger.error(f"✗ PDF processing error: {e}")
        return False


async def test_database_setup():
    """Test database setup."""
    logger.info("Testing database setup...")
    
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.ext.asyncio import create_async_engine
        
        # Test SQLite connection
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        
        logger.info("✓ Database setup successful")
        return True
        
    except Exception as e:
        logger.error(f"✗ Database setup error: {e}")
        return False


async def main():
    """Run all tests."""
    logger.info("Starting AI Recruitment System setup verification...")
    
    tests = [
        test_imports,
        test_spacy_model,
        test_sentence_transformers,
        test_pdf_processing,
        test_database_setup,
    ]
    
    results = []
    for test in tests:
        try:
            result = await test()
            results.append(result)
        except Exception as e:
            logger.error(f"Test failed with exception: {e}")
            results.append(False)
    
    success_count = sum(results)
    total_count = len(results)
    
    logger.info(f"\nSetup verification complete: {success_count}/{total_count} tests passed")
    
    if success_count == total_count:
        logger.info("🎉 All tests passed! System is ready to use.")
        return True
    else:
        logger.warning("⚠️  Some tests failed. Please check the errors above.")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
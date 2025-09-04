"""Text cleaning and preprocessing utilities for CV and job description text."""

import re
import string
from typing import List, Dict, Set, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from loguru import logger


class TextType(Enum):
    """Type of text being processed."""
    CV = "cv"
    JOB_DESCRIPTION = "job_description"
    GENERAL = "general"


@dataclass
class CleaningConfig:
    """Configuration for text cleaning operations."""
    remove_extra_whitespace: bool = True
    normalize_unicode: bool = True
    remove_special_chars: bool = False
    preserve_line_breaks: bool = True
    remove_urls: bool = True
    remove_emails: bool = False
    remove_phone_numbers: bool = False
    fix_encoding_issues: bool = True
    standardize_quotes: bool = True
    remove_page_numbers: bool = True
    remove_headers_footers: bool = True
    min_line_length: int = 3
    max_line_length: int = 1000


class TextCleaner:
    """Advanced text cleaner for CV and job description processing."""
    
    def __init__(self):
        self.default_config = CleaningConfig()
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile regex patterns for better performance."""
        # URL patterns
        self.url_pattern = re.compile(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        )
        
        # Email patterns
        self.email_pattern = re.compile(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        )
        
        # Phone number patterns (various formats)
        self.phone_pattern = re.compile(
            r'(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}|'
            r'(?:\+?[1-9]{1,3}[-.\s]?)?(?:\([0-9]{1,4}\)[-.\s]?)?[0-9]{1,4}[-.\s]?[0-9]{1,4}[-.\s]?[0-9]{1,9}'
        )
        
        # Page number patterns
        self.page_number_pattern = re.compile(
            r'^\s*(?:page\s+)?(?:\d+\s*(?:of\s+\d+)?|\d+)\s*$',
            re.IGNORECASE | re.MULTILINE
        )
        
        # Header/footer patterns
        self.header_footer_pattern = re.compile(
            r'^\s*(?:confidential|proprietary|draft|page\s+\d+|©|\(c\)|copyright).*$',
            re.IGNORECASE | re.MULTILINE
        )
        
        # Multiple whitespace patterns
        self.multiple_spaces = re.compile(r' {2,}')
        self.multiple_newlines = re.compile(r'\n{3,}')
        self.tab_pattern = re.compile(r'\t+')
        
        # Encoding issue patterns
        self.encoding_patterns = {
            re.compile(r'â€™'): "'",
            re.compile(r'â€œ'): '"',
            re.compile(r'â€\x9d'): '"',
            re.compile(r'â€"'): '–',
            re.compile(r'â€"'): '—',
            re.compile(r'Â'): '',
            re.compile(r'â€¢'): '•',
        }
        
        # Quote standardization patterns
        self.quote_patterns = {
            re.compile(r'[""„‚]'): '"',
            re.compile(r'[''‛]'): "'",
        }
        
        # Common CV section headers
        self.cv_sections = {
            'experience', 'work experience', 'employment', 'professional experience',
            'education', 'academic background', 'qualifications',
            'skills', 'technical skills', 'core competencies', 'expertise',
            'certifications', 'certificates', 'licenses',
            'projects', 'key projects', 'notable projects',
            'achievements', 'accomplishments', 'awards',
            'references', 'contact', 'personal information'
        }
    
    def clean_text(
        self, 
        text: str, 
        text_type: TextType = TextType.GENERAL,
        config: Optional[CleaningConfig] = None
    ) -> str:
        """
        Clean and preprocess text based on type and configuration.
        
        Args:
            text: Raw text to clean
            text_type: Type of text (CV, job description, etc.)
            config: Cleaning configuration
            
        Returns:
            Cleaned text
        """
        if not text or not isinstance(text, str):
            return ""
        
        config = config or self.default_config
        
        logger.debug(f"Cleaning text of type {text_type.value}, length: {len(text)}")
        
        # Apply cleaning steps in order
        cleaned_text = text
        
        # Fix encoding issues first
        if config.fix_encoding_issues:
            cleaned_text = self._fix_encoding_issues(cleaned_text)
        
        # Normalize unicode
        if config.normalize_unicode:
            cleaned_text = self._normalize_unicode(cleaned_text)
        
        # Remove URLs
        if config.remove_urls:
            cleaned_text = self._remove_urls(cleaned_text)
        
        # Remove emails (optional)
        if config.remove_emails:
            cleaned_text = self._remove_emails(cleaned_text)
        
        # Remove phone numbers (optional)
        if config.remove_phone_numbers:
            cleaned_text = self._remove_phone_numbers(cleaned_text)
        
        # Remove page numbers
        if config.remove_page_numbers:
            cleaned_text = self._remove_page_numbers(cleaned_text)
        
        # Remove headers/footers
        if config.remove_headers_footers:
            cleaned_text = self._remove_headers_footers(cleaned_text)
        
        # Standardize quotes
        if config.standardize_quotes:
            cleaned_text = self._standardize_quotes(cleaned_text)
        
        # Clean whitespace
        if config.remove_extra_whitespace:
            cleaned_text = self._clean_whitespace(cleaned_text, config.preserve_line_breaks)
        
        # Filter lines by length
        cleaned_text = self._filter_lines_by_length(
            cleaned_text, 
            config.min_line_length, 
            config.max_line_length
        )
        
        # Remove special characters (if requested)
        if config.remove_special_chars:
            cleaned_text = self._remove_special_chars(cleaned_text)
        
        # Type-specific cleaning
        if text_type == TextType.CV:
            cleaned_text = self._clean_cv_specific(cleaned_text)
        elif text_type == TextType.JOB_DESCRIPTION:
            cleaned_text = self._clean_job_description_specific(cleaned_text)
        
        logger.debug(f"Text cleaned, final length: {len(cleaned_text)}")
        
        return cleaned_text.strip()
    
    def _fix_encoding_issues(self, text: str) -> str:
        """Fix common encoding issues."""
        for pattern, replacement in self.encoding_patterns.items():
            text = pattern.sub(replacement, text)
        return text
    
    def _normalize_unicode(self, text: str) -> str:
        """Normalize unicode characters."""
        import unicodedata
        return unicodedata.normalize('NFKD', text)
    
    def _remove_urls(self, text: str) -> str:
        """Remove URLs from text."""
        return self.url_pattern.sub('', text)
    
    def _remove_emails(self, text: str) -> str:
        """Remove email addresses from text."""
        return self.email_pattern.sub('[EMAIL]', text)
    
    def _remove_phone_numbers(self, text: str) -> str:
        """Remove phone numbers from text."""
        return self.phone_pattern.sub('[PHONE]', text)
    
    def _remove_page_numbers(self, text: str) -> str:
        """Remove page numbers."""
        return self.page_number_pattern.sub('', text)
    
    def _remove_headers_footers(self, text: str) -> str:
        """Remove common headers and footers."""
        return self.header_footer_pattern.sub('', text)
    
    def _standardize_quotes(self, text: str) -> str:
        """Standardize quote characters."""
        for pattern, replacement in self.quote_patterns.items():
            text = pattern.sub(replacement, text)
        return text
    
    def _clean_whitespace(self, text: str, preserve_line_breaks: bool = True) -> str:
        """Clean excessive whitespace."""
        # Replace tabs with spaces
        text = self.tab_pattern.sub(' ', text)
        
        # Remove multiple spaces
        text = self.multiple_spaces.sub(' ', text)
        
        if preserve_line_breaks:
            # Reduce multiple newlines to double newlines
            text = self.multiple_newlines.sub('\n\n', text)
        else:
            # Replace all newlines with spaces
            text = text.replace('\n', ' ')
            text = self.multiple_spaces.sub(' ', text)
        
        return text
    
    def _filter_lines_by_length(self, text: str, min_length: int, max_length: int) -> str:
        """Filter lines by length criteria."""
        lines = text.split('\n')
        filtered_lines = []
        
        for line in lines:
            line = line.strip()
            if min_length <= len(line) <= max_length:
                filtered_lines.append(line)
            elif len(line) > max_length:
                # Split very long lines at sentence boundaries
                sentences = re.split(r'[.!?]+', line)
                for sentence in sentences:
                    sentence = sentence.strip()
                    if min_length <= len(sentence) <= max_length:
                        filtered_lines.append(sentence)
        
        return '\n'.join(filtered_lines)
    
    def _remove_special_chars(self, text: str) -> str:
        """Remove special characters (keep alphanumeric and basic punctuation)."""
        # Keep letters, numbers, and basic punctuation
        allowed_chars = string.ascii_letters + string.digits + ' .,!?;:()\n\t-_@'
        return ''.join(char for char in text if char in allowed_chars)
    
    def _clean_cv_specific(self, text: str) -> str:
        """Apply CV-specific cleaning."""
        # Remove common CV artifacts
        cv_artifacts = [
            r'curriculum vitae',
            r'resume',
            r'cv\s*$',
            r'page\s+\d+\s+of\s+\d+',
            r'confidential',
            r'references available upon request',
        ]
        
        for pattern in cv_artifacts:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # Standardize section headers
        text = self._standardize_cv_sections(text)
        
        return text
    
    def _clean_job_description_specific(self, text: str) -> str:
        """Apply job description-specific cleaning."""
        # Remove common JD artifacts
        jd_artifacts = [
            r'job description',
            r'position description',
            r'equal opportunity employer',
            r'eoe',
            r'we are an equal opportunity employer',
        ]
        
        for pattern in jd_artifacts:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        return text
    
    def _standardize_cv_sections(self, text: str) -> str:
        """Standardize CV section headers."""
        lines = text.split('\n')
        standardized_lines = []
        
        for line in lines:
            line_lower = line.lower().strip()
            
            # Check if line is a section header
            if line_lower in self.cv_sections:
                # Standardize the header format
                standardized_lines.append(f"\n{line.upper()}\n")
            else:
                standardized_lines.append(line)
        
        return '\n'.join(standardized_lines)
    
    def extract_contact_info(self, text: str) -> Dict[str, Optional[str]]:
        """
        Extract contact information from text.
        
        Args:
            text: Text to extract contact info from
            
        Returns:
            Dictionary with contact information
        """
        contact_info = {
            'email': None,
            'phone': None,
            'linkedin': None,
            'github': None,
            'website': None
        }
        
        # Extract email
        email_match = self.email_pattern.search(text)
        if email_match:
            contact_info['email'] = email_match.group()
        
        # Extract phone
        phone_match = self.phone_pattern.search(text)
        if phone_match:
            contact_info['phone'] = phone_match.group()
        
        # Extract LinkedIn
        linkedin_pattern = re.compile(
            r'(?:linkedin\.com/in/|linkedin\.com/pub/)([a-zA-Z0-9\-]+)',
            re.IGNORECASE
        )
        linkedin_match = linkedin_pattern.search(text)
        if linkedin_match:
            contact_info['linkedin'] = f"https://linkedin.com/in/{linkedin_match.group(1)}"
        
        # Extract GitHub
        github_pattern = re.compile(
            r'(?:github\.com/)([a-zA-Z0-9\-]+)',
            re.IGNORECASE
        )
        github_match = github_pattern.search(text)
        if github_match:
            contact_info['github'] = f"https://github.com/{github_match.group(1)}"
        
        # Extract website
        website_pattern = re.compile(
            r'(?:www\.|https?://)([a-zA-Z0-9\-\.]+\.[a-zA-Z]{2,})',
            re.IGNORECASE
        )
        website_match = website_pattern.search(text)
        if website_match:
            contact_info['website'] = website_match.group()
        
        return contact_info
    
    def extract_sections(self, text: str, text_type: TextType = TextType.CV) -> Dict[str, str]:
        """
        Extract sections from structured text.
        
        Args:
            text: Text to extract sections from
            text_type: Type of text
            
        Returns:
            Dictionary with section names and content
        """
        sections = {}
        
        if text_type == TextType.CV:
            sections = self._extract_cv_sections(text)
        elif text_type == TextType.JOB_DESCRIPTION:
            sections = self._extract_jd_sections(text)
        
        return sections
    
    def _extract_cv_sections(self, text: str) -> Dict[str, str]:
        """Extract CV sections."""
        sections = {}
        lines = text.split('\n')
        current_section = 'summary'
        current_content = []
        
        section_patterns = {
            'experience': r'(?:work\s+)?experience|employment|professional\s+experience',
            'education': r'education|academic\s+background|qualifications',
            'skills': r'skills|technical\s+skills|core\s+competencies|expertise',
            'certifications': r'certifications?|certificates?|licenses?',
            'projects': r'projects?|key\s+projects?',
            'achievements': r'achievements?|accomplishments?|awards?',
        }
        
        for line in lines:
            line_lower = line.lower().strip()
            
            # Check if this line is a section header
            section_found = None
            for section_name, pattern in section_patterns.items():
                if re.match(f'^{pattern}\\s*:?\\s*$', line_lower):
                    section_found = section_name
                    break
            
            if section_found:
                # Save previous section
                if current_content:
                    sections[current_section] = '\n'.join(current_content).strip()
                
                # Start new section
                current_section = section_found
                current_content = []
            else:
                # Add to current section
                if line.strip():
                    current_content.append(line)
        
        # Save last section
        if current_content:
            sections[current_section] = '\n'.join(current_content).strip()
        
        return sections
    
    def _extract_jd_sections(self, text: str) -> Dict[str, str]:
        """Extract job description sections."""
        sections = {}
        lines = text.split('\n')
        current_section = 'description'
        current_content = []
        
        section_patterns = {
            'responsibilities': r'responsibilities|duties|role|what\s+you.ll\s+do',
            'requirements': r'requirements|qualifications|what\s+we.re\s+looking\s+for',
            'skills': r'skills|technical\s+requirements|competencies',
            'benefits': r'benefits|what\s+we\s+offer|perks',
            'company': r'about\s+(?:us|the\s+company)|company\s+overview',
        }
        
        for line in lines:
            line_lower = line.lower().strip()
            
            # Check if this line is a section header
            section_found = None
            for section_name, pattern in section_patterns.items():
                if re.match(f'^{pattern}\\s*:?\\s*$', line_lower):
                    section_found = section_name
                    break
            
            if section_found:
                # Save previous section
                if current_content:
                    sections[current_section] = '\n'.join(current_content).strip()
                
                # Start new section
                current_section = section_found
                current_content = []
            else:
                # Add to current section
                if line.strip():
                    current_content.append(line)
        
        # Save last section
        if current_content:
            sections[current_section] = '\n'.join(current_content).strip()
        
        return sections
    
    def get_text_statistics(self, text: str) -> Dict:
        """
        Get statistics about the text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with text statistics
        """
        if not text:
            return {}
        
        lines = text.split('\n')
        words = text.split()
        
        stats = {
            'character_count': len(text),
            'word_count': len(words),
            'line_count': len(lines),
            'paragraph_count': len([line for line in lines if line.strip()]),
            'average_words_per_line': len(words) / len(lines) if lines else 0,
            'average_chars_per_word': len(text) / len(words) if words else 0,
            'unique_words': len(set(word.lower() for word in words)),
            'vocabulary_richness': len(set(word.lower() for word in words)) / len(words) if words else 0,
        }
        
        return stats


# Global text cleaner instance
text_cleaner = TextCleaner()
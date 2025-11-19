"""Document processing for various file types."""
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import chardet
from bs4 import BeautifulSoup


class DocumentProcessor:
    """Processes documents and extracts text content."""

    # Supported file extensions
    SUPPORTED_EXTENSIONS = {
        '.txt', '.md', '.py', '.js', '.ts', '.jsx', '.tsx',
        '.java', '.cpp', '.c', '.h', '.hpp', '.cs', '.go',
        '.rs', '.rb', '.php', '.html', '.css', '.json',
        '.xml', '.yaml', '.yml', '.sh', '.bash', '.sql',
        '.r', '.swift', '.kt', '.scala', '.lua', '.pl',
        '.doc', '.docx', '.pdf'
    }

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize document processor.

        Args:
            chunk_size: Maximum size of text chunks
            chunk_overlap: Overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def process_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """
        Process a single file and extract content.

        Args:
            file_path: Path to the file

        Returns:
            Dictionary with file content and metadata, or None if unsupported
        """
        if not file_path.is_file():
            return None

        extension = file_path.suffix.lower()
        if extension not in self.SUPPORTED_EXTENSIONS:
            return None

        try:
            # Extract text based on file type
            if extension == '.pdf':
                text = self._extract_pdf(file_path)
            elif extension in {'.doc', '.docx'}:
                text = self._extract_docx(file_path)
            elif extension == '.html':
                text = self._extract_html(file_path)
            else:
                text = self._extract_text(file_path)

            if not text or not text.strip():
                return None

            return {
                'content': text,
                'metadata': {
                    'source': str(file_path),
                    'filename': file_path.name,
                    'extension': extension,
                    'size': file_path.stat().st_size
                }
            }

        except Exception as e:
            print(f"Error processing {file_path}: {e}")
            return None

    def _extract_text(self, file_path: Path) -> str:
        """Extract text from plain text files."""
        # Detect encoding
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            result = chardet.detect(raw_data)
            encoding = result['encoding'] or 'utf-8'

        # Read with detected encoding
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return f.read()
        except Exception:
            # Fallback to utf-8 with error handling
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()

    def _extract_html(self, file_path: Path) -> str:
        """Extract text from HTML files."""
        text = self._extract_text(file_path)
        soup = BeautifulSoup(text, 'html.parser')

        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()

        return soup.get_text(separator='\n', strip=True)

    def _extract_pdf(self, file_path: Path) -> str:
        """Extract text from PDF files."""
        try:
            from pypdf import PdfReader

            reader = PdfReader(file_path)
            text = []

            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)

            return '\n\n'.join(text)
        except ImportError:
            print("pypdf not installed. Skipping PDF file.")
            return ""
        except Exception as e:
            print(f"Error extracting PDF: {e}")
            return ""

    def _extract_docx(self, file_path: Path) -> str:
        """Extract text from DOCX files."""
        try:
            from docx import Document

            doc = Document(file_path)
            text = []

            for para in doc.paragraphs:
                if para.text.strip():
                    text.append(para.text)

            return '\n\n'.join(text)
        except ImportError:
            print("python-docx not installed. Skipping DOCX file.")
            return ""
        except Exception as e:
            print(f"Error extracting DOCX: {e}")
            return ""

    def chunk_text(self, text: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Split text into chunks with overlap.

        Args:
            text: Text to chunk
            metadata: Metadata for the document

        Returns:
            List of chunks with metadata
        """
        chunks = []
        start = 0
        chunk_index = 0

        while start < len(text):
            end = start + self.chunk_size

            # Try to find a good break point (newline or period)
            if end < len(text):
                # Look for newline
                newline_pos = text.rfind('\n', start, end)
                if newline_pos != -1 and newline_pos > start + self.chunk_size // 2:
                    end = newline_pos
                else:
                    # Look for period
                    period_pos = text.rfind('. ', start, end)
                    if period_pos != -1 and period_pos > start + self.chunk_size // 2:
                        end = period_pos + 1

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunk_metadata = metadata.copy()
                chunk_metadata['chunk_index'] = chunk_index
                chunk_metadata['chunk_start'] = start
                chunk_metadata['chunk_end'] = end

                chunks.append({
                    'content': chunk_text,
                    'metadata': chunk_metadata
                })

                chunk_index += 1

            # Move to next chunk with overlap
            start = end - self.chunk_overlap if end < len(text) else end

            # Avoid infinite loop
            if start >= len(text):
                break

        return chunks

    def process_and_chunk_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Process a file and split it into chunks.

        Args:
            file_path: Path to the file

        Returns:
            List of document chunks
        """
        doc = self.process_file(file_path)

        if not doc:
            return []

        return self.chunk_text(doc['content'], doc['metadata'])

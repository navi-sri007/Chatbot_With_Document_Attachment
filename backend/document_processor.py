from PyPDF2 import PdfReader
import os

class DocumentProcessor:
    def __init__(self):
        self.supported_formats = ['.pdf', '.txt', '.docx']
    
    def extract_text(self, filepath):
        """
        Extract text from uploaded documents
        Supports PDF, TXT, and DOCX files
        """
        file_extension = os.path.splitext(filepath)[1].lower()
        
        if file_extension == '.pdf':
            return self.extract_pdf_text(filepath)
        elif file_extension == '.txt':
            return self.extract_txt_text(filepath)
        elif file_extension == '.docx':
            return self.extract_docx_text(filepath)
        else:
            return f"Unsupported file format: {file_extension}. Please upload PDF, TXT, or DOCX."
    
    def extract_pdf_text(self, filepath):
        """Extract text from PDF file"""
        try:
            reader = PdfReader(filepath)
            text = ""
            for page_num, page in enumerate(reader.pages, 1):
                page_text = page.extract_text()
                if page_text:
                    text += f"\n--- Page {page_num} ---\n{page_text}"
                else:
                    text += f"\n--- Page {page_num} ---\n[No text extracted from this page]"
            return text if text.strip() else "No text could be extracted from this PDF. It might be scanned or image-based."
        except Exception as e:
            return f"Error reading PDF: {str(e)}"
    
    def extract_txt_text(self, filepath):
        """Extract text from TXT file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            try:
                with open(filepath, 'r', encoding='latin-1') as file:
                    return file.read()
            except Exception as e:
                return f"Error reading text file with different encodings: {str(e)}"
        except Exception as e:
            return f"Error reading text file: {str(e)}"
    
    def extract_docx_text(self, filepath):
        """Extract text from DOCX file"""
        try:
            from docx import Document
            doc = Document(filepath)
            text = ""
            for  paragraph in enumerate(doc.paragraphs, 1):
                if paragraph.text.strip():
                    text += f"{paragraph.text}\n"
            return text if text.strip() else "No text content found in the DOCX file."
        except ImportError:
            return "python-docx package not installed. Install with: pip install python-docx"
        except Exception as e:
            return f"Error reading DOCX file: {str(e)}"
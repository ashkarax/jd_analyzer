import io
from pypdf import PdfReader
from fastapi import HTTPException

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Parses a PDF file from memory and extracts all visible text content.
    """
    try:
        pdf_file = io.BytesIO(file_bytes)
        reader = PdfReader(pdf_file)
        extracted_text = ""
        
        for page in reader.pages:
            text = page.extract_text()
            if text:
                extracted_text += text + "\n"
                
        if not extracted_text.strip():
            raise HTTPException(
                status_code=400, 
                detail="The uploaded PDF seems to be empty or contains only unscannable images."
            )
            
        return extracted_text.strip()
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=400, detail=f"Failed to parse PDF document: {str(e)}")
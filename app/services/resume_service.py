
from PyPDF2 import PdfReader
from fastapi import UploadFile

def extract_text_from_file(file: UploadFile) -> str:
    """
    Extract plain text from uploaded resume file (PDF or DOCX).
    """
    content = ""

    if file.filename.endswith(".pdf"):
        reader = PdfReader(file.file)
        for page in reader.pages:
            content += page.extract_text()

    else:
        raise ValueError("Unsupported file format. Please upload PDF or DOCX.")

    return content.strip()

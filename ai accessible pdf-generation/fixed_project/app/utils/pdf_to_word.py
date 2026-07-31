"""
pdf_to_word.py
--------------
Converts a PDF back into an editable Word (.docx) file, using pdf2docx
(built on PyMuPDF). Unlike WeasyPrint, this doesn't need any separate
native GTK install on Windows -- the PDF engine ships inside the wheel,
so `pip install -r requirements.txt` is genuinely all that's needed.
"""

try:
    from pdf2docx import Converter
    PDF2DOCX_IMPORT_ERROR = None
except ImportError as e:
    Converter = None
    PDF2DOCX_IMPORT_ERROR = str(e)


class PdfToWordEngineNotAvailable(RuntimeError):
    pass


def convert_pdf_to_docx(pdf_path, docx_path):
    """Convert pdf_path into docx_path. Returns the page count."""
    if Converter is None:
        raise PdfToWordEngineNotAvailable(
            "The pdf2docx package isn't installed.\n\n"
            "Fix it by running (with your virtual environment activated):\n"
            "  pip install -r requirements.txt\n\n"
            f"Original error: {PDF2DOCX_IMPORT_ERROR}"
        )

    cv = Converter(pdf_path)
    try:
        page_count = len(cv.fitz_doc)
        cv.convert(docx_path)
    finally:
        cv.close()
    return page_count

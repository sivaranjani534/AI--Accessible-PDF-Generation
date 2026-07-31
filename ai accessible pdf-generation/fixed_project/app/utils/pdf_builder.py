"""
pdf_builder.py
--------------
Turns the reviewed, accessible HTML into a final PDF using WeasyPrint.

WeasyPrint keeps <img alt="..."> text as the image's alternate
description in the PDF, respects heading order/semantics from the
HTML, and (on recent versions) can target the PDF/UA-1 accessible PDF
variant. This is what gives the output document a real, checkable
accessibility structure instead of just "looking" like a PDF.
"""

try:
    from weasyprint import HTML
    WEASYPRINT_IMPORT_ERROR = None
except OSError as e:
    # This is the #1 real-world failure on Windows: WeasyPrint needs the
    # native GTK3 libraries (Pango/Cairo/GDK-Pixbuf) to even import, and
    # raises an OSError about a missing DLL (e.g. "gobject-2.0-0") if the
    # GTK3 runtime isn't installed. We don't want that to crash the whole
    # Flask app on startup -- we catch it here and raise a clear, friendly
    # error only when someone actually tries to build a PDF.
    HTML = None
    WEASYPRINT_IMPORT_ERROR = str(e)

BASE_CSS = """
@page {
    size: A4;
    margin: 2.2cm;
}
body {
    font-family: 'Segoe UI', Arial, sans-serif;
    line-height: 1.5;
    color: #1a1a1a;
}
h1, h2, h3 { color: #14121F; }
img { max-width: 100%; }
a { color: #0b5fff; }
"""


class PdfEngineNotAvailable(RuntimeError):
    """Raised when WeasyPrint could not be imported (usually missing GTK3 on Windows)."""
    pass


def build_accessible_pdf(html_content, output_path, title="Accessible Document"):
    if HTML is None:
        raise PdfEngineNotAvailable(
            "WeasyPrint could not load its native libraries (GTK3: Pango/Cairo/"
            "GDK-Pixbuf). This is a one-time setup step on Windows, not a bug in "
            "the app.\n\n"
            "Fix it by installing the GTK3 runtime, then RESTART your terminal "
            "(and VS Code) so the new PATH is picked up:\n"
            "  https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases\n\n"
            "After installing, run check_setup.py again to confirm it's fixed.\n\n"
            f"Original error: {WEASYPRINT_IMPORT_ERROR}"
        )

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
</head>
<body>
{html_content}
</body>
</html>"""

    html_doc = HTML(string=full_html)

    try:
        # Newer WeasyPrint versions support tagged, screen-reader-friendly
        # PDF/UA output directly.
        html_doc.write_pdf(output_path, stylesheets=[_stylesheet()], pdf_variant="pdf/ua-1")
    except TypeError:
        # Older WeasyPrint without pdf_variant support -- still produces
        # a valid PDF with alt text preserved on images.
        html_doc.write_pdf(output_path, stylesheets=[_stylesheet()])


def _stylesheet():
    from weasyprint import CSS
    return CSS(string=BASE_CSS)

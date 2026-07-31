"""
app.py
------
AI-Empowered Document Accessibility & Conversion Suite
Flask app entry point.

Module 1 -- Word -> Accessible PDF:
  1. GET  /               -> upload form
  2. POST /upload         -> save .docx, convert to HTML, extract images/links,
                              run AI suggestions, store everything in SQLite,
                              redirect to the review screen
  3. GET  /review/<id>    -> show images + suggested alt text (editable),
                              links + suggested text (editable)
  4. POST /review/<id>    -> save the reviewer's final text, build the
                              accessible tagged PDF, mark document as done
  5. GET  /result/<id>    -> download link + summary
  6. GET  /download/<id>  -> serve the generated PDF

Module 2 -- PDF -> Word:
  7. GET  /pdf-to-word         -> upload form
  8. POST /convert-pdf-to-word -> convert uploaded PDF to .docx, store record
  9. GET  /pdf-result/<id>     -> download link + summary
 10. GET  /download-docx/<id>  -> serve the generated .docx

 11. GET  /history       -> combined list of all past conversions (both modules)
"""

import os
from flask import (
    Flask, render_template, request, redirect, url_for, send_from_directory, flash
)
from werkzeug.utils import secure_filename

import database as db
from utils import docx_converter, ai_suggestions, pdf_builder, pdf_to_word

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-me"
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB upload limit

db.init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("docx_file")
    if not file or file.filename == "":
        flash("Please choose a .docx file first.")
        return redirect(url_for("index"))

    if not file.filename.lower().endswith(".docx"):
        flash("Only .docx files are supported.")
        return redirect(url_for("index"))

    filename = secure_filename(file.filename)
    saved_path = os.path.join(UPLOAD_DIR, filename)
    file.save(saved_path)

    # 1. DOCX -> HTML
    html = docx_converter.convert_docx_to_html(saved_path)

    # 2. Extract images & links
    images, links = docx_converter.extract_images_and_links(html)

    # 3. Create the DB record for this document
    doc_id = db.create_document(filename)

    # Save the raw html to disk (used again after review)
    html_path = os.path.join(UPLOAD_DIR, f"{doc_id}.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    db.update_document(doc_id, html_path=html_path, status="reviewing")

    # 4. AI-generate draft alt text for images
    for img in images:
        alt_text = ai_suggestions.generate_alt_text(img["data_uri"], img["index"])
        db.add_image(doc_id, img["index"], img["data_uri"], alt_text)

    # 5. AI-generate draft descriptive text for vague links
    for link in links:
        suggestion = ai_suggestions.generate_link_text(link["text"], link["href"])
        db.add_link(doc_id, link["index"], link["href"], link["text"], suggestion)

    return redirect(url_for("review", doc_id=doc_id))


@app.route("/review/<int:doc_id>")
def review(doc_id):
    document = db.get_document(doc_id)
    if document is None:
        flash("Document not found.")
        return redirect(url_for("index"))

    images = db.get_images(doc_id)
    links = db.get_links(doc_id)
    return render_template("review.html", document=document, images=images, links=links)


@app.route("/review/<int:doc_id>", methods=["POST"])
def save_review(doc_id):
    document = db.get_document(doc_id)
    if document is None:
        flash("Document not found.")
        return redirect(url_for("index"))

    images = db.get_images(doc_id)
    links = db.get_links(doc_id)

    alt_text_map = {}
    for img in images:
        field = f"alt_{img['image_index']}"
        final_text = request.form.get(field, img["ai_alt_text"] or "")
        db.update_image_alt_text(img["id"], final_text)
        alt_text_map[img["image_index"]] = final_text

    link_text_map = {}
    for link in links:
        field = f"link_{link['link_index']}"
        final_text = request.form.get(field, link["ai_suggested_text"] or "")
        db.update_link_text(link["id"], final_text)
        link_text_map[link["link_index"]] = final_text

    # Rebuild HTML with the reviewer's final alt text / link text applied
    with open(document["html_path"], "r", encoding="utf-8") as f:
        raw_html = f.read()

    final_html = docx_converter.apply_alt_text_and_link_text(
        raw_html, alt_text_map, link_text_map
    )

    # Build the accessible, tagged PDF
    pdf_filename = f"{doc_id}_accessible.pdf"
    pdf_path = os.path.join(OUTPUT_DIR, pdf_filename)
    title = os.path.splitext(document["original_filename"])[0]

    try:
        pdf_builder.build_accessible_pdf(final_html, pdf_path, title=title)
    except pdf_builder.PdfEngineNotAvailable as e:
        # Friendly page instead of a raw crash/traceback in the browser.
        return render_template("error.html", error_message=str(e)), 500

    db.update_document(doc_id, status="done", pdf_path=pdf_path)

    return redirect(url_for("result", doc_id=doc_id))


@app.route("/result/<int:doc_id>")
def result(doc_id):
    document = db.get_document(doc_id)
    if document is None:
        flash("Document not found.")
        return redirect(url_for("index"))
    images = db.get_images(doc_id)
    links = db.get_links(doc_id)
    return render_template("result.html", document=document, images=images, links=links)


@app.route("/download/<int:doc_id>")
def download(doc_id):
    document = db.get_document(doc_id)
    if document is None or not document["pdf_path"]:
        flash("Nothing to download yet.")
        return redirect(url_for("index"))
    directory, filename = os.path.split(document["pdf_path"])
    return send_from_directory(directory, filename, as_attachment=True)


# ---------------------------------------------------------------------------
# Module 2: PDF -> Word
# ---------------------------------------------------------------------------

@app.route("/pdf-to-word")
def pdf_to_word_form():
    return render_template("pdf_to_word.html")


@app.route("/convert-pdf-to-word", methods=["POST"])
def convert_pdf_to_word():
    file = request.files.get("pdf_file")
    if not file or file.filename == "":
        flash("Please choose a .pdf file first.")
        return redirect(url_for("pdf_to_word_form"))

    if not file.filename.lower().endswith(".pdf"):
        flash("Only .pdf files are supported here.")
        return redirect(url_for("pdf_to_word_form"))

    filename = secure_filename(file.filename)
    saved_path = os.path.join(UPLOAD_DIR, f"pdf2word_{filename}")
    file.save(saved_path)

    job_id = db.create_pdf2word_job(filename)
    docx_filename = f"{job_id}_converted.docx"
    docx_path = os.path.join(OUTPUT_DIR, docx_filename)

    try:
        page_count = pdf_to_word.convert_pdf_to_docx(saved_path, docx_path)
    except pdf_to_word.PdfToWordEngineNotAvailable as e:
        db.update_pdf2word_job(job_id, status="failed")
        return render_template("error.html", error_message=str(e)), 500

    db.update_pdf2word_job(
        job_id, status="done", docx_path=docx_path, page_count=page_count
    )
    return redirect(url_for("pdf_to_word_result", job_id=job_id))


@app.route("/pdf-result/<int:job_id>")
def pdf_to_word_result(job_id):
    job = db.get_pdf2word_job(job_id)
    if job is None:
        flash("Conversion not found.")
        return redirect(url_for("pdf_to_word_form"))
    return render_template("pdf_to_word_result.html", job=job)


@app.route("/download-docx/<int:job_id>")
def download_docx(job_id):
    job = db.get_pdf2word_job(job_id)
    if job is None or not job["docx_path"]:
        flash("Nothing to download yet.")
        return redirect(url_for("pdf_to_word_form"))
    directory, filename = os.path.split(job["docx_path"])
    return send_from_directory(directory, filename, as_attachment=True)


@app.route("/history")
def history():
    documents = db.list_all_history()
    return render_template("history.html", documents=documents)


@app.errorhandler(500)
def handle_500(e):
    original = getattr(e, "original_exception", e)
    return render_template("error.html", error_message=str(original)), 500


if __name__ == "__main__":
    app.run(debug=True)

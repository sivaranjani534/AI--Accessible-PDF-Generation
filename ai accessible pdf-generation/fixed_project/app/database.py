"""
database.py
-----------
Small SQLite data-access layer for the app.
Everything the app needs to remember (documents, extracted images,
extracted links, and review status) lives in a single SQL database
called database.db, created automatically on first run.
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "database.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they do not already exist."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_filename TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'uploaded',
            html_path TEXT,
            pdf_path TEXT,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            image_index INTEGER NOT NULL,
            data_uri TEXT NOT NULL,
            ai_alt_text TEXT,
            final_alt_text TEXT,
            reviewed INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (document_id) REFERENCES documents (id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            link_index INTEGER NOT NULL,
            href TEXT NOT NULL,
            original_text TEXT,
            ai_suggested_text TEXT,
            final_text TEXT,
            reviewed INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (document_id) REFERENCES documents (id)
        )
    """)

    # Separate, simple table for the PDF -> Word conversion module.
    # This flow has no AI-review step, so it doesn't need the images/links
    # tables -- just track the file and its converted output.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS pdf2word_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_filename TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'processing',
            docx_path TEXT,
            page_count INTEGER,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# ---------- documents ----------

def create_document(original_filename):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO documents (original_filename, status, created_at) VALUES (?, ?, ?)",
        (original_filename, "uploaded", datetime.utcnow().isoformat()),
    )
    conn.commit()
    doc_id = cur.lastrowid
    conn.close()
    return doc_id


def update_document(doc_id, **fields):
    if not fields:
        return
    conn = get_connection()
    cur = conn.cursor()
    columns = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [doc_id]
    cur.execute(f"UPDATE documents SET {columns} WHERE id = ?", values)
    conn.commit()
    conn.close()


def get_document(doc_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
    row = cur.fetchone()
    conn.close()
    return row


def list_documents():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM documents ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------- images ----------

def add_image(document_id, image_index, data_uri, ai_alt_text):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO images (document_id, image_index, data_uri, ai_alt_text, final_alt_text)
           VALUES (?, ?, ?, ?, ?)""",
        (document_id, image_index, data_uri, ai_alt_text, ai_alt_text),
    )
    conn.commit()
    conn.close()


def get_images(document_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM images WHERE document_id = ? ORDER BY image_index", (document_id,)
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def update_image_alt_text(image_id, final_alt_text):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE images SET final_alt_text = ?, reviewed = 1 WHERE id = ?",
        (final_alt_text, image_id),
    )
    conn.commit()
    conn.close()


# ---------- links ----------

def add_link(document_id, link_index, href, original_text, ai_suggested_text):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO links (document_id, link_index, href, original_text, ai_suggested_text, final_text)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (document_id, link_index, href, original_text, ai_suggested_text, ai_suggested_text),
    )
    conn.commit()
    conn.close()


def get_links(document_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM links WHERE document_id = ? ORDER BY link_index", (document_id,)
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def update_link_text(link_id, final_text):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE links SET final_text = ?, reviewed = 1 WHERE id = ?",
        (final_text, link_id),
    )
    conn.commit()
    conn.close()


# ---------- pdf2word_jobs (PDF -> Word module) ----------

def create_pdf2word_job(original_filename):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO pdf2word_jobs (original_filename, status, created_at) VALUES (?, ?, ?)",
        (original_filename, "processing", datetime.utcnow().isoformat()),
    )
    conn.commit()
    job_id = cur.lastrowid
    conn.close()
    return job_id


def update_pdf2word_job(job_id, **fields):
    if not fields:
        return
    conn = get_connection()
    cur = conn.cursor()
    columns = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [job_id]
    cur.execute(f"UPDATE pdf2word_jobs SET {columns} WHERE id = ?", values)
    conn.commit()
    conn.close()


def get_pdf2word_job(job_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM pdf2word_jobs WHERE id = ?", (job_id,))
    row = cur.fetchone()
    conn.close()
    return row


def list_pdf2word_jobs():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM pdf2word_jobs ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    return rows


def list_all_history():
    """
    Combine both conversion types into one list for the /history page,
    each tagged with its kind, sorted newest first.
    """
    combined = []
    for doc in list_documents():
        combined.append({
            "id": doc["id"],
            "kind": "word_to_pdf",
            "kind_label": "Word → PDF",
            "original_filename": doc["original_filename"],
            "status": doc["status"],
            "created_at": doc["created_at"],
        })
    for job in list_pdf2word_jobs():
        combined.append({
            "id": job["id"],
            "kind": "pdf_to_word",
            "kind_label": "PDF → Word",
            "original_filename": job["original_filename"],
            "status": job["status"],
            "created_at": job["created_at"],
        })
    combined.sort(key=lambda r: r["created_at"], reverse=True)
    return combined

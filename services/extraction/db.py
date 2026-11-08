"""SQLite storage for the Extraction service.

Why SQLite: the team chose it in "ADR-004"
It needs no separate database server, the whole database is one file and it will beenough for the small number of MARP PDFs we process.
Why two tables: one row describes a PDF version, many rows hold its pages.
every extracted pdf *version* is identified by (document_id, content_hash).
"""
import os                                   # to create the data folder if it is missing"
import sqlite3  # SQLite is built into Python, nothing to install
from datetime import datetime, timezone     # to record when a version was extracted
import config                               # our settings file (DB_PATH comes from there)

def get_conn(path=None):
    #Open (or create) the database file and return a connection to it
    path = path or config.DB_PATH  # use the given path, otherwise the default one
    folder = os.path.dirname(path)          
    if folder:                          
        os.makedirs(folder, exist_ok=True)  # create the folder -- no error if it exists
    return sqlite3.connect(path)            # opens the file, or creates it on first use

def init_db(conn):
    conn.executescript("""
    -- One row per VERSION of a PDF. A changed PDF gets a new row, the old one stays,
    -- because ADR-001 says Extraction maintains document versions.
    CREATE TABLE IF NOT EXISTS document_versions (
        document_id  TEXT NOT NULL,     -- ID given by Ingestion, e.g. "marp-001"
        content_hash TEXT NOT NULL,     -- fingerprint of the PDF file (changes if the PDF changes)
        title        TEXT,              -- document title from the event
        url          TEXT,              -- where the PDF was downloaded from (used in citations)
        page_count   INTEGER NOT NULL,  -- how many pages were extracted
        extracted_at TEXT NOT NULL,     -- timestamp, stored as ISO text (SQLite has no date type)
        PRIMARY KEY (document_id, content_hash)  -- the same version can only exist once
    );
    -- One row per PAGE. We keep page numbers because the chatbot must cite "page 12".
    CREATE TABLE IF NOT EXISTS pages (
        document_id  TEXT NOT NULL,
        content_hash TEXT NOT NULL,
        page_number  INTEGER NOT NULL,  -- starts at 1, like the page numbers a reader sees
        text         TEXT NOT NULL,     -- the extracted text of that page
        PRIMARY KEY (document_id, content_hash, page_number),
        FOREIGN KEY (document_id, content_hash)  -- a page must belong to an existing version
            REFERENCES document_versions (document_id, content_hash)
    );
    """)    
    conn.commit()         


def version_exists(conn, document_id, content_hash):
    """True if we already stored exactly this version of this document."""
    row = conn.execute(
        "SELECT 1 FROM document_versions WHERE document_id = ? AND content_hash = ?",
        (document_id, content_hash),    # the ? marks are filled in safely (no SQL injection)
    ).fetchone()                        # first matching row, or None if nothing matches
    return row is not None              # found something -> already stored


def save_version(conn, document_id, content_hash, title, url, pages):
    """Store one version and all its pages. pages = list of (page_number, text)."""
    with conn:  # transaction: everything inside is saved together, or (on error) undone.
        #         This stops us ending up with a version row but only half of its pages.
        conn.execute(
            "INSERT INTO document_versions VALUES (?, ?, ?, ?, ?, ?)",
            (document_id, content_hash, title, url, len(pages),   # len(pages) = page count
             datetime.now(timezone.utc).isoformat()),             # UTC avoids timezone confusion
        )
        conn.executemany(               # runs the same INSERT once per page
            "INSERT INTO pages VALUES (?, ?, ?, ?)",
            [(document_id, content_hash, number, text) for number, text in pages],
        )


def get_version_pages(conn, document_id, content_hash):
    """Read a version back, shaped exactly like docs/api-contracts.md. None if unknown."""
    meta = conn.execute(                # first the version's title and URL
        "SELECT title, url FROM document_versions WHERE document_id = ? AND content_hash = ?",
        (document_id, content_hash),
    ).fetchone()
    if meta is None:        #no such version
        return None          #the REST API will turn this into a 404
    rows = conn.execute(      #then all its pages, in reading order
        "SELECT page_number, text FROM pages "
        "WHERE document_id = ? AND content_hash = ? ORDER BY page_number",
        (document_id, content_hash),
    ).fetchall()
    return {                            #the dictionary becomes JSON in the API response
        "document_id": document_id,
        "content_hash": content_hash,
        "title": meta[0],               
        "url": meta[1],              
        "pages": [{"page_number": n, "text": t} for n, t in rows],  #one dict per page
    }

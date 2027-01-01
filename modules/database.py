import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "meddoc.db"

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, category TEXT, manufacturer TEXT,
            device_class TEXT, intended_purpose TEXT, created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id INTEGER NOT NULL, filename TEXT NOT NULL,
            file_path TEXT, doc_type TEXT, extracted_text TEXT,
            created_at TEXT, FOREIGN KEY(device_id) REFERENCES devices(id)
        );
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL, filename TEXT, doc_type TEXT,
            created_at TEXT, FOREIGN KEY(document_id) REFERENCES documents(id)
        );
        CREATE TABLE IF NOT EXISTS findings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            analysis_id INTEGER NOT NULL, title TEXT, level TEXT,
            description TEXT, evidence TEXT, review_status TEXT DEFAULT 'À examiner',
            FOREIGN KEY(analysis_id) REFERENCES analyses(id)
        );
        """)

def add_device(name, category, manufacturer, device_class, purpose):
    with connect() as con:
        con.execute("INSERT INTO devices VALUES(NULL,?,?,?,?,?,?)",
                    (name, category, manufacturer, device_class, purpose, datetime.now().strftime("%Y-%m-%d %H:%M")))

def get_devices():
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM devices ORDER BY id DESC")]

def add_document(device_id, filename, file_path, doc_type, extracted_text):
    with connect() as con:
        con.execute("INSERT INTO documents VALUES(NULL,?,?,?,?,?,?)",
                    (device_id, filename, file_path, doc_type, extracted_text, datetime.now().strftime("%Y-%m-%d %H:%M")))

def get_documents():
    with connect() as con:
        rows = con.execute("""SELECT documents.*, devices.name AS device_name
                              FROM documents JOIN devices ON devices.id=documents.device_id
                              ORDER BY documents.id DESC""").fetchall()
        return [dict(r) for r in rows]

def save_analysis(document_id, filename, doc_type, findings):
    with connect() as con:
        cur = con.execute("INSERT INTO analyses VALUES(NULL,?,?,?,?)",
                          (document_id, filename, doc_type, datetime.now().strftime("%Y-%m-%d %H:%M")))
        aid = cur.lastrowid
        for f in findings:
            con.execute("""INSERT INTO findings(analysis_id,title,level,description,evidence)
                           VALUES(?,?,?,?,?)""",
                        (aid, f["title"], f["level"], f["description"], f.get("evidence", "")))
        return aid

def get_analyses():
    with connect() as con:
        rows = con.execute("SELECT * FROM analyses ORDER BY id DESC").fetchall()
        output = []
        for row in rows:
            a = dict(row)
            a["findings"] = [dict(x) for x in con.execute("SELECT * FROM findings WHERE analysis_id=? ORDER BY id", (a["id"],))]
            output.append(a)
        return output

def update_finding_status(finding_id, status):
    with connect() as con:
        con.execute("UPDATE findings SET review_status=? WHERE id=?", (status, finding_id))

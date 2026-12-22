"""
URL shortener.

Stack: FastAPI + SQLite.
Idea: every saved link gets an auto-increment id from the database, and the
short code is that id written in base 62 (0-9, a-z, A-Z).
"""
import sqlite3
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse

app = FastAPI()

BASE62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
MAX_URL_LENGTH = 2048
MAX_CODE_LENGTH = 10  # 62**10 still fits in SQLite's integer type


# --- Database ---
def get_db():
    conn = sqlite3.connect("urls.db")
    conn.row_factory = sqlite3.Row  # read columns by name
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            long_url TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


init_db()


# --- Base 62 conversion ---
def encode(num):
    """Number -> short code, e.g. 125 -> '21'."""
    if num == 0:
        return BASE62[0]

    chars = []
    while num > 0:
        remainder = num % 62
        chars.append(BASE62[remainder])
        num = num // 62

    return "".join(reversed(chars))


def decode(code):
    """Short code -> number, e.g. '21' -> 125."""
    num = 0
    for char in code:
        num = num * 62 + BASE62.index(char)
    return num


# --- Validation ---
def is_valid_url(url):
    if len(url) > MAX_URL_LENGTH:
        return False
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def is_valid_code(code):
    return 0 < len(code) <= MAX_CODE_LENGTH and all(ch in BASE62 for ch in code)


# --- Routes ---
@app.post("/shorten")
def shorten_url(long_url: str, request: Request):
    if not is_valid_url(long_url):
        raise HTTPException(
            status_code=400,
            detail="Invalid URL. It must start with http:// or https://",
        )

    conn = get_db()
    cursor = conn.execute("INSERT INTO urls (long_url) VALUES (?)", (long_url,))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()

    short_code = encode(new_id)
    short_url = f"{request.base_url}{short_code}"  # base_url already ends with '/'
    return {
        "id": new_id,
        "short_code": short_code,
        "short_url": short_url,
        "message": "URL saved!",
    }


@app.get("/{code}")
def redirect_to_url(code: str):
    # Reject anything that is not a valid code before decoding it,
    # otherwise odd input (like "hello-world!") would crash decode()
    if not is_valid_code(code):
        raise HTTPException(status_code=404, detail="Short URL not found")

    num = decode(code)
    conn = get_db()
    row = conn.execute("SELECT long_url FROM urls WHERE id = ?", (num,)).fetchone()
    conn.close()

    if row is None:
        raise HTTPException(status_code=404, detail="Short URL not found")

    return RedirectResponse(row["long_url"])

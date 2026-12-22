# URL Shortener

A small URL shortener built with **FastAPI** and **SQLite**.
Send it a long link, get back a short one. Open the short link and you are
redirected to the original.

## How it works

1. `POST /shorten` validates the URL and saves it in SQLite.
2. The database gives the new row an auto-increment `id`.
3. The `id` is converted to **base 62** (`0-9`, `a-z`, `A-Z`). That string is the short code.
4. `GET /{code}` converts the code back to the `id`, looks the row up, and redirects.

```
Create:  long URL -> saved in DB -> id 125 -> encode(125) -> "21"
Visit:   "21" -> decode("21") -> 125 -> find row 125 -> redirect to the long URL
```

Base 62 keeps codes short: 4 characters already cover about 14 million links,
6 characters about 56 billion.

## Run it locally

```bash
git clone <your-repo-url>
cd tinyurl

python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs, try **POST /shorten**, then open the
`short_url` you get back.

## API

| Method | Path | Description |
|---|---|---|
| POST | `/shorten?long_url=https://example.com` | Create a short link |
| GET | `/{code}` | Redirect to the original URL (404 if unknown) |

Example response from `/shorten`:

```json
{
  "id": 8,
  "short_code": "8",
  "short_url": "http://127.0.0.1:8000/8",
  "message": "URL saved!"
}
```

## Design notes

- **No collisions**: every code comes from a unique database id, so two links can never get the same code.
- **Input validation**: only `http` and `https` URLs are accepted (so things like `javascript:...` are rejected), with a maximum length. Codes with unknown characters or an absurd length return 404 instead of crashing.
- **Parameterized SQL** everywhere, which protects against SQL injection.
- **307 redirect** (temporary) so every visit goes through the server. A 301 would be faster for repeat visitors because browsers cache it, but it would make click counting impossible later.

## Limitations and ideas for improvement

- Codes are sequential, so they can be guessed and they reveal how many links exist; use random or scrambled ids if that matters
- The same URL saved twice gets two codes; look it up first to reuse the old one
- No click counting, expiry dates or custom aliases
- No rate limiting
- SQLite allows one writer at a time; use PostgreSQL for heavy traffic, and a cache such as Redis for popular links

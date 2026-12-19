# I do not love PDF — full-stack starter

A responsive PDF-tools website inspired by the broad workflow shown in the supplied reference video. This is an independent design and brand; it does not copy iLovePDF's logo, source code or proprietary assets.

## Stack
- **Frontend:** React 18, Vite, JavaScript, Lucide icons
- **Backend:** Python 3.11, FastAPI
- **PDF processing:** PyMuPDF, pypdf, Pillow, python-docx
- **API:** multipart upload endpoints under `/api/tools/*`

## Included working tools
Merge PDF, Split PDF (page selection; ZIP output), Compress PDF, PDF to Word (text/layout-oriented DOCX export), JPG/PNG to PDF, PDF to PNG images (ZIP), Rotate PDF, Watermark PDF, Page Numbers, Protect PDF, Unlock PDF (requires the password), and PDF to Text.

The UI also lists additional tools seen in the reference (Edit, Sign, OCR, Repair, Compare, Redact, Crop, Forms, Translate, AI Summary). They are clearly marked as roadmap items and are **not falsely presented as working yet**.

## Run locally

### 1. Start the Python API
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
API health check: `http://localhost:8000/api/health`

### 2. Start the React website
Open another terminal:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

For a deployed API, set `VITE_API_URL` to the API base URL when building the frontend, for example:
```bash
VITE_API_URL=https://api.yourdomain.com npm run build
```

## Docker (API only)
```bash
docker build -t i-do-not-love-pdf-api ./backend
docker run --rm -p 8000:8000 i-do-not-love-pdf-api
```

## Before public launch — important
This is a working starter, not a finished audited SaaS. Before accepting public uploads:
1. Replace permissive CORS with your exact production frontend origin.
2. Add rate limiting, request-size limits at the reverse proxy, malware scanning, abuse monitoring and authentication if needed.
3. Add automatic cleanup for temporary files (current processing is in memory), queue long jobs, and set per-user quotas.
4. Use HTTPS, secure hosting, backups, error monitoring and a clear privacy/retention policy. Do not claim files are automatically deleted until that behavior is implemented and tested.
5. Test with real-world PDFs, encrypted files, malformed files, large files and mobile browsers.
6. Add automated tests and accessibility checks before production.

## SEO setup
The frontend includes a descriptive title, meta description, canonical placeholder, Open Graph metadata, a WebApplication JSON-LD block, and semantic page sections. Before launch, replace `https://your-domain.com/` with your verified domain, create and submit a sitemap.xml and robots.txt, and create dedicated indexable landing pages with genuinely useful unique copy for each tool.

SEO cannot guarantee ranking for a competitor's brand search such as “iLovePDF”. Build relevance around your own brand and generic intent such as “free PDF converter”, “merge PDF online”, “compress PDF” and “PDF to Word”. Do not use competitor branding in a way that implies affiliation.

## Project structure
```
i-do-not-love-pdf/
  backend/
    app/main.py
    requirements.txt
    Dockerfile
  frontend/
    public/favicon.svg
    src/main.jsx
    src/style.css
    index.html
    package.json
    vite.config.js
  README.md
  docker-compose.yml
```

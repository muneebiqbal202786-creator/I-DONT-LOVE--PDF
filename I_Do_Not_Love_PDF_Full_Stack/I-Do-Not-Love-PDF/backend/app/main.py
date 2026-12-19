from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from pypdf import PdfReader, PdfWriter
from PIL import Image
import fitz, io, zipfile, os, re
from typing import List, Optional

app = FastAPI(title="I do not love PDF API", version="1.0.0", description="PDF tools API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
MAX_FILE = 40 * 1024 * 1024

def read_pdf(data: bytes, password: str = "") -> PdfReader:
    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            if not password or not reader.decrypt(password):
                raise HTTPException(400, "This PDF is password-protected. Enter the correct password.")
        if len(reader.pages) == 0:
            raise HTTPException(400, "The PDF contains no pages.")
        return reader
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, f"Could not read this PDF: {str(e)[:180]}")

def output_pdf(writer: PdfWriter, filename: str):
    buf = io.BytesIO(); writer.write(buf); buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'})

def safe_name(name: str, default: str) -> str:
    name = re.sub(r'[^A-Za-z0-9._-]+', '-', name or default).strip('-')
    return name[:80] or default

@app.get("/api/health")
def health(): return {"status": "ok", "service": "I do not love PDF API"}

@app.post("/api/tools/merge-pdf")
async def merge_pdf(files: List[UploadFile] = File(...)):
    if len(files) < 2: raise HTTPException(400, "Upload at least two PDF files to merge.")
    writer = PdfWriter()
    for f in files:
        data = await f.read()
        if len(data) > MAX_FILE: raise HTTPException(413, f"{f.filename} exceeds the 40 MB limit.")
        reader = read_pdf(data)
        for page in reader.pages: writer.add_page(page)
    return output_pdf(writer, "i-do-not-love-merged.pdf")

@app.post("/api/tools/split-pdf")
async def split_pdf(file: UploadFile = File(...), pages: str = Form("1")):
    reader = read_pdf(await file.read())
    try:
        indices=[]
        for part in pages.split(','):
            if '-' in part:
                a,b=map(int,part.split('-',1)); indices.extend(range(a-1,b))
            else: indices.append(int(part)-1)
        indices=sorted(set(i for i in indices if 0 <= i < len(reader.pages)))
        if not indices: raise ValueError()
    except Exception: raise HTTPException(400, f"Enter valid page numbers (1–{len(reader.pages)}), e.g. 1,3-5.")
    z=io.BytesIO()
    with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as archive:
        for n in indices:
            w=PdfWriter(); w.add_page(reader.pages[n]); b=io.BytesIO(); w.write(b)
            archive.writestr(f"page-{n+1}.pdf",b.getvalue())
    z.seek(0)
    return StreamingResponse(z,media_type="application/zip",headers={"Content-Disposition":"attachment; filename=i-do-not-love-split-pages.zip"})

@app.post("/api/tools/compress-pdf")
async def compress_pdf(file: UploadFile = File(...)):
    data=await file.read()
    try:
        doc=fitz.open(stream=data,filetype="pdf"); out=doc.tobytes(garbage=4,deflate=True,clean=True); doc.close()
    except Exception as e: raise HTTPException(400,f"Compression failed: {str(e)[:150]}")
    return StreamingResponse(io.BytesIO(out),media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=i-do-not-love-compressed.pdf","X-Original-Size":str(len(data)),"X-Output-Size":str(len(out))})

@app.post("/api/tools/rotate-pdf")
async def rotate_pdf(file: UploadFile=File(...), degrees: int=Form(90)):
    if degrees not in (90,180,270): raise HTTPException(400,"Rotation must be 90, 180 or 270 degrees.")
    r=read_pdf(await file.read()); w=PdfWriter()
    for p in r.pages: p.rotate(degrees); w.add_page(p)
    return output_pdf(w,"i-do-not-love-rotated.pdf")

@app.post("/api/tools/watermark-pdf")
async def watermark_pdf(file: UploadFile=File(...), text: str=Form("CONFIDENTIAL")):
    text=(text or "CONFIDENTIAL")[:80]
    try:
        src=fitz.open(stream=await file.read(),filetype="pdf")
        for page in src:
            rect=page.rect
            page.insert_textbox(fitz.Rect(30,rect.height/2-25,rect.width-30,rect.height/2+25),text,fontsize=30,color=(0.55,0.58,0.62),align=1,rotate=0,overlay=True,fill_opacity=0.22)
        out=src.tobytes(garbage=3,deflate=True); src.close()
    except Exception as e: raise HTTPException(400,f"Watermark failed: {str(e)[:150]}")
    return StreamingResponse(io.BytesIO(out),media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=i-do-not-love-watermarked.pdf"})

@app.post("/api/tools/page-numbers")
async def page_numbers(file: UploadFile=File(...)):
    try:
        doc=fitz.open(stream=await file.read(),filetype="pdf")
        for i,p in enumerate(doc): p.insert_text((p.rect.width/2-8,p.rect.height-24),str(i+1),fontsize=10,color=(0.35,0.4,0.45))
        out=doc.tobytes(garbage=3,deflate=True); doc.close()
    except Exception as e: raise HTTPException(400,f"Could not add page numbers: {str(e)[:150]}")
    return StreamingResponse(io.BytesIO(out),media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=i-do-not-love-page-numbers.pdf"})

@app.post("/api/tools/protect-pdf")
async def protect_pdf(file: UploadFile=File(...), password: str=Form(...)):
    if len(password)<4: raise HTTPException(400,"Use a password with at least 4 characters.")
    r=read_pdf(await file.read()); w=PdfWriter()
    for p in r.pages: w.add_page(p)
    w.encrypt(password)
    return output_pdf(w,"i-do-not-love-protected.pdf")

@app.post("/api/tools/unlock-pdf")
async def unlock_pdf(file: UploadFile=File(...), password: str=Form(...)):
    r=read_pdf(await file.read(),password); w=PdfWriter()
    for p in r.pages: w.add_page(p)
    return output_pdf(w,"i-do-not-love-unlocked.pdf")

@app.post("/api/tools/pdf-to-text")
async def pdf_to_text(file: UploadFile=File(...)):
    try:
        doc=fitz.open(stream=await file.read(),filetype="pdf"); content="\n\n".join(p.get_text() for p in doc); doc.close()
    except Exception as e: raise HTTPException(400,f"Text extraction failed: {str(e)[:150]}")
    return StreamingResponse(io.BytesIO(content.encode('utf-8')),media_type="text/plain; charset=utf-8",headers={"Content-Disposition":"attachment; filename=i-do-not-love-extracted.txt"})

@app.post("/api/tools/pdf-to-images")
async def pdf_to_images(file: UploadFile=File(...)):
    try:
        doc=fitz.open(stream=await file.read(),filetype="pdf"); z=io.BytesIO()
        with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as archive:
            for i,p in enumerate(doc):
                pix=p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False)
                archive.writestr(f"page-{i+1}.png",pix.tobytes("png"))
        doc.close(); z.seek(0)
    except Exception as e: raise HTTPException(400,f"Image conversion failed: {str(e)[:150]}")
    return StreamingResponse(z,media_type="application/zip",headers={"Content-Disposition":"attachment; filename=i-do-not-love-images.zip"})

@app.post("/api/tools/images-to-pdf")
async def images_to_pdf(files: List[UploadFile]=File(...)):
    if not files: raise HTTPException(400,"Choose at least one image.")
    images=[]
    try:
        for f in files:
            im=Image.open(io.BytesIO(await f.read())).convert("RGB"); images.append(im)
        buf=io.BytesIO(); images[0].save(buf,format="PDF",save_all=True,append_images=images[1:]); buf.seek(0)
    except Exception as e: raise HTTPException(400,f"Image conversion failed. Use JPG or PNG files. {str(e)[:100]}")
    return StreamingResponse(buf,media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=i-do-not-love-images.pdf"})

@app.post("/api/tools/pdf-to-word")
async def pdf_to_word(file: UploadFile=File(...)):
    from docx import Document
    try:
        pdf=fitz.open(stream=await file.read(),filetype="pdf"); doc=Document()
        for i,p in enumerate(pdf):
            if i: doc.add_page_break()
            for line in p.get_text().splitlines(): doc.add_paragraph(line)
        out=io.BytesIO(); doc.save(out); out.seek(0); pdf.close()
    except Exception as e: raise HTTPException(400,f"Word conversion failed: {str(e)[:150]}")
    return StreamingResponse(out,media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",headers={"Content-Disposition":"attachment; filename=i-do-not-love-converted.docx"})

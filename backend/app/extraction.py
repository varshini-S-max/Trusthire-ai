"""Upload validation + text extraction for PDF, DOCX, TXT, JPG and PNG (with OCR for images)."""
import io
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from . import config

ALLOWED = {".pdf", ".docx", ".txt", ".jpg", ".jpeg", ".png"}
MAX_TEXT_CHARS = 60_000
MAX_PDF_PAGES = 30


class ExtractionError(Exception):
    """Raised with a user-friendly message."""


@dataclass
class Extracted:
    text: str
    method: str
    links: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


def validate_upload(filename: str, data: bytes) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED:
        raise ExtractionError(f"Unsupported file type '{ext or 'unknown'}'. Allowed: PDF, DOCX, TXT, JPG, PNG.")
    if not data:
        raise ExtractionError("The uploaded file is empty.")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise ExtractionError(f"File is larger than {config.MAX_UPLOAD_MB} MB.")
    head = data[:8]
    ok = {
        ".pdf": head.startswith(b"%PDF"),
        ".docx": head.startswith(b"PK") and zipfile.is_zipfile(io.BytesIO(data)),
        ".png": head.startswith(b"\x89PNG"),
        ".jpg": head.startswith(b"\xff\xd8\xff"),
        ".jpeg": head.startswith(b"\xff\xd8\xff"),
        ".txt": b"\x00" not in data[:4096],
    }[ext]
    if not ok:
        raise ExtractionError(f"The file content does not match a valid {ext.upper().lstrip('.')} file.")
    return ext


def _ocr_image(img) -> str:
    try:
        import pytesseract
        if config.TESSERACT_CMD:
            pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD
        from PIL import ImageOps
        img = ImageOps.exif_transpose(img).convert("L")
        if max(img.size) < 1400:  # upscale small screenshots for better OCR
            f = 1400 / max(img.size)
            img = img.resize((int(img.width * f), int(img.height * f)))
        return pytesseract.image_to_string(img)
    except ImportError:
        raise ExtractionError("OCR library (pytesseract) is not installed on the server.")
    except Exception as e:
        if e.__class__.__name__ == "TesseractNotFoundError":
            raise ExtractionError("Tesseract OCR is not installed on the server, so images cannot be read. "
                                  "Install it (see README) or paste the text instead.")
        raise ExtractionError(f"Could not read text from the image ({e.__class__.__name__}).")


def _pdf(data: bytes) -> Extracted:
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                raise ExtractionError("This PDF is password-protected.")
        pages = reader.pages[:MAX_PDF_PAGES]
        texts, links, warnings, method = [], [], [], "pdf-text"
        for p in pages:
            texts.append(p.extract_text() or "")
            for a in (p.get("/Annots") or []):
                try:
                    uri = a.get_object().get("/A", {}).get("/URI")
                    if uri:
                        links.append(str(uri))
                except Exception:
                    pass
        text = "\n".join(texts).strip()
        if len(text) < 40:  # probably scanned: OCR embedded images
            from PIL import Image
            ocr = []
            for p in pages[:5]:
                for im in p.images:
                    try:
                        ocr.append(_ocr_image(Image.open(io.BytesIO(im.data))))
                    except ExtractionError:
                        raise
                    except Exception:
                        continue
            if ocr:
                text, method = "\n".join(ocr).strip(), "pdf-ocr"
                warnings.append("Scanned PDF read with OCR - text may contain recognition errors.")
        return Extracted(text, method, list(dict.fromkeys(links)), warnings)
    except ExtractionError:
        raise
    except Exception as e:
        raise ExtractionError(f"Could not read this PDF ({e.__class__.__name__}). It may be corrupted.")


def _docx(data: bytes) -> Extracted:
    import docx
    try:
        d = docx.Document(io.BytesIO(data))
    except Exception:
        raise ExtractionError("Could not read this DOCX file. It may be corrupted.")
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    links = [r.target_ref for r in d.part.rels.values() if r.reltype.endswith("/hyperlink")]
    for s in d.sections:
        parts += [p.text for p in s.header.paragraphs] + [p.text for p in s.footer.paragraphs]
    return Extracted("\n".join(parts).strip(), "docx", list(dict.fromkeys(links)))


def extract(filename: str, data: bytes) -> Extracted:
    ext = validate_upload(filename, data)
    if ext == ".pdf":
        ex = _pdf(data)
    elif ext == ".docx":
        ex = _docx(data)
    elif ext == ".txt":
        for enc in ("utf-8-sig", "utf-16", "latin-1"):
            try:
                ex = Extracted(data.decode(enc).strip(), "text")
                break
            except Exception:
                continue
    else:
        from PIL import Image
        try:
            img = Image.open(io.BytesIO(data))
            img.load()
        except Exception:
            raise ExtractionError("Could not open this image. It may be corrupted.")
        ex = Extracted(_ocr_image(img).strip(), "ocr")
        ex.warnings.append("Text was read from the image with OCR and may contain recognition errors.")
    ex.text = re.sub(r"[ \t]+", " ", ex.text.replace("\r", ""))[:MAX_TEXT_CHARS]
    if len(ex.text) < 20:
        raise ExtractionError("Not enough readable text was found in this file to analyse. "
                              "Try a clearer file, or paste the text instead.")
    return ex

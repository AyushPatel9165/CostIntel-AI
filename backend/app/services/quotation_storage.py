import csv
import hashlib
import io
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

from docx import Document as DocxDocument
from openpyxl import load_workbook
from pypdf import PdfReader

PRIVATE_UPLOAD_ROOT = Path(__file__).resolve().parent.parent.parent / "data" / "private_uploads"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_ZIP_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # 50 MB zip-bomb guard
MAX_ZIP_ENTRIES = 500

ALLOWED_EXTENSIONS = {"pdf", "docx", "xlsx", "csv", "png", "jpg", "jpeg"}


class FileValidationError(ValueError):
    """Raised when an uploaded file fails extension, size, magic-byte, or safety checks."""


@dataclass(frozen=True)
class StoredDocumentResult:
    stored_filename: str
    storage_path: str
    file_type: str
    mime_type: str
    file_size_bytes: int
    sha256_hash: str
    extracted_text: str
    ocr_status: str


def sanitize_and_check_filename(filename: str) -> str:
    if not filename or "\x00" in filename or ".." in filename or "/" in filename or "\\" in filename:
        raise FileValidationError("Invalid filename or path traversal detected")
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"Unsupported file extension '.{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}"
        )
    return ext


def _validate_zip_office(raw_bytes: bytes, required_member: str, label: str) -> None:
    if not raw_bytes.startswith(b"PK\x03\x04"):
        raise FileValidationError(f"Invalid {label} file: magic bytes do not match ZIP/Office format")
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            infos = zf.infolist()
            if len(infos) > MAX_ZIP_ENTRIES:
                raise FileValidationError(f"{label} exceeds maximum archive entry limit")
            total_uncompressed = sum(info.file_size for info in infos)
            if total_uncompressed > MAX_ZIP_UNCOMPRESSED_BYTES:
                raise FileValidationError(f"{label} exceeds uncompressed size limit (zip-bomb guard)")
            names = {info.filename for info in infos}
            if required_member not in names:
                raise FileValidationError(f"Invalid {label} structure: missing {required_member}")
    except zipfile.BadZipFile as exc:
        raise FileValidationError(f"Corrupted {label} archive") from exc


def validate_magic_bytes(raw_bytes: bytes, ext: str) -> Tuple[str, str]:
    """Validate file magic bytes independently of filename extension."""
    if ext == "pdf":
        if not raw_bytes.startswith(b"%PDF-"):
            raise FileValidationError("File extension is .pdf but magic bytes are not a valid PDF")
        return "pdf", "application/pdf"

    if ext == "png":
        if not raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            raise FileValidationError("File extension is .png but magic bytes are not a valid PNG")
        return "png", "image/png"

    if ext in {"jpg", "jpeg"}:
        if not raw_bytes.startswith(b"\xff\xd8\xff"):
            raise FileValidationError("File extension is .jpg/.jpeg but magic bytes are not a valid JPEG")
        return "jpg", "image/jpeg"

    if ext == "docx":
        _validate_zip_office(raw_bytes, "word/document.xml", "DOCX")
        return (
            "docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

    if ext == "xlsx":
        _validate_zip_office(raw_bytes, "xl/workbook.xml", "XLSX")
        return (
            "xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    if ext == "csv":
        if b"\x00" in raw_bytes:
            raise FileValidationError("Invalid CSV file: binary null bytes detected")
        try:
            raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise FileValidationError("Invalid CSV encoding: expected UTF-8 text") from exc
        return "csv", "text/csv"

    raise FileValidationError(f"Unsupported file type '{ext}'")


def extract_text_locally(raw_bytes: bytes, file_type: str) -> Tuple[str, str]:
    """Extract text locally using free Python libraries (no paid OCR)."""
    if file_type == "pdf":
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip(), "not_needed"

    if file_type == "docx":
        doc = DocxDocument(io.BytesIO(raw_bytes))
        lines = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                lines.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(lines).strip(), "not_needed"

    if file_type == "xlsx":
        wb = load_workbook(io.BytesIO(raw_bytes), read_only=True, data_only=True)
        lines = []
        for sheet in wb.worksheets:
            lines.append(f"[Sheet: {sheet.title}]")
            for row in sheet.iter_rows(values_only=True):
                vals = [str(v) for v in row if v is not None]
                if vals:
                    lines.append(" | ".join(vals))
        return "\n".join(lines).strip(), "not_needed"

    if file_type == "csv":
        text = raw_bytes.decode("utf-8-sig")
        rows = list(csv.reader(io.StringIO(text)))
        return "\n".join(" | ".join(r) for r in rows).strip(), "not_needed"

    if file_type in {"png", "jpg"}:
        try:
            import pytesseract  # type: ignore
            from PIL import Image  # type: ignore

            img = Image.open(io.BytesIO(raw_bytes))
            text = pytesseract.image_to_string(img)
            return text.strip(), "completed"
        except Exception:
            return "", "unavailable"

    return "", "unavailable"


def validate_and_store_upload(
    *,
    organization_id: uuid.UUID,
    original_filename: str,
    raw_bytes: bytes,
) -> StoredDocumentResult:
    if len(raw_bytes) == 0:
        raise FileValidationError("Uploaded file is empty")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise FileValidationError(f"File exceeds maximum size limit of {MAX_UPLOAD_BYTES // (1024 * 1024)} MB")

    ext = sanitize_and_check_filename(original_filename)
    file_type, mime_type = validate_magic_bytes(raw_bytes, ext)
    extracted_text, ocr_status = extract_text_locally(raw_bytes, file_type)

    org_dir = (PRIVATE_UPLOAD_ROOT / str(organization_id)).resolve()
    if not org_dir.is_relative_to(PRIVATE_UPLOAD_ROOT.resolve()):
        raise FileValidationError("Invalid organization storage path")
    org_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex}.{file_type}"
    dest = (org_dir / stored_filename).resolve()
    if not dest.is_relative_to(org_dir):
        raise FileValidationError("Path traversal blocked")
    dest.write_bytes(raw_bytes)

    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    return StoredDocumentResult(
        stored_filename=stored_filename,
        storage_path=str(dest),
        file_type=file_type,
        mime_type=mime_type,
        file_size_bytes=len(raw_bytes),
        sha256_hash=sha256,
        extracted_text=extracted_text,
        ocr_status=ocr_status,
    )

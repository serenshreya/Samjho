from __future__ import annotations

import io
import zipfile
from pathlib import Path

from app.domain.errors import ErrorCode, SamjhoDomainError

ALLOWED_EXTENSIONS = frozenset({".pdf", ".docx", ".pptx", ".txt", ".srt", ".vtt"})
PDF_MAGIC = b"%PDF-"
ZIP_MAGICS = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")


def validate_uploaded_bytes(
    filename: str,
    data: bytes,
    *,
    max_upload_mb: int = 50,
    max_zip_expansion_ratio: int = 100,
) -> str:
    """Validate uploaded file extension, size, magic bytes, and zip-bomb ratio."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise SamjhoDomainError(
            ErrorCode.INVALID_FILE_TYPE,
            f"Unsupported file extension '{ext or 'none'}'.",
            hint=f"Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}.",
            retryable=False,
            http_status=400,
        )

    if not data:
        raise SamjhoDomainError(
            ErrorCode.INVALID_FILE_TYPE,
            "Uploaded file is empty.",
            hint="Verify the file on your device and try again.",
            retryable=True,
            http_status=400,
        )

    max_bytes = max_upload_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise SamjhoDomainError(
            ErrorCode.FILE_TOO_LARGE,
            f"File exceeds the {max_upload_mb} MB limit.",
            hint="Split large files into smaller chapters and upload again.",
            retryable=True,
            http_status=413,
        )

    if ext == ".pdf":
        if not data.startswith(PDF_MAGIC):
            raise SamjhoDomainError(
                ErrorCode.INVALID_FILE_TYPE,
                "File content does not match a valid PDF header.",
                hint="Re-export the file as a PDF and retry.",
                retryable=False,
                http_status=400,
            )
        return "application/pdf"

    if ext in {".docx", ".pptx"}:
        if not data.startswith(ZIP_MAGICS):
            raise SamjhoDomainError(
                ErrorCode.INVALID_FILE_TYPE,
                f"File content does not match a valid {ext} container.",
                hint="Make sure the file is not corrupted or renamed from another format.",
                retryable=False,
                http_status=400,
            )
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                total_uncompressed = sum(info.file_size for info in zf.infolist())
                compressed_size = max(1, len(data))
                if total_uncompressed / compressed_size > max_zip_expansion_ratio:
                    raise SamjhoDomainError(
                        ErrorCode.INVALID_FILE_TYPE,
                        "Archive expansion ratio exceeds safe limits.",
                        hint="Upload a standard document without excessive compression.",
                        retryable=False,
                        http_status=400,
                    )
                names = set(zf.namelist())
                if ext == ".docx" and not any(n.startswith("word/") for n in names):
                    raise SamjhoDomainError(
                        ErrorCode.INVALID_FILE_TYPE,
                        "ZIP archive is missing required DOCX structure.",
                        retryable=False,
                        http_status=400,
                    )
                if ext == ".pptx" and not any(n.startswith("ppt/") for n in names):
                    raise SamjhoDomainError(
                        ErrorCode.INVALID_FILE_TYPE,
                        "ZIP archive is missing required PPTX structure.",
                        retryable=False,
                        http_status=400,
                    )
        except zipfile.BadZipFile as exc:
            raise SamjhoDomainError(
                ErrorCode.INVALID_FILE_TYPE,
                f"Corrupted {ext} archive.",
                retryable=False,
                http_status=400,
            ) from exc
        return (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            if ext == ".docx"
            else "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        )

    # Text/subtitle transcript validation: reject binary null bytes and require valid UTF-8
    if b"\x00" in data:
        raise SamjhoDomainError(
            ErrorCode.INVALID_FILE_TYPE,
            "Binary content detected inside transcript file.",
            hint="Upload a plain UTF-8 .txt, .srt, or .vtt transcript.",
            retryable=False,
            http_status=400,
        )
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SamjhoDomainError(
            ErrorCode.INVALID_FILE_TYPE,
            "Transcript file must be valid UTF-8 text.",
            hint="Save the file as UTF-8 and retry.",
            retryable=False,
            http_status=400,
        ) from exc

    return "text/plain; charset=utf-8"

"""Safe, user-facing ingestion for WhatsApp chat exports."""

from __future__ import annotations

from dataclasses import dataclass
import io
import zipfile


MAX_UPLOAD_BYTES = 100 * 1024 * 1024
MAX_ARCHIVE_MEMBERS = 100
MAX_CHAT_TEXT_BYTES = 50 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100


class UploadValidationError(ValueError):
    """An uploaded file cannot safely be analysed."""


@dataclass(frozen=True)
class ZipContents:
    text_files: tuple[str, ...]


def _decode_chat_text(raw_bytes: bytes) -> str:
    if not raw_bytes:
        raise UploadValidationError("The selected chat text file is empty.")
    if len(raw_bytes) > MAX_CHAT_TEXT_BYTES:
        raise UploadValidationError("The chat text is larger than the 50 MB analysis limit.")
    try:
        return raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise UploadValidationError(
            "This chat could not be decoded as UTF-8. Export it again from WhatsApp and try the new .txt file."
        ) from error


def inspect_zip(raw_bytes: bytes) -> ZipContents:
    """Validate a ZIP archive before any member contents are read."""
    if not zipfile.is_zipfile(io.BytesIO(raw_bytes)):
        raise UploadValidationError("This .zip file is corrupted or is not a valid ZIP archive.")

    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as archive:
            members = [item for item in archive.infolist() if not item.is_dir()]
    except (OSError, zipfile.BadZipFile, zipfile.LargeZipFile) as error:
        raise UploadValidationError("This .zip file could not be opened safely. Please upload a new export.") from error

    if len(members) > MAX_ARCHIVE_MEMBERS:
        raise UploadValidationError(
            "This ZIP contains too many files. Export the chat without media and upload that export instead."
        )

    for member in members:
        if member.flag_bits & 0x1:
            raise UploadValidationError(
                "This ZIP contains encrypted files. Please export the chat again without ZIP encryption."
            )
        if member.file_size > MAX_CHAT_TEXT_BYTES:
            raise UploadValidationError("A file in this ZIP exceeds the 50 MB analysis limit.")
        if member.file_size and member.file_size / max(member.compress_size, 1) > MAX_COMPRESSION_RATIO:
            raise UploadValidationError(
                "This ZIP compresses unusually heavily and cannot be opened safely. Please export the chat again."
            )

    text_files = tuple(member.filename for member in members if member.filename.lower().endswith(".txt"))
    if not text_files:
        raise UploadValidationError("No .txt chat file was found inside this ZIP.")
    return ZipContents(text_files=text_files)


def read_zip_text(raw_bytes: bytes, member_name: str) -> str:
    """Read one already-validated chat text member from a ZIP archive."""
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as archive:
            try:
                member = archive.getinfo(member_name)
            except KeyError as error:
                raise UploadValidationError("The selected chat file is no longer available in this ZIP.") from error
            if member.is_dir() or not member.filename.lower().endswith(".txt"):
                raise UploadValidationError("Please select a .txt chat file from the ZIP.")
            if member.flag_bits & 0x1:
                raise UploadValidationError("The selected chat text file is encrypted and cannot be read.")
            return _decode_chat_text(archive.read(member))
    except UploadValidationError:
        raise
    except (OSError, RuntimeError, zipfile.BadZipFile, zipfile.LargeZipFile) as error:
        raise UploadValidationError("The selected chat file could not be read from this ZIP.") from error


def read_text_upload(raw_bytes: bytes) -> str:
    """Validate and decode an uploaded plain-text export."""
    return _decode_chat_text(raw_bytes)

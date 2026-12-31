"""Safe, zero-execution tar.gz archive extraction with Zip Slip & DoS guards."""

from __future__ import annotations

import hashlib
import io
import tarfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from fastapi import status

from app.core.exceptions import AppError


@dataclass
class ArchiveManifest:
    file_count: int
    total_bytes: int
    content_sha256: str


def _validate_member_path(member_name: str, dest_root: Path) -> Path:
    """Validate an archive member path against Zip Slip / absolute path traversal."""
    posix = PurePosixPath(member_name)
    if posix.is_absolute() or ".." in posix.parts:
        raise AppError(
            "Unsafe path detected inside repository archive.",
            code="UNSAFE_ARCHIVE_PATH",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    # Strip GitHub's single top-level "<owner>-<repo>-<sha>/" wrapper folder when present
    parts = posix.parts[1:] if len(posix.parts) > 1 else posix.parts
    target = (dest_root.joinpath(*parts)).resolve()
    root_resolved = dest_root.resolve()
    try:
        target.relative_to(root_resolved)
    except ValueError as exc:
        raise AppError(
            "Archive member escapes snapshot destination directory.",
            code="UNSAFE_ARCHIVE_PATH",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc
    return target


def extract_repository_tarball(
    tarball_bytes: bytes,
    dest_dir: Path,
    *,
    max_bytes: int,
    max_files: int,
) -> ArchiveManifest:
    """Safely extract a GitHub repository tarball without executing any code.

    Rejects:
    - absolute paths or `..` traversal (Zip Slip)
    - symlinks, hardlinks, FIFOs, and device nodes
    - decompression bomb sizes exceeding `max_bytes` or `max_files`
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    file_count = 0
    total_bytes = 0

    try:
        with tarfile.open(fileobj=io.BytesIO(tarball_bytes), mode="r:gz") as archive:
            for member in archive.getmembers():
                if member.issym() or member.islnk() or member.isdev() or member.isfifo():
                    raise AppError(
                        "Repository archive contains disallowed link or special file.",
                        code="UNSAFE_ARCHIVE_ENTRY",
                        status_code=status.HTTP_400_BAD_REQUEST,
                    )

                if member.isdir():
                    continue

                if not member.isfile():
                    continue

                file_count += 1
                if file_count > max_files:
                    raise AppError(
                        f"Repository archive exceeds file count limit ({max_files}).",
                        code="ARCHIVE_FILE_LIMIT",
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    )

                total_bytes += member.size
                if total_bytes > max_bytes:
                    raise AppError(
                        f"Repository archive exceeds byte size limit ({max_bytes}).",
                        code="ARCHIVE_SIZE_LIMIT",
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    )

                target = _validate_member_path(member.name, dest_dir)
                target.parent.mkdir(parents=True, exist_ok=True)

                extracted = archive.extractfile(member)
                if extracted is None:
                    continue

                rel_posix = target.resolve().relative_to(dest_dir.resolve()).as_posix()
                digest.update(rel_posix.encode("utf-8"))
                digest.update(b"\0")

                with target.open("wb") as out_file:
                    while chunk := extracted.read(65536):
                        digest.update(chunk)
                        out_file.write(chunk)
    except tarfile.TarError as exc:
        raise AppError(
            "Invalid or corrupted repository tarball archive.",
            code="INVALID_ARCHIVE",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc

    return ArchiveManifest(
        file_count=file_count,
        total_bytes=total_bytes,
        content_sha256=digest.hexdigest(),
    )

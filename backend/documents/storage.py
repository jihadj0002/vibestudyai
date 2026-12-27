"""Document storage abstraction: local media folder or Cloudflare R2."""

from __future__ import annotations

import re
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage


class StorageError(Exception):
    pass


class LocalDocumentStorage:
    backend_name = "local"

    def __init__(self, location=None, base_url=None):
        self._storage = FileSystemStorage(
            location=str(location or settings.MEDIA_ROOT),
            base_url=base_url or settings.MEDIA_URL,
        )

    def save(self, key: str, content: bytes | str) -> str:
        if isinstance(content, str):
            content = content.encode("utf-8")
        if self._storage.exists(key):
            self._storage.delete(key)
        return self._storage.save(key, ContentFile(content))

    def open(self, key: str, mode: str = "rb"):
        return self._storage.open(key, mode)

    def read(self, key: str) -> bytes:
        with self._storage.open(key, "rb") as handle:
            return handle.read()

    def exists(self, key: str) -> bool:
        return bool(key) and self._storage.exists(key)

    def delete(self, key: str) -> None:
        if key and self._storage.exists(key):
            self._storage.delete(key)

    def size(self, key: str) -> int:
        return self._storage.size(key)


class R2DocumentStorage:
    backend_name = "r2"

    def __init__(self):
        try:
            from storages.backends.s3 import S3Storage
        except ImportError as exc:  # pragma: no cover - dependency check covers deploy
            raise StorageError("R2 storage requires django-storages[s3].") from exc
        missing = [
            name
            for name, value in {
                "R2_ACCESS_KEY_ID": settings.R2_ACCESS_KEY_ID,
                "R2_SECRET_ACCESS_KEY": settings.R2_SECRET_ACCESS_KEY,
                "R2_BUCKET_NAME": settings.R2_BUCKET_NAME,
                "R2_ENDPOINT_URL": settings.R2_ENDPOINT_URL,
            }.items()
            if not value
        ]
        if missing:
            raise StorageError(f"R2 storage is missing settings: {', '.join(missing)}.")
        self._storage = S3Storage(
            access_key=settings.R2_ACCESS_KEY_ID,
            secret_key=settings.R2_SECRET_ACCESS_KEY,
            bucket_name=settings.R2_BUCKET_NAME,
            endpoint_url=settings.R2_ENDPOINT_URL,
            region_name=settings.R2_REGION,
        )

    def save(self, key: str, content: bytes | str) -> str:
        if isinstance(content, str):
            content = content.encode("utf-8")
        if self._storage.exists(key):
            self._storage.delete(key)
        return self._storage.save(key, ContentFile(content))

    def open(self, key: str, mode: str = "rb"):
        return self._storage.open(key, mode)

    def read(self, key: str) -> bytes:
        with self._storage.open(key, "rb") as handle:
            return handle.read()

    def exists(self, key: str) -> bool:
        return bool(key) and self._storage.exists(key)

    def delete(self, key: str) -> None:
        if key and self._storage.exists(key):
            self._storage.delete(key)

    def size(self, key: str) -> int:
        return self._storage.size(key)


def get_document_storage():
    backend = str(getattr(settings, "DOCUMENT_STORAGE_BACKEND", "local")).lower()
    if backend == "local":
        return LocalDocumentStorage()
    if backend == "r2":
        return R2DocumentStorage()
    raise StorageError(f"Unsupported document storage backend: {backend}")


_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def safe_filename(filename: str, fallback: str = "document") -> str:
    name = Path(str(filename or "")).name.strip()
    name = _SAFE_NAME.sub("_", name).strip("._")
    return name[:180] or fallback


def version_key(document, version: int, filename: str) -> str:
    safe = safe_filename(filename)
    return f"documents/{document.owner_id}/{document.uuid}/v{version}/{safe}"

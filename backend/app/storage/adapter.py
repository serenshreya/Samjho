from __future__ import annotations

import uuid
from pathlib import Path


class LocalPrivateStorage:
    """Private filesystem object storage with strict path-traversal protection and hard delete."""

    def __init__(self, base_dir: str) -> None:
        self.base_path = Path(base_dir).resolve()
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _safe_resolve(self, key: str) -> Path:
        clean_key = key.replace("\\", "/").lstrip("/")
        if ".." in clean_key.split("/"):
            raise ValueError("Invalid storage key (path traversal blocked).")
        candidate = (self.base_path / clean_key).resolve()
        if not str(candidate).startswith(str(self.base_path)):
            raise ValueError("Storage path escaped root directory.")
        return candidate

    def put_bytes(self, *, owner_id: str, extension: str, data: bytes) -> str:
        safe_owner = "".join(ch for ch in owner_id if ch.isalnum() or ch in {"-", "_"})[:64] or "anon"
        safe_ext = extension.lower() if extension.startswith(".") else f".{extension.lower()}"
        key = f"{safe_owner}/{uuid.uuid4()}{safe_ext}"
        target = self._safe_resolve(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return key

    def get_bytes(self, key: str) -> bytes | None:
        target = self._safe_resolve(key)
        if not target.exists():
            return None
        return target.read_bytes()

    def delete(self, key: str | None) -> bool:
        if not key:
            return False
        target = self._safe_resolve(key)
        if target.exists():
            target.unlink()
            return True
        return False

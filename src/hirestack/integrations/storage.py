from __future__ import annotations
from pathlib import Path
import uuid
from hirestack.config import get_settings

class ObjectStorage:
    """Local filesystem storage with an S3-shaped key interface."""

    def __init__(self, root: str | None = None):
        self.root = Path(root or get_settings().storage_root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put_bytes(self, data: bytes, suffix: str = ".txt") -> str:
        key = f"resumes/{uuid.uuid4()}{suffix}"
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return key

    def read_text(self, key: str) -> str:
        return (self.root / key).read_text(encoding="utf-8", errors="ignore")

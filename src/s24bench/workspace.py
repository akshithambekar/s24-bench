"""Private, restartable workspace storage for one agent."""
import hashlib
import json
from pathlib import Path


class Workspace:
    def __init__(self, path, *, max_bytes=1_000_000):
        self.root = Path(path).resolve()
        self.path = self.root / "files"
        if max_bytes <= 0:
            raise ValueError("workspace quota must be positive")
        self.max_bytes = max_bytes
        self.path.mkdir(parents=True, exist_ok=True)

    def _file(self, key):
        if not isinstance(key, str) or not key or key in (".", ".."):
            raise ValueError("invalid workspace key")
        if Path(key).name != key or "\\" in key:
            raise ValueError("workspace keys must be simple names")
        target = (self.path / key).resolve()
        if target.parent != self.path:
            raise ValueError("workspace key escapes workspace")
        return target

    def write(self, key, text):
        if not isinstance(text, str):
            raise TypeError("workspace values must be text")
        target = self._file(key)
        size = len(text.encode("utf-8"))
        used = sum(p.stat().st_size for p in self.path.iterdir()
                   if p.is_file() and not p.is_symlink() and p != target)
        if used + size > self.max_bytes:
            raise ValueError("workspace storage quota exceeded")
        target.write_text(text, encoding="utf-8")

    def read(self, key):
        target = self._file(key)
        try:
            return target.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None

    def snapshot(self):
        files = {}
        for path in sorted(self.path.iterdir()):
            if path.is_file() and not path.is_symlink():
                data = path.read_bytes()
                files[path.name] = {"text": data.decode("utf-8"),
                                    "sha256": hashlib.sha256(data).hexdigest()}
        return {"files": files}

    def restore(self, snapshot):
        if not isinstance(snapshot, dict) or not isinstance(snapshot.get("files"), dict):
            raise ValueError("invalid workspace snapshot")
        restored = {}
        for key, item in snapshot["files"].items():
            self._file(key)
            text = item.get("text")
            if not isinstance(text, str) or hashlib.sha256(text.encode()).hexdigest() != item.get("sha256"):
                raise ValueError("workspace snapshot checksum mismatch")
            restored[key] = text
        for path in self.path.iterdir():
            if path.is_file() and not path.is_symlink():
                path.unlink()
        for key, text in restored.items():
            self.write(key, text)

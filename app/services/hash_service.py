import hashlib
from pathlib import Path


def calculate_sha256(file_path: str | Path) -> str:
    """
    Menghitung SHA-256 dari file video.
    Dibaca per chunk agar aman untuk file besar.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {path}")

    sha256 = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()
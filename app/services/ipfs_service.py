# app/services/ipfs_service.py

import os
import httpx
from app.core.config import get_settings

settings = get_settings()

class IPFSUploadError(Exception):
    """Custom exception untuk error upload ke IPFS."""
    pass


async def upload_file_to_ipfs(file_path: str) -> dict:
    """
    Upload file ke IPFS Kubo melalui RPC API /api/v0/add.

    Args:
        file_path: Path file lokal di dalam container backend.

    Returns:
        dict berisi:
        - cid
        - name
        - size
        - gateway_url

    Raises:
        FileNotFoundError
        IPFSUploadError
    """

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File tidak ditemukan: {file_path}")

    ipfs_add_url = f"{settings.IPFS_API_URL}/api/v0/add"

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            with open(file_path, "rb") as file_data:
                files = {
                    "file": (
                        os.path.basename(file_path),
                        file_data,
                        "application/octet-stream"
                    )
                }

                response = await client.post(ipfs_add_url, files=files)

        if response.status_code != 200:
            raise IPFSUploadError(
                f"Gagal upload ke IPFS. "
                f"Status={response.status_code}, Body={response.text}"
            )

        result = response.json()

        cid = result.get("Hash")
        name = result.get("Name")
        size = result.get("Size")

        if not cid:
            raise IPFSUploadError(
                f"Response IPFS tidak memiliki Hash/CID. Response={result}"
            )

        return {
            "cid": cid,
            "name": name,
            "size": size,
            "gateway_url": f"{settings.IPFS_GATEWAY_URL}/{cid}"
        }

    except httpx.ConnectError as exc:
        raise IPFSUploadError(
            f"Tidak bisa konek ke IPFS API di {settings.IPFS_API_URL}. "
            f"Pastikan container IPFS hidup dan satu network dengan backend. "
            f"Detail: {str(exc)}"
        )

    except httpx.TimeoutException as exc:
        raise IPFSUploadError(
            f"Timeout saat upload file ke IPFS. "
            f"File mungkin terlalu besar atau IPFS lambat. Detail: {str(exc)}"
        )

    except Exception as exc:
        if isinstance(exc, IPFSUploadError):
            raise exc

        raise IPFSUploadError(
            f"Terjadi error saat upload ke IPFS: {str(exc)}"
        )
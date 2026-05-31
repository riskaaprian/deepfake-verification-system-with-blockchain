# Compatibility shim. Gunakan app.core.config secara langsung.
from app.core.config import Settings, get_settings

__all__ = ["Settings", "get_settings"]

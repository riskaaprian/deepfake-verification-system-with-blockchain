# Compatibility shim. Gunakan app.core.database secara langsung.
from app.core.database import close_pool, get_connection, init_pool

__all__ = ["close_pool", "get_connection", "init_pool"]

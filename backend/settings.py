"""Environment settings shared by local and hosted deployments."""
import os
from urllib.parse import urlsplit

LOCAL_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000", "http://127.0.0.1:8000"]


def cors_origins() -> list[str]:
    """Allow exact frontend origins; no wildcard Vercel project access."""
    value = os.getenv("CORS_ORIGINS")
    if value is None:
        return LOCAL_ORIGINS.copy()
    origins = []
    for entry in value.split(","):
        origin = entry.strip().rstrip("/")
        if not origin:
            continue
        parsed = urlsplit(origin)
        if (parsed.scheme not in ("http", "https") or not parsed.netloc
                or parsed.path or parsed.query or parsed.fragment
                or parsed.username or parsed.password or "*" in origin):
            raise ValueError("CORS_ORIGINS must contain comma-separated http(s) origins without paths or wildcards")
        origins.append(origin)
    return origins

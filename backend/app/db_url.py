"""Normalize DATABASE_URL for SQLAlchemy async engines on Render, Neon, etc."""

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

# asyncpg rejects these when SQLAlchemy forwards URL query params to connect().
_ASYNCPG_STRIP_QUERY_KEYS = frozenset({"channel_binding", "sslmode"})


def _strip_asyncpg_unsupported_query(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.query:
        return url
    filtered = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if key not in _ASYNCPG_STRIP_QUERY_KEYS
    ]
    return urlunparse(parsed._replace(query=urlencode(filtered)))


def normalize_async_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url.removeprefix("postgres://")
    elif url.startswith("postgresql://") and "+asyncpg" not in url:
        url = "postgresql+asyncpg://" + url.removeprefix("postgresql://")

    if "+asyncpg" in url:
        url = _strip_asyncpg_unsupported_query(url)
    return url
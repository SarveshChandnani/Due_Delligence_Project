from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def normalize_db_url(url: str) -> str:
    url = url.replace("postgres://", "postgresql://", 1)
    url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query) if k not in ("sslmode", "channel_binding")]
    if "ssl" not in dict(query):
        query.append(("ssl", "require"))
    return urlunsplit(parts._replace(query=urlencode(query)))
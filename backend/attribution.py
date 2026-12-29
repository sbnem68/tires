"""Conservative attribution filtering: never persist a bearer URL from a client."""
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

PARAMS = frozenset(("city", "source", "campaign", "shop", "package", "price",
                    "utm_source", "utm_medium", "utm_campaign"))
PRIVATE = frozenset(("access", "shop", "q", "r"))
FIELDS = PARAMS | {"landing_url", "referrer_url"}


def safe_url(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        url = urlsplit(value.strip())
        if url.scheme not in ("https", "http") or not url.hostname or url.username or url.password:
            return None
        # Decode path first so percent-encoded route names are not a bypass.
        from urllib.parse import unquote
        segments = unquote(url.path).strip("/").split("/")
        if segments and segments[0].lower() in PRIVATE:
            return None
        query = urlencode([(k, v) for k, v in parse_qsl(url.query, keep_blank_values=True)
                           if k in PARAMS])
        return urlunsplit((url.scheme, url.netloc, url.path, query, ""))[:500]
    except (ValueError, TypeError):
        return None


def clean(value):
    if not isinstance(value, dict):
        return {}
    result = {}
    for key in FIELDS:
        item = value.get(key)
        if key in ("landing_url", "referrer_url"):
            result[key] = safe_url(item)
        elif isinstance(item, str):
            result[key] = item.strip()[:500] or None
    return result

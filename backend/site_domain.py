"""Which of the two product domains is in use, decided in one place.

The website and the mail are switched separately on purpose. The website follows the saved public app
address (Settings in the admin desk). Mail addresses follow the sending address, because a domain can
serve pages long before it can receive a reply: moving the site must not publish a mailbox that bounces.
"""
from __future__ import annotations

from urllib.parse import urlparse

DOMAINS = ("tires4today.com", "tires4today.ca")
DEFAULT_DOMAIN = "tires4today.com"
DEFAULT_URL = f"https://{DEFAULT_DOMAIN}"


def ours(host: str) -> str:
    """The product domain a host belongs to (apex or www), or empty for any other host."""
    name = (host or "").strip().lower().split(":", 1)[0]
    name = name.removeprefix("www.")
    return name if name in DOMAINS else ""


def mail_domain() -> str:
    """The domain mail is sent from, when it is one of ours."""
    import notifications

    address = notifications.email_from().rsplit("@", 1)[-1].strip(" >")
    return ours(address) or DEFAULT_DOMAIN


def contact_email() -> str:
    return f"sam@{mail_domain()}"


def redirect_target(setting: str, incoming_host: str) -> str:
    """Where a page request should be sent, or empty to serve it where it arrived.

    `setting` is CANONICAL_PUBLIC_APP_URL. An explicit URL redirects every other host, as before.
    `auto` follows the saved address and only moves our own other domain and `www`, so a hosting
    provider's address stays usable if the saved value is wrong.
    """
    setting = (setting or "").strip().rstrip("/")
    incoming = (incoming_host or "").strip().lower()
    if not setting or not incoming:
        return ""
    if incoming.split(":")[0] in ("localhost", "127.0.0.1", "testserver"):
        return ""
    if setting.lower() == "auto":
        if not ours(incoming):
            return ""
        import notifications

        setting = notifications.public_app_url().rstrip("/")
        if not ours(urlparse(setting).netloc):
            return ""
    target = urlparse(setting).netloc.lower()
    return setting if target and target != incoming else ""

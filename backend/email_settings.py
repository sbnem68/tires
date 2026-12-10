"""Where the wire is configured: one row, read by `notifications`, written by an owner.

The problem this solves
----------------------
Every message the product sends - the ask to a shop, the quote to a driver, the sign-in link, the
Monday receipt - leaves through `notifications._send`, and until now that function decided *how* to
send from environment variables alone. The consequence was measurable: the access portal shipped, was
honest about being unable to deliver, and stayed useless until somebody with host access set five
variables and restarted the service. A shop that never received an ask could not be fixed from the
desk that is supposed to run the desk.

So the same settings live in one row of `email_settings`, written from `/admin/settings`:

- **The mailbox**: host, port, username, password, TLS, From, Reply-To.
- **The desk address** the alerts and digests go to, in addition to the named accounts.
- **The public app URL** every link is built from, because a quote link built from `localhost` is a
  link that only works on the machine that wrote it.
- **The transport**: `auto` (choose like before), `smtp`, `console`, `none`.

Resolution order is database first, environment second, and that order is what makes this safe: an
untouched deployment has no row and behaves exactly as it did yesterday, and an operator who clears a
field hands it back to the environment rather than to silence.

What this module deliberately does not do
-----------------------------------------
It does not compose messages (`emails.py` owns the words), does not decide who hears what (`emails.KINDS`
does), and does not keep a second copy of anything (`email_messages` is the record). It resolves values
and it answers one question honestly: *would a message sent right now actually reach an inbox?*
"""
from __future__ import annotations

import os
import re
import time
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from db import SessionLocal
from models import EmailSettings

# How long a worker may serve the cached row before re-reading it. Short because the row is tiny and
# being wrong about the mailbox is being wrong about every message; long enough that a desk with three
# workers reading it per request is not three queries per message.
CACHE_SECONDS = 15.0

# Which column falls back to which environment variable. One table, so the fallback cannot drift from
# the field it belongs to, and the admin page can say "from environment" without guessing.
ENV_NAMES: dict[str, str] = {
    "transport": "NOTIFY_TRANSPORT",
    "smtp_host": "SMTP_HOST",
    "smtp_port": "SMTP_PORT",
    "smtp_user": "SMTP_USER",
    "smtp_password": "SMTP_PASSWORD",
    "smtp_use_tls": "SMTP_USE_TLS",
    "email_from": "EMAIL_FROM",
    "email_reply_to": "EMAIL_REPLY_TO",
    "desk_email": "OPERATOR_ALERT_EMAIL",
    "public_app_url": "PUBLIC_APP_URL",
}

TEXT_FIELDS = ("smtp_host", "smtp_user", "email_from", "email_reply_to", "desk_email", "public_app_url")
TRANSPORTS = ("auto", "smtp", "console", "none")

# --------------------------------------------------------------------------- providers
#
# A mailbox is five values, and every provider publishes them on a help page that a shop owner will not
# find. These presets are not credentials and not a provider lock-in: each one is the host, the port,
# whether the connection speaks STARTTLS, and what the username is *meant* to be. Choosing one fills the
# form; the password is always typed by a person, and `custom` is the escape hatch for a provider that is
# not here, so nothing in the product assumes a vendor.
#
# `user` is filled into the username field only when it is a literal the provider documents (SendGrid's
# `apikey`, Resend's `resend`). Where the username is account-specific the field is left for the person,
# and `user_hint` says what to put there.
PROVIDERS: tuple[dict, ...] = (
    {
        "key": "resend",
        "label": "Resend",
        "host": "smtp.resend.com",
        "port": 587,
        "tls": True,
        "user": "resend",
        "user_hint": "The username is the literal word resend.",
        "note": "The password is an API key. The From address must be on a domain you have verified in Resend.",
        "docs": "https://resend.com/docs/send-with-smtp",
    },
    {
        "key": "postmark",
        "label": "Postmark",
        "host": "smtp.postmarkapp.com",
        "port": 587,
        "tls": True,
        "user": "",
        "user_hint": "Your server token, entered twice: as the username and as the password.",
        "note": "The From address must be a signature you have confirmed in Postmark.",
        "docs": "https://postmarkapp.com/support/article/617-how-do-i-send-email-with-postmark",
    },
    {
        "key": "sendgrid",
        "label": "SendGrid",
        "host": "smtp.sendgrid.net",
        "port": 587,
        "tls": True,
        "user": "apikey",
        "user_hint": "The username is the literal word apikey.",
        "note": "The password is an API key with mail send permission. Verify the sender domain first.",
        "docs": "https://www.twilio.com/docs/sendgrid/for-developers/sending-email/integrating-with-the-smtp-api",
    },
    {
        "key": "mailgun",
        "label": "Mailgun",
        "host": "smtp.mailgun.org",
        "port": 587,
        "tls": True,
        "user": "",
        "user_hint": "The SMTP login for your domain, usually postmaster@your-domain.",
        "note": "Mailgun refuses a From address on a domain that is not in your account.",
        "docs": "https://documentation.mailgun.com/docs/mailgun/user-manual/sending-messages/send-smtp",
    },
    {
        "key": "ses",
        "label": "Amazon SES",
        "host": "email-smtp.us-east-1.amazonaws.com",
        "port": 587,
        "tls": True,
        "user": "",
        "user_hint": "An SMTP username from the SES console in your region; change the region in the host if it is not us-east-1.",
        "note": "A new SES account is in the sandbox and only sends to verified addresses until production access is granted.",
        "docs": "https://docs.aws.amazon.com/ses/latest/dg/smtp-connect.html",
    },
    {
        "key": "google",
        "label": "Google Workspace or Gmail",
        "host": "smtp.gmail.com",
        "port": 587,
        "tls": True,
        "user": "",
        "user_hint": "The full address, for example desk@your-domain.ca.",
        "note": "A personal Gmail account needs 2-step verification and an app password; a Workspace admin can also allow SMTP relays.",
        "docs": "https://support.google.com/a/answer/176600",
    },
    {
        "key": "microsoft",
        "label": "Microsoft 365",
        "host": "smtp.office365.com",
        "port": 587,
        "tls": True,
        "user": "",
        "user_hint": "The full mailbox address.",
        "note": "The mailbox must have SMTP AUTH enabled by the tenant administrator, or every send is refused.",
        "docs": "https://learn.microsoft.com/en-us/exchange/mail-flow-best-practices/how-to-set-up-a-multifunction-device-or-application-to-send-email-using-microsoft-365-or-office-365",
    },
    {
        "key": "custom",
        "label": "Another provider (fill it in by hand)",
        "host": "",
        "port": 587,
        "tls": True,
        "user": "",
        "user_hint": "Whatever the provider calls the SMTP username.",
        "note": "Any host that speaks SMTP on 587 with STARTTLS (or 465 with TLS) works; nothing here is provider-specific.",
        "docs": "",
    },
)


def provider(key: str) -> Optional[dict]:
    """One preset by key, or None. Never raises: the form sends a key that may be stale."""
    wanted = (key or "").strip().lower()
    for entry in PROVIDERS:
        if entry["key"] == wanted:
            return dict(entry)
    return None


def providers() -> list[dict]:
    """The picker's list. Copies, so a caller cannot edit the module's own data."""
    return [dict(entry) for entry in PROVIDERS]

# An address, optionally with a display name: `Sam <sam@tires4today.ca>` and `sam@tires4today.ca` both
# reach the same inbox, so both are accepted and nothing else is.
_ADDRESS = re.compile(r"^[^<>@\s]+@[^<>@\s]+\.[^<>@\s]+$")
_DISPLAY_ADDRESS = re.compile(r"^.{1,80}<([^<>@\s]+@[^<>@\s]+\.[^<>@\s]+)>$")

_cache: dict = {}
_loaded_at: float = 0.0


class SettingsError(Exception):
    """A setting the wire cannot use, said in the words the form should show."""

    def __init__(self, message: str, field: Optional[str] = None, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.field = field
        self.status_code = status_code


# --------------------------------------------------------------------------- reading

def _row_values(row: Optional[EmailSettings]) -> dict:
    if row is None:
        return {}
    return {name: getattr(row, name, None) for name in
            (*TEXT_FIELDS, "transport", "smtp_port", "smtp_password", "smtp_use_tls",
             "updated_by", "last_tested_at", "last_test_ok", "last_test_error")}


def _read(session: Optional[Session] = None) -> dict:
    """The row as plain values, from the cache when it is fresh.

    A missing table (a worker booting against a database that has not been migrated yet) is treated as
    "no row", not as an error: the fallback is the environment, which is where these values lived until
    this table existed.
    """
    global _cache, _loaded_at
    if session is not None:
        return _row_values(session.get(EmailSettings, 1))
    if _cache and (time.monotonic() - _loaded_at) < CACHE_SECONDS:
        return _cache
    try:
        with SessionLocal() as own:
            _cache = _row_values(own.get(EmailSettings, 1))
    except Exception:  # noqa: BLE001 - a database that cannot answer must not stop a health check
        _cache = {}
    _loaded_at = time.monotonic()
    return _cache


def refresh(session: Optional[Session] = None) -> dict:
    """Re-read now. Called after a save so the very next message uses the new mailbox."""
    global _cache, _loaded_at
    _cache = _read(session)
    _loaded_at = time.monotonic()
    return _cache


def _from_row(name: str):
    value = _read().get(name)
    return value


def value(name: str, default: str = ""):
    """One effective setting: the saved value if there is one, the environment otherwise.

    Empty means "not set here", never "set to blank". That is what lets an owner clear a field and get
    the environment's answer back instead of a transport that silently stops.
    """
    saved = _from_row(name)
    if isinstance(saved, str):
        saved = saved.strip()
    if saved not in (None, ""):
        return saved
    env = os.environ.get(ENV_NAMES.get(name, ""), "").strip()
    return env or default


def saved_value(name: str):
    """The value as saved in the row, ignoring the environment. For the admin page's source badges."""
    saved = _from_row(name)
    return saved.strip() if isinstance(saved, str) else saved


def port() -> int:
    raw = value("smtp_port", "587")
    try:
        return int(raw)
    except (TypeError, ValueError):
        return 587


def use_tls() -> bool:
    saved = _from_row("smtp_use_tls")
    if saved is not None:
        return bool(saved)
    return os.environ.get("SMTP_USE_TLS", "true").strip().lower() != "false"


def has_password() -> bool:
    return bool(value("smtp_password"))


def can_deliver() -> bool:
    """Would a message sent right now leave the building? The one honest answer the page needs.

    A host is not delivery. With `transport: auto` and a host saved, `transport_name()` already answers
    `smtp`, so a host alone used to make this answer `True` while the connection had no password to
    authenticate with - and the page, correctly, said "Saved, but nothing can leave yet". Two sentences
    about the same mailbox contradicting each other is how a desk learns to distrust both. Both places
    now require the same thing: a host and a password.
    """
    import notifications

    return notifications.transport_name() == "smtp" and bool(value("smtp_host")) and has_password()


def source_of(name: str) -> str:
    """`saved`, `environment` or `unset` - so the page never implies it configured something it did not."""
    if saved_value(name) not in (None, ""):
        return "saved"
    if os.environ.get(ENV_NAMES.get(name, ""), "").strip():
        return "environment"
    return "unset"


# --------------------------------------------------------------------------- validating

def _check_address(field: str, label: str, raw: Optional[str], required: bool = False) -> Optional[str]:
    text = (raw or "").strip()
    if not text:
        if required:
            raise SettingsError(f"{label} is required.", field)
        return None
    candidate = text
    display = _DISPLAY_ADDRESS.match(text)
    if display:
        candidate = display.group(1)
    if not _ADDRESS.match(candidate):
        raise SettingsError(f"{label} must be an email address, like name@example.com.", field)
    return text


def _clean_text(field: str, raw, limit: int) -> Optional[str]:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    if len(text) > limit:
        raise SettingsError(f"That value is too long (max {limit} characters).", field)
    return text


def normalize(payload: dict, current: dict) -> dict:
    """Turn a form submission into column values, refusing what the transport could not use.

    An empty string means "hand this back to the environment", which is why every blank becomes NULL
    here rather than a stored blank. `smtp_password` is the exception: blank means "leave the saved
    password alone", because a form that reloads without the secret must not erase it.
    """
    out: dict = {}

    if "transport" in payload:
        transport = str(payload.get("transport") or "auto").strip().lower()
        if transport not in TRANSPORTS:
            raise SettingsError("Choose one of: auto, smtp, console, none.", "transport")
        out["transport"] = transport

    for field in TEXT_FIELDS:
        if field in payload:
            out[field] = _clean_text(field, payload.get(field), 200)

    if out.get("email_from") is None and "email_from" in payload:
        pass  # cleared: falls back to EMAIL_FROM and then to the product's own From
    for field, label in (("email_from", "The From address"), ("email_reply_to", "The Reply-To address"),
                         ("desk_email", "The desk address")):
        if field in payload:
            out[field] = _check_address(field, label, out.get(field))

    if "smtp_port" in payload:
        raw = payload.get("smtp_port")
        if raw in (None, ""):
            out["smtp_port"] = None
        else:
            try:
                number = int(str(raw).strip())
            except (TypeError, ValueError):
                raise SettingsError("The port must be a number, usually 587.", "smtp_port") from None
            if not 1 <= number <= 65535:
                raise SettingsError("The port must be between 1 and 65535.", "smtp_port")
            out["smtp_port"] = number

    if "smtp_use_tls" in payload:
        out["smtp_use_tls"] = bool(payload.get("smtp_use_tls"))

    if "smtp_password" in payload:
        secret = payload.get("smtp_password")
        secret = "" if secret is None else str(secret)
        if secret.strip():
            if len(secret) > 400:
                raise SettingsError("That password is too long.", "smtp_password")
            out["smtp_password"] = secret
        elif payload.get("clear_password"):
            out["smtp_password"] = None
        # else: blank and not cleared - keep whatever is stored.

    if "public_app_url" in payload:
        url = out.get("public_app_url")
        if url and not re.match(r"^https?://[^\s/]+", url):
            raise SettingsError("The public URL must start with http:// or https://.", "public_app_url")
        out["public_app_url"] = url.rstrip("/") if url else None

    effective_transport = out.get("transport", current.get("transport") or "auto")
    if effective_transport == "smtp":
        host = out.get("smtp_host", current.get("smtp_host")) or os.environ.get("SMTP_HOST", "").strip()
        if not host:
            raise SettingsError("SMTP needs a server host. Leave the transport on auto to fall back.",
                               "smtp_host")
    return out


# --------------------------------------------------------------------------- writing

def update(session: Session, payload: dict, actor: str = "owner") -> dict:
    """Save the form. The password is never echoed back, only whether one is on file."""
    row = session.get(EmailSettings, 1) or EmailSettings(id=1)
    current = _row_values(row)
    values = normalize(payload, current)
    for field, val in values.items():
        setattr(row, field, val)
    if not row.id:
        row.id = 1
    row.updated_by = actor
    session.add(row)
    session.flush()
    refresh(session)
    return serialize(row)


def serialize(row: Optional[EmailSettings] = None) -> dict:
    """The page's view: every effective value, where it came from, and never the secret itself."""
    import notifications

    stored = _row_values(row) if row is not None else _read()
    fields = {}
    for name in (*TEXT_FIELDS, "transport", "smtp_port"):
        saved = stored.get(name)
        if isinstance(saved, str):
            saved = saved.strip()
        fields[name] = {
            "value": value(name),
            "saved": saved if saved not in (None, "") else None,
            "source": source_of(name) if name != "transport" else
                      ("saved" if (stored.get("transport") or "auto") != "auto" else
                       ("environment" if os.environ.get(ENV_NAMES["transport"], "").strip() else "auto")),
        }
    return {
        "fields": fields,
        "transport": notifications.transport_name(),
        "delivers": can_deliver(),
        "tls": use_tls(),
        "has_password": has_password(),
        "updated_by": stored.get("updated_by"),
        "updated_at": row.updated_at.isoformat() if row is not None and row.updated_at else None,
        "last_tested_at": (row.last_tested_at.isoformat()
                           if row is not None and row.last_tested_at else stored.get("last_tested_at")),
        "last_test_ok": row.last_test_ok if row is not None else stored.get("last_test_ok"),
        "last_test_error": row.last_test_error if row is not None else stored.get("last_test_error"),
        # Who hears from the wire, counted rather than described, so the section on the page cannot
        # claim a reach it does not have.
        "audience": _audience(session=None),
    }


def _audience(session: Optional[Session] = None) -> dict:
    """How many people each audience actually reaches, from the same rules `emails.py` sends by."""
    from models import AdminUser, Shop

    own = session is None
    session = session or SessionLocal()
    try:
        accounts = session.scalars(
            select(AdminUser).where(AdminUser.revoked_at.is_(None), AdminUser.email.is_not(None))
        ).all()
        shops = session.scalars(select(Shop).where(Shop.status == "active")).all()
        shops_with_email = [s for s in shops if (s.email or "").strip()]
        return {
            "desk_accounts": len([a for a in accounts if a.role != "scheduler" and (a.email or "").strip()]),
            "desk_fallback": source_of("desk_email") != "unset",
            "shops_total": len(shops),
            "shops_with_email": len(shops_with_email),
            "shops_missing_email": [s.name for s in shops if not (s.email or "").strip()][:10],
        }
    finally:
        if own:
            session.close()


# --------------------------------------------------------------------------- proving it works

def send_test(session: Session, to: Optional[str] = None, actor: str = "owner") -> dict:
    """Send one real message through the same path every other message takes.

    The point of the button is not a green tick: it is that the desk can prove the mailbox works
    *before* a driver is waiting on it. So the test goes through `emails.send`, is recorded in
    `email_messages` like everything else, and reports exactly what the transport said.
    """
    import emails

    recipient = (to or "").strip() or value("desk_email") or value("email_from")
    if not recipient:
        raise SettingsError("Give an address to send the test to.", "to")
    recipient = _check_address("to", "The test address", recipient)

    result = emails.send(
        session, "settings_test", to=recipient,
        subject="Tires4Today — the desk's mailbox works",
        body=(
            "This is the test message from Tires4Today's admin settings.\n\n"
            "If you are reading it, the mailbox is configured: the ask emails to shops, the quote "
            "emails to drivers and the sign-in links will all leave the server the same way.\n\n"
            "Nothing is charged and nothing else was sent.\n\n— Tires4Today"
        ),
    )
    row = session.get(EmailSettings, 1) or EmailSettings(id=1)
    row.last_tested_at = datetime.now(timezone.utc)
    row.last_test_ok = bool(result.get("ok"))
    row.last_test_error = None if result.get("ok") else (result.get("error") or "delivery failed")[:200]
    session.add(row)
    session.flush()
    return {"result": result, "settings": serialize(row)}

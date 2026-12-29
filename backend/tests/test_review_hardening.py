"""Targeted regression tests for trust boundaries, rate limiting and release safety."""
from types import SimpleNamespace

import access
import attribution
import notifications
import settings
import throttle


def test_unconfigured_proxy_keeps_per_caller_counting(monkeypatch):
    """The default must not collapse every driver onto one proxy address.

    Counting everyone against the immediate peer is correct only where the deployment has said which
    peers are proxies. Left unset, a host that terminates TLS for us would otherwise put every public
    submission in one bucket and rate-limit real drivers together.
    """
    monkeypatch.delenv("TRUSTED_PROXY_CIDRS", raising=False)
    assert throttle.caller_key({"x-forwarded-for": "198.51.100.1"}, SimpleNamespace(host="192.0.2.5")) == "198.51.100.1"
    assert throttle.caller_key({}, SimpleNamespace(host="192.0.2.5")) == "192.0.2.5"


def test_forwarded_for_from_untrusted_peer_is_ignored_when_proxies_are_named(monkeypatch):
    monkeypatch.setenv("TRUSTED_PROXY_CIDRS", "10.0.0.0/8")
    assert throttle.caller_key({"x-forwarded-for": "198.51.100.1"}, SimpleNamespace(host="192.0.2.5")) == "192.0.2.5"


def test_forwarded_chain_is_read_from_trusted_side(monkeypatch):
    monkeypatch.setenv("TRUSTED_PROXY_CIDRS", "10.0.0.0/8")
    peer = SimpleNamespace(host="10.0.0.1")
    assert throttle.caller_key({"x-forwarded-for": "203.0.113.2, 198.51.100.1, 10.0.0.3"}, peer) == "198.51.100.1"
    assert throttle.caller_key({"x-forwarded-for": "invalid"}, peer) == "10.0.0.1"


def test_throttle_key_count_is_bounded():
    attempts = throttle.Attempts(clock=lambda: 0)
    attempts.max_keys = 3
    for key in ("a", "b", "c", "d"):
        attempts.fail(key)
    assert len(attempts._hits) == 3


def test_consume_admits_exactly_the_limit_under_concurrency():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    attempts = throttle.Attempts(limit=3, window=60, clock=lambda: 0)
    barrier = Barrier(8)

    def enter(_):
        barrier.wait(timeout=10)
        return attempts.consume("same-client")

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(enter, range(8)))
    assert sum(value == 0 for value in results) == 3
    assert sum(value > 0 for value in results) == 5


def test_production_signin_never_uses_request_host(monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(notifications, "public_app_url", lambda: "")
    assert access._safe_link_base("https://untrusted.example") == ""
    monkeypatch.setattr(notifications, "public_app_url", lambda: "http://example.com")
    assert access._safe_link_base("https://untrusted.example") == ""
    monkeypatch.setattr(notifications, "public_app_url", lambda: "https://tires4today.ca")
    assert access._safe_link_base("https://untrusted.example") == "https://tires4today.ca"


def test_private_and_encoded_urls_are_never_attribution():
    assert attribution.safe_url("https://example.com/%73hop/secret") is None
    assert attribution.safe_url("https://example.com/access?token=secret") is None
    assert attribution.safe_url("https://example.com/ottawa?token=secret&utm_source=ad#secret") == "https://example.com/ottawa?utm_source=ad"


def test_one_use_access_link_is_atomic_across_connections():
    from concurrent.futures import ThreadPoolExecutor
    from datetime import datetime, timedelta, timezone
    from threading import Barrier
    import uuid
    from sqlalchemy import delete, func, select
    import adminauth
    from db import SessionLocal
    from models import AccessLink, AdminSession, AdminUser

    token = "race-" + uuid.uuid4().hex
    barrier = Barrier(2)
    with SessionLocal.begin() as db:
        user, _ = adminauth.create(db, "Temporary test owner", email=f"{uuid.uuid4().hex}@example.com")
        user_id = user.id
        db.add(AccessLink(purpose="admin", email=user.email, admin_user_id=user_id,
                          token_hash=access._hash(token),
                          expires_at=datetime.now(timezone.utc) + timedelta(minutes=20)))

    def redeem(_):
        with SessionLocal() as db:
            barrier.wait(timeout=10)
            try:
                access.confirm(db, token)
                db.commit()
                return "ok"
            except access.AccessError:
                db.rollback()
                return "refused"

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(redeem, range(2))) == ["ok", "refused"]
        with SessionLocal() as db:
            assert db.scalar(select(func.count()).select_from(AdminSession).where(AdminSession.admin_user_id == user_id)) == 1
    finally:
        with SessionLocal.begin() as db:
            db.execute(delete(AccessLink).where(AccessLink.token_hash == access._hash(token)))
            db.execute(delete(AdminUser).where(AdminUser.id == user_id))


def test_staging_with_real_mail_also_refuses_request_host(monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "staging")
    monkeypatch.setattr(notifications, "transport_name", lambda: "smtp")
    monkeypatch.setattr(notifications, "public_app_url", lambda: "")
    assert access._safe_link_base("https://untrusted.example") == ""


def test_health_refuses_an_outdated_database(monkeypatch):
    import server
    from fastapi import HTTPException
    import pytest

    class Result:
        def scalar_one_or_none(self):
            return "0026"

    class Session:
        def execute(self, statement):
            return Result()

    monkeypatch.setattr(server, "expected_migration_revision", lambda: "0027")
    with pytest.raises(HTTPException) as exc:
        server.health(Session())
    assert exc.value.status_code == 503

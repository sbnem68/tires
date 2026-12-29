#!/usr/bin/env python3
"""Read-only-by-default smoke walk for live desk capacity guard, rescue ranking, and mail readiness.

Turns the "no manual walk against a live desk, no real email check" gap into one repeatable CLI call
that reads credentials strictly from arguments/environment, never prints secrets, and fails loudly on
ranking or mail-readiness regressions.

Usage:
  BASE_URL="https://t4.up.railway.app" ADMIN_TOKEN="..." python3 backend/scripts/verify_live_desk_and_mail.py
  # Optional appointment bay-load preview (read-only):
  python3 backend/scripts/verify_live_desk_and_mail.py --lead-id <uuid> --appointment-at 2026-12-30T10:00
  # Optional owner mail probe (explicit write; sends 1 test email via /api/admin/settings/email/test):
  python3 backend/scripts/verify_live_desk_and_mail.py --send-test-email you@example.com --require-live-mail
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional


def check_rescue_invariants(desk: dict[str, Any]) -> list[str]:
    """Return human-readable violations if any full-today backup ranks ahead of an open-bay backup."""
    violations: list[str] = []
    for bucket in ("chase", "gone", "alternatives"):
        for item in desk.get(bucket) or []:
            alts = item.get("alternatives") or []
            seen_full = False
            full_name = ""
            for choice in alts:
                is_full = bool(choice.get("at_capacity_today"))
                if is_full and not seen_full:
                    seen_full = True
                    full_name = choice.get("shop_name") or choice.get("shop_id") or "unknown"
                elif not is_full and seen_full:
                    open_name = choice.get("shop_name") or choice.get("shop_id") or "unknown"
                    violations.append(
                        f"{bucket} {item.get('reference')}: full-today shop '{full_name}' "
                        f"ranked ahead of open-bay shop '{open_name}'"
                    )
    return violations


def _request(url: str, token: Optional[str] = None, method: str = "GET",
             body: Optional[dict[str, Any]] = None) -> tuple[int, Any]:
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw)
        except Exception:
            payload = {"raw": raw[:300]}
        return exc.code, payload


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Verify live desk, rescue ranking, capacity preview, and mail status.")
    ap.add_argument("--base-url", default=os.environ.get("BASE_URL", ""), help="Base URL, e.g. https://t4.up.railway.app")
    ap.add_argument("--token", default=os.environ.get("ADMIN_TOKEN", ""), help="Admin/owner bearer token (never logged)")
    ap.add_argument("--city", default="", help="Optional city slug filter for /api/admin/desk")
    ap.add_argument("--lead-id", default="", help="Optional lead UUID to inspect /quote capacity_status")
    ap.add_argument("--appointment-at", default="", help="Optional ISO timestamp/datetime-local for bay-load preview")
    ap.add_argument("--send-test-email", default="", help="Explicitly POST /api/admin/settings/email/test to this address")
    ap.add_argument("--require-live-mail", action="store_true", help="Exit non-zero if mail delivers=false")
    args = ap.parse_args(argv)

    base = args.base_url.rstrip("/")
    if not base:
        print("FAIL: --base-url or BASE_URL is required.", file=sys.stderr)
        return 2
    if not args.token:
        print("FAIL: --token or ADMIN_TOKEN is required.", file=sys.stderr)
        return 2

    failures: list[str] = []

    # 1. Health
    st, health = _request(f"{base}/api/health")
    print(f"[health] HTTP {st}: {json.dumps(health)}")
    if st != 200 or health.get("status") != "ok":
        failures.append(f"/api/health returned HTTP {st}")

    # 2. Desk queue & rescue ranking invariants
    params = f"?city={urllib.parse.quote(args.city)}" if args.city else ""
    st, desk = _request(f"{base}/api/admin/desk{params}", token=args.token)
    if st != 200:
        print(f"[desk] HTTP {st}: {json.dumps(desk)}")
        failures.append(f"/api/admin/desk returned HTTP {st}")
    else:
        print(f"[desk] headline: {desk.get('headline')}")
        print(f"[desk] counts: {json.dumps(desk.get('counts', {}))}")
        violations = check_rescue_invariants(desk)
        if violations:
            for v in violations:
                print(f"[desk] FAIL invariant: {v}")
            failures.extend(violations)
        else:
            print("[desk] PASS rescue ranking invariants (no full-today backup ahead of open-bay backup).")

    # 3. Optional quote capacity preview for a chosen lead/date
    if args.lead_id:
        qparams = f"?appointment_at={urllib.parse.quote(args.appointment_at)}" if args.appointment_at else ""
        st, quote_state = _request(
            f"{base}/api/admin/leads/{urllib.parse.quote(args.lead_id)}/quote{qparams}",
            token=args.token,
        )
        print(f"[quote] HTTP {st}: status={quote_state.get('lead_status')} capacity_status={json.dumps(quote_state.get('capacity_status'))}")
        if st != 200:
            failures.append(f"/api/admin/leads/{args.lead_id}/quote returned HTTP {st}")

    # 4. Mail settings status (owner token required; prints no secrets)
    st, mail_cfg = _request(f"{base}/api/admin/settings/email", token=args.token)
    if st != 200:
        print(f"[mail] HTTP {st}: {json.dumps(mail_cfg)}")
        if args.require_live_mail or args.send_test_email:
            failures.append(f"/api/admin/settings/email returned HTTP {st}")
    else:
        summary = {
            "transport": mail_cfg.get("transport"),
            "configured": mail_cfg.get("configured"),
            "delivers": mail_cfg.get("delivers"),
            "last_test_ok": mail_cfg.get("last_test_ok"),
            "last_tested_at": mail_cfg.get("last_tested_at"),
        }
        print(f"[mail] status: {json.dumps(summary)}")
        if args.require_live_mail and not mail_cfg.get("delivers"):
            failures.append("Mail transport is not delivering (delivers=false).")

    # 5. Optional real test email send (explicit opt-in only)
    if args.send_test_email:
        st, res = _request(
            f"{base}/api/admin/settings/email/test",
            token=args.token,
            method="POST",
            body={"to": args.send_test_email},
        )
        outcome = (res.get("result") or {}) if isinstance(res, dict) else {}
        print(
            f"[mail-test] HTTP {st}: ok={outcome.get('ok')} "
            f"transport={outcome.get('transport')} error={outcome.get('error')}"
        )
        if st != 200 or not outcome.get("ok"):
            failures.append(f"Test email failed (HTTP {st}, error={outcome.get('error')})")

    if failures:
        print(f"\nFAIL: {len(failures)} check(s) failed.")
        return 1
    print("\nOK: all requested live checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

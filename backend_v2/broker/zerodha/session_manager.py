"""Local Zerodha session persistence helper.

Stores the KiteConnect session dict to a JSON file on disk and provides
expiry-aware validation and refresh logic.

KiteConnect access tokens expire **24 hours** after login.
``is_session_valid()`` checks the file-level ``expires_at`` field before
allowing a reconnect.  ``refresh_session_if_required()`` purges an expired
session so the caller never connects with a stale token.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_SESSION_TTL_HOURS = 24  # Kite access token lifetime


class SessionManager:
    session_path = Path(__file__).resolve().parents[3] / "data" / "zerodha_session.json"

    # ------------------------------------------------------------------
    # Read / Write
    # ------------------------------------------------------------------

    @classmethod
    def load_session(cls) -> dict[str, Any] | None:
        """Load the raw session dict from disk, or ``None``."""
        if not cls.session_path.exists():
            return None
        try:
            data = json.loads(cls.session_path.read_text(encoding="utf-8"))
        except Exception:
            return None
        return data if isinstance(data, dict) else None

    @classmethod
    def save_session(cls, data: dict[str, Any]) -> None:
        """Persist *data* to disk, augmented with timestamp metadata.

        If *data* already contains a valid ``expires_at`` it is preserved;
        otherwise ``expires_at`` is computed as ``login_time + 24h``.
        If no ``login_time`` is provided the current UTC time is used.
        """
        now = datetime.now(timezone.utc)

        # Resolve login_time baseline
        login_time = data.get("login_time") or now.isoformat()
        if isinstance(login_time, str):
            try:
                login_dt = datetime.fromisoformat(login_time)
            except ValueError:
                login_dt = now
        else:
            login_dt = now
        baseline = login_dt.replace(tzinfo=timezone.utc) if login_dt.tzinfo is None else login_dt

        # Honour caller-provided expires_at; fall back to baseline + TTL
        expires_str = data.get("expires_at")
        if expires_str:
            try:
                expires_dt = datetime.fromisoformat(expires_str)
            except (ValueError, TypeError):
                expires_dt = baseline + timedelta(hours=_SESSION_TTL_HOURS)
        else:
            expires_dt = baseline + timedelta(hours=_SESSION_TTL_HOURS)
        expires_iso = expires_dt.isoformat()

        enriched = {
            **data,
            "created_at": now.isoformat(),
            "login_time": baseline.isoformat(),
            "expires_at": expires_iso,
            "user_id": data.get("user_id") or data.get("user_name") or data.get("userId"),
        }

        cls.session_path.parent.mkdir(parents=True, exist_ok=True)
        cls.session_path.write_text(json.dumps(enriched, indent=2, default=str), encoding="utf-8")

    @classmethod
    def clear_session(cls) -> None:
        """Delete the session file if it exists."""
        try:
            cls.session_path.unlink()
        except FileNotFoundError:
            pass

    # ------------------------------------------------------------------
    # Validation & refresh
    # ------------------------------------------------------------------

    @classmethod
    def is_session_valid(cls) -> bool:
        """Return ``True`` iff a non-expired access token exists on disk.

        Checks:
          1. Session file exists and parses correctly.
          2. An ``access_token`` (or ``token``) is present and non-empty.
          3. ``expires_at`` is in the future (if the field exists).
        """
        session = cls.load_session()
        if session is None:
            return False

        token = session.get("access_token") or session.get("token")
        if not token:
            return False

        expires_str = session.get("expires_at")
        if expires_str:
            try:
                expires_dt = datetime.fromisoformat(expires_str)
                if expires_dt.tzinfo is None:
                    expires_dt = expires_dt.replace(tzinfo=timezone.utc)
                if expires_dt < datetime.now(timezone.utc):
                    return False
            except (ValueError, TypeError):
                return False

        return True

    @classmethod
    def refresh_session_if_required(cls) -> bool:
        """Check session validity and clear it if expired.

        Returns ``True`` if the session is still valid (caller may proceed),
        ``False`` if the session was expired and has been purged (caller
        **must** re-authenticate via the OAuth flow).
        """
        if cls.is_session_valid():
            return True
        cls.clear_session()
        return False

    # ------------------------------------------------------------------
    # Convenience accessors
    # ------------------------------------------------------------------

    @classmethod
    def get_access_token(cls) -> str | None:
        """Return the access token if the session is valid, else ``None``."""
        if not cls.is_session_valid():
            return None
        session = cls.load_session()
        if session is None:
            return None
        return session.get("access_token") or session.get("token")

    @classmethod
    def get_user_id(cls) -> str | None:
        """Return the user id stored in the session, or ``None``."""
        session = cls.load_session()
        if session is None:
            return None
        return session.get("user_id")

    @classmethod
    def get_expiry_info(cls) -> dict[str, Any]:
        """Return diagnostic info about the current session expiry."""
        session = cls.load_session()
        if session is None:
            return {"valid": False, "reason": "no session file"}

        token = session.get("access_token") or session.get("token")
        if not token:
            return {"valid": False, "reason": "no access_token"}

        expires_str = session.get("expires_at")
        now = datetime.now(timezone.utc)

        if expires_str:
            try:
                expires_dt = datetime.fromisoformat(expires_str)
                if expires_dt.tzinfo is None:
                    expires_dt = expires_dt.replace(tzinfo=timezone.utc)
                remaining = (expires_dt - now).total_seconds()
                return {
                    "valid": remaining > 0,
                    "expires_at": expires_str,
                    "remaining_seconds": max(0.0, remaining),
                    "remaining_hours": round(max(0.0, remaining) / 3600, 2),
                }
            except (ValueError, TypeError):
                return {"valid": False, "reason": "malformed expires_at"}

        return {"valid": False, "reason": "no expires_at in session"}

import logging
logger = logging.getLogger(__name__)
"""Zerodha auth adapter for backend_v2 broker compatibility endpoints."""

from __future__ import annotations

from typing import Any

from backend_v2.broker.zerodha.session_manager import SessionManager
from backend_v2.config import settings


class ZerodhaAuth:
    """Small Kite Connect auth wrapper used by REST compatibility routes.

    Uses :meth:`SessionManager.refresh_session_if_required` to ensure an
    expired token is never loaded — the caller must re-authenticate via
    the OAuth flow.
    """

    def __init__(self) -> None:
        self.kite = None
        self._init_error: Exception | None = None
        try:
            from kiteconnect import KiteConnect
        except ImportError as exc:
            self._init_error = exc
            KiteConnect = None
        except Exception as exc:
            self._init_error = exc
            KiteConnect = None
        if KiteConnect is not None and settings.KITE_API_KEY:
            self.kite = KiteConnect(api_key=settings.KITE_API_KEY)
            # Do NOT reconnect with an expired session
            if SessionManager.refresh_session_if_required():
                access_token = SessionManager.get_access_token()
                if access_token:
                    try:
                        self.kite.set_access_token(access_token)
                    except Exception as exc:
                        self._init_error = exc
            else:
                # Session expired / missing — must re-authenticate via OAuth
                pass

    def get_init_error(self) -> dict | None:
        """Return diagnostic info about any initialization failure."""
        if self._init_error is None:
            return None
        return {
            "type": type(self._init_error).__name__,
            "message": str(self._init_error),
        }

    def get_login_url(self):
        if self.kite:
            return self.kite.login_url()

        return (
            f"https://kite.zerodha.com/connect/login"
            f"?api_key={settings.KITE_API_KEY}&v=3"
        )

    def generate_session(self, request_token: str) -> dict[str, Any]:
        if not request_token:
            return {"user_id": None, "access_token": None, "request_token": request_token}
        if self.kite is None or not settings.KITE_API_SECRET:
            return {"user_id": None, "access_token": None, "request_token": request_token}
        try:
            session = self.kite.generate_session(request_token, api_secret=settings.KITE_API_SECRET)
            if isinstance(session, dict):
                SessionManager.save_session(session)
                return session
        except Exception:
            logger.exception("P3-1: suppressed exception in auth.py:74 function=<module>")
        return {"user_id": None, "access_token": None, "request_token": request_token}

    def get_status(self) -> dict[str, Any]:
        session = self.get_session()
        logged_in = bool(session and (session.get("access_token") or session.get("token")))
        return {
            "logged_in": logged_in,
            "connected": logged_in,
            "status": "CONNECTED" if logged_in else "AUTH_REQUIRED",
            "broker_status": "CONNECTED" if logged_in else "AUTH_REQUIRED",
            "market_available": logged_in,
            "mode": "live" if logged_in else "offline",
        }

    def logout(self) -> dict[str, Any]:
        SessionManager.clear_session()
        return {"message": "Logged out successfully"}

    def get_session(self) -> dict[str, Any] | None:
        return SessionManager.load_session()

    def get_profile(self) -> dict[str, Any]:
        if self.kite is None:
            return {}
        try:
            profile = self.kite.profile()
            return profile if isinstance(profile, dict) else {}
        except Exception:
            return {}

    def get_margins(self) -> dict[str, Any]:
        if self.kite is None:
            return {}
        try:
            margins = self.kite.margins()
            return margins if isinstance(margins, dict) else {}
        except Exception:
            return {}

    def get_positions(self) -> list[dict[str, Any]]:
        if self.kite is None:
            return []
        try:
            positions = self.kite.positions()
            if isinstance(positions, dict):
                net = positions.get("net")
                return net if isinstance(net, list) else []
        except Exception:
            return []
        return []

    def get_holdings(self) -> list[dict[str, Any]]:
        if self.kite is None:
            return []
        try:
            holdings = self.kite.holdings()
            return holdings if isinstance(holdings, list) else []
        except Exception:
            return []


"""
IndStocks Token Manager.

This manager intentionally does not hardcode an IndStocks authentication API.

Instead it attempts to use the authentication/client interfaces already present
inside this project.

Supported automatically:

    - existing valid access token
    - refresh_access_token()
    - refresh_token()
    - ensure_authenticated()
    - authenticate()
    - login()

If the installed IndStocks integration requires interactive login, the manager
will fail explicitly rather than inventing credentials or silently falling back
to Zerodha.
"""

from __future__ import annotations

import inspect
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any


class IndStocksTokenManager:

    def __init__(self):

        self.project_root = Path(
            __file__
        ).resolve().parents[2]

        self.token_file = (
            self.project_root
            / ".indstocks_session.json"
        )

        self.access_token = (
            os.getenv("INDSTOCKS_ACCESS_TOKEN")
            or os.getenv("INDSTOCKS_TOKEN")
        )

        self.refresh_token = (
            os.getenv("INDSTOCKS_REFRESH_TOKEN")
        )

    def load_cached_token(self) -> dict[str, Any]:

        if not self.token_file.exists():
            return {}

        try:

            payload = json.loads(
                self.token_file.read_text(
                    encoding="utf-8"
                )
            )

            return payload

        except Exception:
            return {}

    def save_token(
        self,
        payload: dict[str, Any],
    ) -> None:

        self.token_file.write_text(
            json.dumps(
                payload,
                indent=2,
                default=str,
            ),
            encoding="utf-8",
        )

    def _extract_token(
        self,
        result: Any,
    ) -> dict[str, Any]:

        if result is None:
            return {}

        if isinstance(result, str):

            return {
                "access_token": result,
            }

        if isinstance(result, dict):

            for key in (
                "access_token",
                "token",
                "accessToken",
                "session_token",
            ):

                if result.get(key):

                    return {
                        "access_token": result[key],
                        "refresh_token": (
                            result.get("refresh_token")
                            or result.get("refreshToken")
                        ),
                        "raw": result,
                    }

            return {
                "raw": result,
            }

        for attr in (
            "access_token",
            "token",
            "accessToken",
        ):

            value = getattr(
                result,
                attr,
                None,
            )

            if value:

                return {
                    "access_token": value,
                }

        return {}

    def _call_method(
        self,
        obj: Any,
        method_name: str,
    ) -> dict[str, Any]:

        method = getattr(
            obj,
            method_name,
            None,
        )

        if not callable(method):
            return {}

        try:

            signature = inspect.signature(method)

            required = [
                parameter
                for parameter in signature.parameters.values()
                if parameter.default is inspect.Parameter.empty
                and parameter.kind
                in (
                    inspect.Parameter.POSITIONAL_ONLY,
                    inspect.Parameter.POSITIONAL_OR_KEYWORD,
                )
            ]

            if required:

                return {}

            result = method()

            return self._extract_token(result)

        except Exception:

            return {}

    def resolve(self) -> dict[str, Any]:

        # --------------------------------------------------------------
        # 1. Environment token
        # --------------------------------------------------------------

        if self.access_token:

            return {
                "status": "READY",
                "source": "ENVIRONMENT",
                "access_token": self.access_token,
            }

        # --------------------------------------------------------------
        # 2. Cached token
        # --------------------------------------------------------------

        cached = self.load_cached_token()

        cached_token = (
            cached.get("access_token")
            or cached.get("token")
        )

        if cached_token:

            return {
                "status": "READY",
                "source": "CACHE",
                "access_token": cached_token,
            }

        # --------------------------------------------------------------
        # 3. Existing IndStocks auth integration
        # --------------------------------------------------------------

        candidates = []

        try:

            from backend_v2.broker.indstocks.auth import (
                IndstocksAuth,
            )

            candidates.append(
                IndstocksAuth()
            )

        except Exception:
            pass

        try:

            from backend_v2.broker.indstocks.client import (
                IndstocksClient,
            )

            candidates.append(
                IndstocksClient()
            )

        except Exception:
            pass

        for candidate in candidates:

            # Existing token attributes
            extracted = self._extract_token(candidate)

            if extracted.get("access_token"):

                extracted["status"] = "READY"
                extracted["source"] = (
                    f"{candidate.__class__.__name__}.attribute"
                )

                self.save_token(extracted)

                return extracted

            # Try refresh/authentication methods
            for method_name in (
                "refresh_access_token",
                "refresh_token",
                "ensure_authenticated",
                "authenticate",
                "login",
            ):

                extracted = self._call_method(
                    candidate,
                    method_name,
                )

                if extracted.get("access_token"):

                    extracted["status"] = "READY"
                    extracted["source"] = (
                        f"{candidate.__class__.__name__}.{method_name}"
                    )

                    self.save_token(extracted)

                    return extracted

        return {
            "status": "AUTHENTICATION_REQUIRED",
            "source": None,
            "reason": (
                "No reusable IndStocks token was found and the installed "
                "IndStocks integration did not expose a zero-argument "
                "automatic refresh/authentication method."
            ),
        }

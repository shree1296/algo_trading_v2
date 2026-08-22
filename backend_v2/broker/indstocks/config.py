from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


class IndstocksConfig:
    """
    Local INDstocks configuration boundary.

    Configuration precedence:

        1. Environment variables
        2. backend_v2/broker/indstocks/.indstocks.local.json
        3. Safe built-in defaults

    The access token is intentionally never included in safe_config().
    """

    _ROOT = Path(__file__).resolve().parent

    _LOCAL_SECRET_FILE = (
        _ROOT / ".indstocks.local.json"
    )

    DEFAULT_BASE_URL = (
        "https://api.indstocks.com"
    )

    DEFAULT_INSTRUMENTS_URL = (
        "https://api.indstocks.com/market/instruments"
    )

    DEFAULT_AUTH_HEADER = (
        "Authorization"
    )

    DEFAULT_AUTH_PREFIX = ""

    VALID_SOURCES = {
        "equity",
        "fno",
        "index",
    }


    def __init__(self) -> None:

        self._local = (
            self._load_local_configuration()
        )


    @classmethod
    def _load_local_configuration(
        cls,
    ) -> dict[str, Any]:

        path = cls._LOCAL_SECRET_FILE

        if not path.exists():
            return {}

        try:

            with path.open(
                "r",
                encoding="utf-8",
            ) as handle:

                payload = json.load(handle)

            if isinstance(payload, dict):
                return payload

        except Exception:
            pass

        return {}


    def _get(
        self,
        environment_name: str,
        *local_names: str,
        default: str = "",
    ) -> str:

        environment_value = (
            os.getenv(environment_name)
        )

        if environment_value is not None:

            environment_value = (
                str(environment_value).strip()
            )

            if environment_value:
                return environment_value

        for name in local_names:

            value = self._local.get(name)

            if value is not None:

                value = str(value).strip()

                if value:
                    return value

        return default


    @property
    def access_token(self) -> str:

        return self._get(
            "INDSTOCKS_ACCESS_TOKEN",
            "INDSTOCKS_ACCESS_TOKEN",
            "access_token",
            "token",
        )


    @property
    def base_url(self) -> str:

        return self._get(
            "INDSTOCKS_BASE_URL",
            "INDSTOCKS_BASE_URL",
            "base_url",
            default=self.DEFAULT_BASE_URL,
        ).rstrip("/")


    @property
    def instruments_url(self) -> str:

        return self._get(
            "INDSTOCKS_INSTRUMENTS_URL",
            "INDSTOCKS_INSTRUMENTS_URL",
            "instruments_url",
            default=self.DEFAULT_INSTRUMENTS_URL,
        )


    @property
    def source(self) -> str:

        value = self._get(
            "INDSTOCKS_SOURCE",
            "INDSTOCKS_SOURCE",
            "source",
            default="fno",
        ).lower()

        if value not in self.VALID_SOURCES:

            raise ValueError(
                "INDSTOCKS_SOURCE must be one of: "
                "equity, fno, index"
            )

        return value


    @property
    def auth_header_name(self) -> str:

        return self._get(
            "INDSTOCKS_AUTH_HEADER",
            "INDSTOCKS_AUTH_HEADER",
            "auth_header",
            default=self.DEFAULT_AUTH_HEADER,
        )


    @property
    def auth_prefix(self) -> str:

        return self._get(
            "INDSTOCKS_AUTH_PREFIX",
            "INDSTOCKS_AUTH_PREFIX",
            "auth_prefix",
            default=self.DEFAULT_AUTH_PREFIX,
        )


    def has_access_token(self) -> bool:

        return bool(
            self.access_token
        )


    def build_auth_headers(
        self,
    ) -> dict[str, str]:

        token = self.access_token

        if not token:
            return {}

        value = (
            f"{self.auth_prefix}{token}"
            if self.auth_prefix
            else token
        )

        return {
            self.auth_header_name: value
        }


    def build_instruments_url(
        self,
    ) -> str:

        separator = (
            "&"
            if "?" in self.instruments_url
            else "?"
        )

        return (
            f"{self.instruments_url}"
            f"{separator}"
            f"source={self.source}"
        )


    def safe_config(
        self,
    ) -> dict[str, Any]:

        return {
            "base_url": self.base_url,
            "instruments_url": (
                self.instruments_url
            ),
            "source": self.source,
            "auth_header_name": (
                self.auth_header_name
            ),
            "auth_prefix": (
                self.auth_prefix
            ),
            "access_token_configured": (
                self.has_access_token()
            ),
            "access_token_length": (
                len(self.access_token)
                if self.access_token
                else 0
            ),
        }

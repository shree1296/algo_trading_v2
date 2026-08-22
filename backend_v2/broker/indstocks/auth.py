from __future__ import annotations

from typing import Optional

from backend_v2.broker.indstocks.config import IndstocksConfig


class IndstocksAuth:
    """
    Local credential state container.

    Phase 1 intentionally does not:
        - generate access tokens
        - refresh access tokens
        - validate tokens remotely
        - contact Indstocks
    """

    def __init__(
        self,
        config: IndstocksConfig,
    ) -> None:

        self._config = config

    @property
    def api_key(self) -> Optional[str]:

        return self._config.api_key

    @property
    def access_token(self) -> Optional[str]:

        return self._config.access_token

    def is_configured(self) -> bool:

        return self._config.is_configured()

    def get_auth_snapshot(self) -> dict:

        return {
            "configured": self.is_configured(),
            "network_enabled": False,
            "token_validation_performed": False,
            "token_refresh_performed": False,
        }

"""
INDstocks session/token lifecycle foundation.

INDstocks access tokens are supplied through the environment.

No token is persisted by this module.
"""

from __future__ import annotations

import os


class SessionManager:

    @classmethod
    def get_access_token(
        cls,
    ) -> str | None:

        return os.getenv(
            "INDSTOCKS_ACCESS_TOKEN"
        )

    @classmethod
    def is_session_valid(
        cls,
    ) -> bool:

        token = cls.get_access_token()

        return bool(
            token
            and token.strip()
        )

    @classmethod
    def clear_session(
        cls,
    ) -> None:

        # Environment variables are intentionally
        # not mutated by the adapter.
        return None

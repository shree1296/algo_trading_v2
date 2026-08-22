"""
INDstocks Daily Token Runtime Provider

Purpose:
    Load today's locally persisted INDstocks access token into the
    current Python process as:

        INDSTOCKS_ACCESS_TOKEN

Safety:
    - Never prints the token.
    - Never embeds the token in source.
    - Rejects stale operational dates.
    - Does not perform authentication.
    - Does not perform network requests.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path


_BACKEND = Path(__file__).resolve().parent.parent
_SECRETS = Path(__file__).resolve().parent

_TOKEN_FILE = _SECRETS / "indstocks_access_token.txt"
_METADATA_FILE = _SECRETS / "indstocks_token_metadata.json"

ENV_NAME = "INDSTOCKS_ACCESS_TOKEN"


def _fingerprint(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()[:16]


def load_token(
    *,
    require_today: bool = True,
) -> str:
    """
    Load today's locally persisted INDstocks token.

    The token is injected into the current Python process.

    No network request is performed.
    """

    existing = os.getenv(ENV_NAME)

    if existing and existing.strip():
        return existing.strip()

    if not _TOKEN_FILE.exists():
        raise RuntimeError(
            "INDSTOCKS_ACCESS_TOKEN is unavailable: "
            "local token file does not exist."
        )

    token = _TOKEN_FILE.read_text(
        encoding="utf-8",
    ).strip()

    if not token:
        raise RuntimeError(
            "INDSTOCKS access token file is empty."
        )

    if not _METADATA_FILE.exists():
        raise RuntimeError(
            "INDSTOCKS token metadata is missing."
        )

    metadata = json.loads(
        _METADATA_FILE.read_text(
            encoding="utf-8",
        )
    )

    today = datetime.now(
        timezone.utc
    ).date().isoformat()

    stored_date = metadata.get(
        "operational_date"
    )

    if require_today and stored_date != today:
        raise RuntimeError(
            "INDSTOCKS token is stale. "
            f"Stored operational date={stored_date}, "
            f"current operational date={today}. "
            "Generate today's token."
        )

    expected_fingerprint = metadata.get(
        "token_fingerprint"
    )

    actual_fingerprint = _fingerprint(
        token
    )

    if (
        expected_fingerprint
        and expected_fingerprint != actual_fingerprint
    ):
        raise RuntimeError(
            "INDSTOCKS token fingerprint mismatch."
        )

    os.environ[ENV_NAME] = token

    return token


def token_available(
    *,
    require_today: bool = True,
) -> bool:
    try:
        load_token(
            require_today=require_today,
        )
        return True
    except Exception:
        return False


def token_fingerprint(
    *,
    require_today: bool = True,
) -> str:
    token = load_token(
        require_today=require_today,
    )

    return _fingerprint(token)

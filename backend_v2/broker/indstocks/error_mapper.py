"""
INDstocks → internal broker error normalization.

P3-5.2B foundation.
"""

from __future__ import annotations


class BrokerError(Exception):
    pass


class AuthenticationExpired(BrokerError):
    pass


class BrokerUnavailable(BrokerError):
    pass


class OrderRejected(BrokerError):
    pass


class InvalidOrder(BrokerError):
    pass


class PermissionDenied(BrokerError):
    pass


class BrokerInternalError(BrokerError):
    pass


def map_exception(
    exc: Exception,
    **context,
) -> BrokerError:

    message = str(exc).lower()

    if (
        "401" in message
        or "unauthorized" in message
        or "token" in message
    ):

        return AuthenticationExpired(
            str(exc)
        )

    if (
        "403" in message
        or "forbidden" in message
    ):

        return PermissionDenied(
            str(exc)
        )

    if (
        "timeout" in message
        or "connection" in message
    ):

        return BrokerUnavailable(
            str(exc)
        )

    return BrokerInternalError(
        str(exc)
    )

"""
INDstocks retry policy foundation.
"""

from __future__ import annotations

import time


class MaxRetriesExceededError(
    RuntimeError
):
    pass


class RetryPolicy:

    def __init__(
        self,
        max_retries: int = 2,
        base_delay: float = 0.25,
        max_delay: float = 2.0,
    ) -> None:

        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay

    def execute(
        self,
        method_name,
        fn,
        *args,
        **kwargs,
    ):

        last_error = None

        for attempt in range(
            self.max_retries + 1
        ):

            try:

                return fn(
                    *args,
                    **kwargs,
                )

            except Exception as exc:

                last_error = exc

                if (
                    attempt
                    >= self.max_retries
                ):

                    break

                delay = min(
                    self.base_delay
                    * (2 ** attempt),
                    self.max_delay,
                )

                time.sleep(delay)

        raise MaxRetriesExceededError(
            f"{method_name} failed after "
            f"{self.max_retries + 1} attempts"
        ) from last_error

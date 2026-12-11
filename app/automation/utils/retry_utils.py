import time
from typing import Callable, TypeVar
from selenium.common.exceptions import (
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)

T = TypeVar("T")
TRANSIENT_EXCEPTIONS = (
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)


def retry_transient(
    fn: Callable[[], T],
    attempts: int = 2,
    delay_sec: float = 0.75,
) -> tuple[T, list[str]]:
    """
    Retry only genuinely transient Selenium/network errors.
    Never swallows AssertionError. Returns (result, prior_errors).
    """
    prior_errors: list[str] = []
    for idx in range(attempts):
        try:
            return fn(), prior_errors
        except AssertionError:
            raise
        except TRANSIENT_EXCEPTIONS as exc:
            prior_errors.append(f"Attempt {idx + 1}: {type(exc).__name__}: {exc}")
            if idx + 1 >= attempts:
                raise
            time.sleep(delay_sec)
    raise RuntimeError("Unreachable retry state")

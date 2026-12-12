"""Column types for text that comes out of repositories."""

from __future__ import annotations

from typing import Any

from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator


class SafeText(TypeDecorator[str]):
    """Unlimited text that PostgreSQL will accept.

    Source files may hold a null character, which PostgreSQL refuses; one such file would otherwise
    abort the analysis of a whole repository.
    """

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect: Any) -> str | None:
        return value.replace("\x00", "") if value is not None else None

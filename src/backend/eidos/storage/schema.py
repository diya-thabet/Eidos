"""Is the database ready to serve?

The server never creates or changes tables itself: a deployment step runs the migrations, and the
server refuses to start on a database that is not at the newest one.
"""

from __future__ import annotations

from pathlib import Path

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

_MIGRATIONS = Path(__file__).resolve().parents[2] / "alembic"


class SchemaNotReady(RuntimeError):
    """The database cannot be reached, or has not been migrated."""


def _newest_revision() -> str | None:
    config = Config()
    config.set_main_option("script_location", str(_MIGRATIONS))
    return ScriptDirectory.from_config(config).get_current_head()


async def check_schema(engine: AsyncEngine) -> None:
    """Raise `SchemaNotReady` unless the database is at the newest migration."""
    try:
        async with engine.connect() as connection:
            current = await connection.run_sync(
                lambda sync: MigrationContext.configure(sync).get_current_revision()
            )
    except (OSError, SQLAlchemyError) as error:
        raise SchemaNotReady(
            f"cannot reach the database: {type(error).__name__}. Check EIDOS_DATABASE_URL."
        ) from error

    newest = _newest_revision()
    if current != newest:
        raise SchemaNotReady(
            f"the database is at {current or 'no migration'}, the server needs {newest}. "
            "Run: alembic upgrade head"
        )

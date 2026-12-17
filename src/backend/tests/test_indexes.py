"""
Every foreign key is indexed.

PostgreSQL does not do it by itself. Deleting a parent row looks for its children, so without one
each deleted symbol read every edge.
"""

from sqlalchemy import Table, UniqueConstraint

from eidos.storage.models import Base


def _leading_columns(table: Table) -> set[str]:
    """Columns that an index, a unique constraint or the primary key can be searched by."""
    keys = [list(index.columns.keys()) for index in table.indexes]
    keys += [list(c.columns.keys()) for c in table.constraints if isinstance(c, UniqueConstraint)]
    keys.append(list(table.primary_key.columns.keys()))
    return {key[0] for key in keys if key}


def test_every_foreign_key_is_indexed() -> None:
    missing = [
        f"{table.name}.{constraint.column_keys[0]}"
        for table in Base.metadata.sorted_tables
        for constraint in table.foreign_key_constraints
        if constraint.column_keys[0] not in _leading_columns(table)
    ]
    assert missing == []

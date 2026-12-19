"""Idempotent seeding helpers for reference tables with optional columns."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import MetaData, Table, select
from sqlalchemy.orm import Session


def _reflect_table(session: Session, table_name: str) -> Table:
    return Table(table_name, MetaData(), autoload_with=session.connection())


def find_reference_id(session: Session, table_name: str, filters: dict[str, Any]) -> int | None:
    table = _reflect_table(session, table_name)
    if not filters or any(column not in table.c for column in filters):
        return None

    statement = select(table.c.id).where(
        *(table.c[column] == value for column, value in filters.items())
    )
    return session.execute(statement).scalar_one_or_none()


def seed_reference_rows(
    session: Session,
    table_name: str,
    rows: list[dict[str, Any]],
    identity_columns: tuple[str, ...],
) -> int:
    """Insert rows once, ignoring absent optional columns and existing identities."""
    table = _reflect_table(session, table_name)
    missing_identity = [column for column in identity_columns if column not in table.c]
    if missing_identity:
        raise ValueError(
            f"Cannot seed {table_name}; identity columns are missing: {', '.join(missing_identity)}"
        )

    inserted = 0
    for row in rows:
        identity = {column: row[column] for column in identity_columns}
        statement = select(table.c.id).where(
            *(table.c[column] == value for column, value in identity.items())
        )
        if session.execute(statement).first():
            continue

        values = {column: value for column, value in row.items() if column in table.c}
        now = datetime.now(UTC)
        for column in ("created_at", "updated_at"):
            if column in table.c and column not in values:
                values[column] = now

        session.execute(table.insert().values(**values))
        inserted += 1

    return inserted

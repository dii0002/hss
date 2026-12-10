"""Generate the SQLite and Microsoft SQL Server schemas from SQLModel metadata."""
from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.dialects import mssql, sqlite
from sqlalchemy.schema import CreateIndex, CreateTable
from sqlmodel import SQLModel

import app.database.models  # noqa: F401: register all model classes

ROOT = Path(__file__).resolve().parents[1]
TABLES = SQLModel.metadata.sorted_tables


def render_schema(dialect, title: str) -> str:
    lines = [f"-- {title}", "-- Generated from app/database/models.py; do not edit by hand.", ""]
    for table in TABLES:
        lines.extend((str(CreateTable(table).compile(dialect=dialect)).strip() + ";", "GO", ""))
        for index in sorted(table.indexes, key=lambda item: item.name or ""):
            lines.extend((str(CreateIndex(index).compile(dialect=dialect)).strip() + ";", "GO", ""))
    return "\n".join(lines)


def render_dictionary() -> str:
    lines = ["# Деректер сөздігі", "", f"{len(TABLES)} кесте, {sum(len(table.foreign_keys) for table in TABLES)} сыртқы кілт. SQLite DDL: `schema.sqlite.sql`; SQL Server DDL: `sqlserver/schema.sql`.", ""]
    for table in TABLES:
        lines.extend((f"## `{table.name}`", "", "| Баған | Түрі | Міндетті | Кілт / байланыс |", "|---|---|---|---|") )
        for column in table.columns:
            keys = []
            if column.primary_key:
                keys.append("PK")
            for fk in column.foreign_keys:
                keys.append(f"FK → `{fk.target_fullname}`")
            lines.append(f"| `{column.name}` | `{column.type}` | {'Жоқ' if column.nullable else 'Иә'} | {'; '.join(keys)} |")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    (ROOT / "docs/schema.sqlite.sql").write_text(render_schema(sqlite.dialect(), "SQLite schema"), encoding="utf-8")
    (ROOT / "docs/sqlserver/schema.sql").write_text(render_schema(mssql.dialect(), "Microsoft SQL Server schema"), encoding="utf-8")
    (ROOT / "docs/data-dictionary.md").write_text(render_dictionary(), encoding="utf-8")
    evidence = {
        "tables": [
            {
                "name": table.name,
                "columns": [
                    {
                        "name": col.name,
                        "type": str(col.type),
                        "nullable": col.nullable,
                        "primaryKey": col.primary_key,
                        "foreignKeys": [fk.target_fullname for fk in col.foreign_keys],
                    }
                    for col in table.columns
                ],
                "foreignKeys": sorted(f"{fk.parent.name}->{fk.target_fullname}" for fk in table.foreign_keys),
            }
            for table in TABLES
        ],
        "tableCount": len(TABLES),
        "foreignKeyCount": sum(len(table.foreign_keys) for table in TABLES),
    }
    (ROOT / "docs/evidence/schema.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Схема жаңартылды: {len(TABLES)} кесте, {evidence['foreignKeyCount']} сыртқы кілт.")


if __name__ == "__main__":
    main()

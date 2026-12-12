"""Filtering and projection helpers shared by the CLI and the cache."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path


class SliceError(ValueError):
    """Raised when a predicate or a projection cannot be satisfied."""


@dataclass(frozen=True)
class Predicate:
    """A single equality constraint such as ``status=active``."""

    column: str
    value: str

    @classmethod
    def parse(cls, raw: str) -> "Predicate":
        column, separator, value = raw.partition("=")
        column = column.strip()
        if not separator or not column:
            raise SliceError("predicate %r must look like column=value" % raw)
        return cls(column=column, value=value.strip())

    def matches(self, row: dict) -> bool:
        return row.get(self.column) == self.value


def load_table(path: str, delimiter: str = ","):
    """Read a delimited file and return its header plus row mappings."""
    text = Path(path).read_text(encoding="utf-8")
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    header = list(reader.fieldnames or [])
    if not header:
        raise SliceError("input file %s has no header row" % path)
    return header, list(reader)


def resolve_columns(header, requested):
    """Validate a projection list against the file header."""
    if not requested:
        return list(header)
    missing = [name for name in requested if name not in header]
    if missing:
        raise SliceError("unknown columns: %s" % ", ".join(missing))
    return list(requested)


def apply_predicates(rows, predicates):
    """Yield rows matching every predicate (conjunction)."""
    for row in rows:
        if all(predicate.matches(row) for predicate in predicates):
            yield row


def project(rows, columns):
    """Reduce each row to the requested column names."""
    for row in rows:
        yield {name: row.get(name, "") for name in columns}


def slice_rows(header, rows, predicates, columns):
    """Resolve, filter, and project in one pass; returns columns and rows."""
    resolved = resolve_columns(header, columns)
    kept = apply_predicates(rows, predicates)
    return resolved, list(project(kept, resolved))


def format_table(columns, rows, delimiter: str = ",") -> str:
    """Render rows as delimited text with a header line."""
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=columns,
        delimiter=delimiter,
        lineterminator="\n",
    )
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue()

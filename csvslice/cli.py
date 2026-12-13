"""Command line entry point for the csvslice utility."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

from csvslice.core import (
    Predicate,
    SliceError,
    format_table,
    load_table,
    slice_rows,
)
from csvslice.store import SliceStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csvslice",
        description="Filter CSV rows by equality predicates and project columns",
    )
    parser.add_argument("source", help="path to the delimited input file")
    parser.add_argument(
        "--where",
        action="append",
        default=[],
        metavar="COL=VALUE",
        help="equality predicate, repeatable",
    )
    parser.add_argument("--columns", default="", help="comma separated projection list")
    parser.add_argument("--delimiter", default=",", help="field separator (default: comma)")
    parser.add_argument("--cache", default="", help="sqlite file used to store slice results")
    parser.add_argument("--output", default="", help="write the slice here instead of stdout")
    return parser


def fingerprint(source: str, predicates, columns) -> str:
    """Hash the source identity and query so unchanged inputs reuse entries."""
    stat = Path(source).stat()
    parts = [
        str(Path(source).resolve()),
        str(stat.st_mtime_ns),
        ",".join(columns),
        ";".join("%s=%s" % (item.column, item.value) for item in predicates),
    ]
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def run(args) -> int:
    try:
        predicates = [Predicate.parse(raw) for raw in args.where]
        requested = [name.strip() for name in args.columns.split(",") if name.strip()]
        header, rows = load_table(args.source, args.delimiter)
        columns, selected = slice_rows(header, rows, predicates, requested)
    except SliceError as exc:
        print("csvslice: %s" % exc, file=sys.stderr)
        return 2
    except OSError as exc:
        print("csvslice: %s" % exc, file=sys.stderr)
        return 1

    if args.cache:
        with SliceStore(args.cache) as store:
            store.put(fingerprint(args.source, predicates, columns), args.source, columns, selected)

    text = format_table(columns, selected, args.delimiter)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def main(argv=None) -> int:
    return run(build_parser().parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())

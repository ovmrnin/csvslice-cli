"""Unit tests for predicate parsing, projection, the cache, and the CLI."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from csvslice.cli import main
from csvslice.core import Predicate, SliceError, format_table, load_table, slice_rows
from csvslice.store import SliceStore

SAMPLE = (
    "id,name,status,region\n"
    "3,ada,active,eu\n"
    "7,grace,active,eu\n"
    "9,linus,paused,us\n"
)


class PredicateTest(unittest.TestCase):
    def test_parses_column_and_value(self):
        predicate = Predicate.parse(" status = active ")
        self.assertEqual((predicate.column, predicate.value), ("status", "active"))

    def test_rejects_missing_equals(self):
        with self.assertRaises(SliceError):
            Predicate.parse("status")

    def test_rejects_empty_column(self):
        with self.assertRaises(SliceError):
            Predicate.parse("=active")


class FixtureCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.source = self.dir / "hosts.csv"
        self.source.write_text(SAMPLE, encoding="utf-8")


class SlicingTest(FixtureCase):
    def test_filters_and_projects(self):
        header, rows = load_table(str(self.source))
        columns, selected = slice_rows(
            header, rows, [Predicate("status", "active")], ["id", "name"]
        )
        self.assertEqual(columns, ["id", "name"])
        self.assertEqual([row["id"] for row in selected], ["3", "7"])

    def test_unknown_column_raises(self):
        header, rows = load_table(str(self.source))
        with self.assertRaises(SliceError):
            slice_rows(header, rows, [], ["missing"])

    def test_format_round_trip(self):
        header, rows = load_table(str(self.source))
        columns, selected = slice_rows(header, rows, [Predicate("region", "us")], ["id"])
        self.assertEqual(format_table(columns, selected), "id\n9\n")


class StoreTest(FixtureCase):
    def test_round_trip(self):
        with SliceStore(str(self.dir / "slices.db")) as store:
            store.put("abc", str(self.source), ["id"], [{"id": "3"}])
            self.assertEqual(store.count(), 1)
            self.assertEqual(store.get("abc"), (["id"], [{"id": "3"}]))
            store.forget("abc")
            self.assertIsNone(store.get("abc"))


class CliTest(FixtureCase):
    def test_writes_projected_rows(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main([str(self.source), "--where", "status=active", "--columns", "id,name"])
        self.assertEqual(code, 0)
        self.assertEqual(buffer.getvalue(), "id,name\n3,ada\n7,grace\n")

    def test_bad_predicate_exits_two(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main([str(self.source), "--where", "status"]), 2)


if __name__ == "__main__":
    unittest.main()

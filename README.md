# csvslice-cli

Slice wide CSV exports down to the rows and columns you actually need, and keep
the result in a local SQLite cache when the same query runs repeatedly.

```
$ python -m csvslice.cli hosts.csv --where status=active --where region=eu --columns id,name
id,name
3,ada
7,grace
```

## Quick start

Python 3.10 or newer, standard library only.

```
git clone https://github.com/ovmrnin/csvslice-cli
cd csvslice-cli
python -m csvslice.cli data.csv --where status=active --columns id,name
```

A missing positional file argument is reported by argparse and exits with
status 2, so an empty shell expansion never produces a silent empty result.

## Options

| Flag | Meaning |
| --- | --- |
| `--where col=value` | Equality predicate; repeat for a conjunction |
| `--columns a,b` | Projection list, defaults to every column |
| `--delimiter ,` | Field separator for input and output |
| `--cache PATH` | Store and reuse slices in a SQLite file |
| `--output PATH` | Write to a file instead of stdout |

Exit codes: `0` success, `1` unreadable input, `2` usage or predicate error.

## How it works

`csvslice.core` reads the whole file with `csv.DictReader`, resolves the
projection against the header, and applies predicates as a conjunction over
string values. `csvslice.store` keys each result by a SHA-256 fingerprint of
the resolved source path, its modification time, the predicates, and the
projection, so an unchanged file never gets re-sliced.

Rows are compared as strings: `status=active` does not match `Active` or a
padded ` active`. Normalise upstream or add a second predicate.

## Example

```
$ python -m csvslice.cli hosts.csv --where role=db --columns id,host
id,host
11,db-01
14,db-02
```

With `--cache slices.db` a second identical run reads the stored JSON rows
instead of touching the CSV again; editing the file changes the mtime and the
fingerprint, so stale rows are never served.

## Layout

- `csvslice/core.py` parsing, predicates, projection
- `csvslice/store.py` SQLite cache with schema creation
- `csvslice/cli.py` argparse entry point and exit codes
- `tests/` unittest coverage for both layers

## Tests

```
python -m unittest discover -s tests -v
```

## Limitations

Only equality predicates are supported, the whole file is held in memory, and
the cache is keyed by mtime, so touching a file invalidates its entries.
Licensed under MIT; see LICENSE.

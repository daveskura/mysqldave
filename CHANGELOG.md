# Changelog

## 2.2.3

- New package description and README.
- `mysql_db('')` uses the `.env` or environment login again, the same as giving no name.

## 2.2.2

### Fixed
- `mysql_db('name')` no longer uses the `.env` or environment login when nothing is saved under that name. It asks for the details instead, so a mistyped name can't connect to a different database.
- Pressing Ctrl+C during a csv load undoes the load and drops the connection. Before, the session was left with autocommit off, so later changes could be lost.
- A csv load that fails inside your own transaction undoes only the load, not your earlier changes.
- `commit()` commits a transaction you started. It used to do nothing.

### Added
- `encoding` for `export_table_to_csv()`.

### Other
- The package details now say GPL v3, matching the LICENSE file. They said MIT by mistake.
- Rewrote the README, Quick Start Guide and method list to match the current version.
- Corrected the SQL examples for finding and stopping running queries.

## 2.2.1

### Fixed
- `load_csv_to_table()` loads in one transaction. If MySQL rejects a row or the connection drops, the table is left as it was.
- Text outside the Windows character set, such as Chinese, no longer stops a csv export or makes a logged query look as if it failed.
- A `datetime` column comment such as `[UTC]` is no longer mistaken for a date format.
- `dbstr()` works when the port is a number.
- `queryone()` says so when the query returns no rows.
- Saved connection files with accented characters written by older versions can be read.

### Changed
- csv exports are written as UTF-8. Use `encoding='utf-8-sig'` for files that will be opened in Excel.
- csv files are read as UTF-8, or in the computer's own encoding if they are not valid UTF-8.
- Replacing rows uses `DELETE` instead of `TRUNCATE`, so automatic ids continue from the last value instead of restarting at 1, and delete triggers run.

## 2.2.0

### Fixed
- `load_csv_to_table()` checks the csv file before truncating the table, so a missing or malformed file no longer empties it.
- Loading a csv no longer strips quotes and apostrophes from text (`O'Brien` stays `O'Brien`), and values are passed as query parameters instead of being pasted into the SQL.
- csv columns are matched to table columns by name, not position, and headings with digits such as `address1` work.
- `datetime`, `time` and `enum` columns load correctly. Blank dates load as NULL.
- csv exports quote values that contain the delimiter, quotes or line breaks.
- `queryone()` on a query that returns several rows no longer breaks the next query.
- Checking for a table no longer opens an extra connection each time.
- `close()` is safe before `connect()`.
- Saved passwords may contain ` - ` or accented characters.
- A failed connection no longer deletes the saved connection file.

### Added
- Connection settings can come from environment variables or a `.env` file. See `.env.example`.
- `execute(qry, params)` for parameterized queries.
- Optional `encoding` for csv import and export.

### Changed
- Python 3.8 or later is required.
- Importing the package no longer changes your program's logging setup.
- The package contains only the code, with no sample data or saved connection files.

This version keeps the two features added in 2.1.0: `mysql_db('SELECT')` to pick a saved connection, and `usage()`.

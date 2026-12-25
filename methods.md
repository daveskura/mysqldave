# Methods

```python
from mysqldave_package.mysqldave import mysql_db
```

## Connecting

### mysql_db(DSN='default', DB_USERPWD=...)
Uses the connection saved under this name. Without a name, it uses the default connection, which can also come from `.env` or environment variables. Underscores in the name are ignored. Pass `'SELECT'` to pick from a list of saved connections. A password given here is used instead of the saved one. It does not connect until it is needed.

### connect()
Connects to the database, asking for any missing details. The other methods call it when needed.

### useConnectionDetails(DB_USERNAME, DB_USERPWD, DB_HOST, DB_PORT, DB_NAME)
Connects with these details without saving them.

### saveConnectionDefaults(DB_USERNAME, DB_USERPWD, DB_HOST, DB_PORT, DB_NAME)
Saves the connection details in `.schemawiz_config2` in the current folder. The password is only lightly scrambled, so keep the file private.

### savepwd(pwd)
Changes the password and saves it with the rest of the current connection details.

### close()
Closes the connection. It is safe to call when not connected.

### dbstr()
Returns the connection name, username, server, port and database, without the password.

### dbversion()
Returns the MySQL version.

## Queries

### query(qry)
Runs a query and returns all the rows.

### queryone(qry)
Returns the first value of the first row. Raises an exception if there are no rows.

### execute(qry, params=None)
Runs a statement. Pass values for `%s` placeholders in `params`.

### commit()
Commits a transaction you started yourself. You don't need it otherwise, because each statement is committed as it runs.

### does_table_exist(tblname)
Returns True or False. Accepts `table` or `schema.table`.

## csv files

### load_csv_to_table(csvfile, tblname, withtruncate=True, szdelimiter=',', fields='', withextrafields={}, encoding=None)
Loads a csv file into an existing table. The first row must hold the column names.

- `withtruncate`: True replaces the rows in the table, False adds to them.
- `fields`: a comma separated list of column names to use instead of the headings in the file.
- `withextrafields`: values to add to every row, such as `{'source': 'file1'}`. If you also use `fields`, list these columns first.
- `encoding`: worked out from the file if you leave it out.

If any row is rejected, nothing changes. See the [Quick Start Guide](https://github.com/daveskura/mysqldave/blob/main/QuickStart.md) for the details.

### export_query_to_csv(qry, csv_filename, szdelimiter=',', encoding='utf-8')
Runs a query and saves the results. Use `encoding='utf-8-sig'` for files that will be opened in Excel.

### export_table_to_csv(csvfile, tblname, szdelimiter=',', encoding='utf-8')
Saves a whole table. Use `encoding='utf-8-sig'` for files that will be opened in Excel. Note that the file name comes first here.

### export_query_to_str(qry, szdelimiter=',')
Runs a query and returns the results as text with headings, for printing. Values are not quoted.

## Other

### enable_logging
Set `mydb.enable_logging = True` to record each query and how long it took in a file named `.querylog` in the current folder. The queries are saved as written, including any values in them.

### is_an_int(prm)
Returns True if the value can be converted to a whole number.

### usage()
Prints a short example program.

### Command line
`py -m mysqldave_package.mysqldave` connects and lists your databases.

# Quick Start Guide

## Connect

Connection details can come from three places. A saved connection is used first, then environment variables or a `.env` file. If neither has a username and password, you are asked for them.

### Answer the prompts

```python
from mysqldave_package.mysqldave import mysql_db

mydb = mysql_db()
print(mydb.dbversion())
mydb.close()
```

After connecting, you can choose to save the details for next time. The same thing works from the command line:

```
py -m mysqldave_package.mysqldave
```

### Use a .env file or environment variables

Put these in a file named `.env` in the folder you run your program from, or set them as environment variables:

```
MYSQLDAVE_DB_USERNAME=
MYSQLDAVE_DB_PASSWORD=
MYSQLDAVE_DB_HOST=localhost
MYSQLDAVE_DB_PORT=3306
MYSQLDAVE_DB_NAME=
```

Keep `.env` out of Git.

### Save the connection details

```python
mydb = mysql_db()
mydb.saveConnectionDefaults('username', 'password', 'localhost', '3306', 'database')
print(mydb.dbversion())
mydb.close()
```

You only need to save once, unless the details change. They go into a file named `.schemawiz_config2` in the current folder. **The password in it is only lightly scrambled, not encrypted.** Keep the file private and out of Git.

### Save more than one connection

Give each connection a name:

```python
mydb = mysql_db('reporting')
mydb.saveConnectionDefaults('username', 'password', 'reports.example.com', '3306', 'sales')
```

Use `mysql_db('reporting')` to connect with it later, or `mysql_db('SELECT')` to pick from a list of saved connections.

If no connection is saved under the name, you are asked for the details. The `.env` file and environment variables are only used when you don't give a name. `print(mydb.dbstr())` shows which server will be used.

### Connect without saving anything

```python
mydb = mysql_db()
mydb.useConnectionDetails('username', 'password', 'localhost', '3306', 'database')
```

## Run queries

```python
print(mydb.queryone('SELECT COUNT(*) FROM information_schema.tables'))   # one value

for row in mydb.query('SELECT name, population FROM world.city LIMIT 5'):  # all rows
    print(row)

print(mydb.export_query_to_str('SELECT * FROM world.city LIMIT 5', '\t'))  # text with headings
```

Pass values separately instead of putting them in the SQL, so quotes in them are safe:

```python
mydb.execute('UPDATE world.city SET population = %s WHERE name = %s', (100000, "St. John's"))
```

Each statement is committed as it runs. To save several changes together, start a transaction:

```python
mydb.execute('START TRANSACTION')
mydb.execute('UPDATE world.city SET population = population - 10 WHERE id = 1')
mydb.execute('UPDATE world.city SET population = population + 10 WHERE id = 2')
mydb.commit()
```

If you close without calling `commit()`, those changes are not saved.

## Load a csv file into a table

The table must already exist, and the first row of the file must hold the column names.

```python
mydb.load_csv_to_table('customer.csv', 'customer')                # replaces the rows in the table
mydb.load_csv_to_table('customer.csv', 'customer', False)         # adds to the rows in the table
mydb.load_csv_to_table('customer.txt', 'customer', True, '\t')    # tab separated
```

- Headings are matched to columns by name, in any order. Every heading needs a matching column.
- If any row is rejected or you press Ctrl+C, nothing changes. Tables that do not support transactions, such as MyISAM, cannot be put back.
- Rows are not replaced in a table that other tables have foreign keys to.
- `None` and `null`, in any mix of capitals, load as NULL, even in text columns. So do blank dates and numbers.
- Files are read as UTF-8, or in your computer's own encoding if they are not valid UTF-8. Use `encoding=` to choose one.

If the dates in the file are not written like `2024-01-31`, put their format in square brackets in the column's comment:

```sql
ALTER TABLE customer MODIFY start_date DATE COMMENT 'first order [%d/%m/%Y]';
```

MODIFY replaces the whole column definition, so repeat anything else the column has, such as NOT NULL or a default.

## Export to a csv file

```python
mydb.export_table_to_csv('customer.csv', 'customer')
mydb.export_query_to_csv('SELECT * FROM customer WHERE active = 1', 'active.csv')
```

- Files are written as UTF-8. If you will open the file in Excel, add `encoding='utf-8-sig'` so accents show correctly.
- NULL is written as `None`.
- Binary columns, such as BLOB, are not exported in a form that can be loaded back.

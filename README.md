# mysqldave

A small Python wrapper that makes MySQL simpler to use. It connects, runs queries, and moves tables to and from csv files.

### Install

Python 3.8 or later is required.

```
pip install mysqldave_package
```

### Example

```python
from mysqldave_package.mysqldave import mysql_db

mydb = mysql_db()       # asks for the connection details if none are saved
print(mydb.dbversion())
print(mydb.query('SELECT * FROM world.city LIMIT 5'))
mydb.close()
```

### Test your connection from the command line

```
py -m mysqldave_package.mysqldave
```

This connects and lists your databases.

### More

- [Quick Start Guide](https://github.com/daveskura/mysqldave/blob/main/QuickStart.md): connecting, queries, and csv files
- [Methods](https://github.com/daveskura/mysqldave/blob/main/methods.md): what each method does
- [Changelog](https://github.com/daveskura/mysqldave/blob/main/CHANGELOG.md): what changed in each version

Useful MySQL queries:

- [Admin queries](https://github.com/daveskura/mysqldave/blob/main/Admin%20Query%20SQL.md)
- [Cancelling queries](https://github.com/daveskura/mysqldave/blob/main/Cancel%20Queries.md)
- [Database size and row counts](https://github.com/daveskura/mysqldave/blob/main/DB%20Analysis%20Queries.md)
- [Table statistics](https://github.com/daveskura/mysqldave/blob/main/Admin%20Statitics%20SQL.md)
- [Backup and restore](https://github.com/daveskura/mysqldave/blob/main/Restore.md)

### License

GNU General Public License v3. See [LICENSE](https://github.com/daveskura/mysqldave/blob/main/LICENSE).

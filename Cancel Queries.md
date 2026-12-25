# Cancel queries

Find the query's id first, then stop it.

### In SQL

```sql
SHOW FULL PROCESSLIST;

KILL QUERY 9255451;   -- stops the query and keeps the connection
KILL 9255451;         -- closes the connection
```

On Amazon RDS:

```sql
CALL mysql.rds_kill_query(9255451);   -- stops the query
CALL mysql.rds_kill(9255451);         -- closes the connection
```

### With mysqladmin

This closes the connection. You are asked for the password.

```
mysqladmin -u USERNAME -p processlist

mysqladmin -u USERNAME -p kill 9255451
```

### Open the mysql command line

```
mysql -u USERNAME -p -h HOSTNAME
```

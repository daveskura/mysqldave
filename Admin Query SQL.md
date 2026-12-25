# Admin queries

```sql
-- show table locks
show open tables 
where In_Use > 0 ;
```

```sql
-- Find Running Queries
SELECT
    conn_id   -- the id to use with KILL
    ,user
    ,db as _schema
    ,time as seconds_duration
    ,current_statement as query 
    ,A.* 
FROM SYS.PROCESSLIST A
WHERE db is not null and command is not null;
```

```sql
-- stop running query
KILL QUERY 9255451;   -- the conn_id from the query above
```

```sql
-- show users
SELECT *
FROM mysql.user;
```


```sql
-- show current logged in user
SELECT current_user();
```

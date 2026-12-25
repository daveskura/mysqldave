# Backup and restore

You are asked for the password in each case.

### Back up a database

```
mysqldump -u database_username -p database_name > database_backup_file.sql
```

### Restore a database

```
mysql -u database_username -p database_name < database_backup_file.sql
```

### Restore one database from a full MySQL dump file

```
mysql -u database_username -p --one-database database_name1 < all_databases_backup_file.sql
```

### Copy a database to another server in one command

```
mysqldump -u database_username -p database_name | mysql -h remote_host -u remote_database_username -p remote_database_name
```

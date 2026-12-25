# Quick Start Guide

### test your database connection on the commandline
py -m mysqldave_package.mysqldave

You will be prompted for connection details if they are not saved locally.  You can type in the details when prompted for the test connect and decide to either save them locally or not using the prompts.

### Use environment variables or a .env file

Put these in a file named .env in the folder you run your program from, or set them as environment variables.  A connection saved with saveConnectionDefaults() takes priority.

    MYSQLDAVE_DB_USERNAME=
    MYSQLDAVE_DB_PASSWORD=
    MYSQLDAVE_DB_HOST=localhost
    MYSQLDAVE_DB_PORT=3306
    MYSQLDAVE_DB_NAME=

### If your MySQL database is installed on your laptop/pc

You can either enter in the password when prompted or save the password locally once using the method saveConnectionDefaults().  Calling this method once creates a .schemawiz_config2 file in the current folder.  The password in it is only lightly scrambled, not encrypted, so keep the file private and out of Git.  After this you don't have to call the saveConnectionDefaults() method again unless the password changes.

---

#### Try just connecting and follow the prompts:
>
> from mysqldave_package.mysqldave import mysql_db 
>
> mydb = mysql_db()
>
> print(mydb.dbversion())
>
> mydb.close()
> 


### If your MySQL database is installed with other connection details

Save the connection details locally once using the method saveConnectionDefaults().  Calling this method once creates a .schemawiz_config2 file in the current folder.  The password in it is only lightly scrambled, not encrypted, so keep the file private and out of Git.  After this you don't have to call the saveConnectionDefaults() method again unless the connection details change.

---
>
> from mysqldave_package.mysqldave import mysql_db 
>
> mydb = mysql_db()
>
> mydb.saveConnectionDefaults(DB_USERNAME,DB_USERPWD,DB_HOST,DB_PORT,DB_NAME)
>
> print(mydb.dbversion())
>
> mydb.close()
> 

### Connect and run your queries using execute(qry),query(qry),queryone(qry),export_query_to_str(qry)

>
> from mysqldave_package.mysqldave import mysql_db 
>
> mydb = mysql_db()
>
> print(mydb.dbversion())
>
> print(' - - - - - - - - - - - - - - - - - - - - - - - - - - -  \n')
>
> print('table_count = ' + str(mydb.queryone('SELECT COUNT(*) as table_count FROM INFORMATION_SCHEMA.TABLES')))
>
> print(' - - - - - - - - - - - - - - - - - - - - - - - - - - -  \n')
> 
> qry = """
>
> SELECT DISTINCT table_catalog as database_name, table_schema as schema 
>
> FROM INFORMATION_SCHEMA.TABLES
>
> """
>
> print(mydb.export_query_to_str(qry,'\t'))
> 
> mydb.close()
> 

### Load a MySQL table from a matching csv file

>
> from mysqldave_package.mysqldave import mysql_db 
>
> mydb = mysql_db()
>
> mydb.load_csv_to_table('customer.csv','customer',True,'\t') # truncate first=True, delimiter=tab
>
> print('Table loaded')
>
> mydb.close()
>

### Export a MySQL table to a csv file

>
> from mysqldave_package.mysqldave import mysql_db 
>
> mydb = mysql_db()
>
> mydb.export_table_to_csv('customer.csv','customer','\t') # delimiter=tab
>
> print('csv file created ')
>
> mydb.close()
>

### mysql_db(DSN='default')
Use the connection saved under this name.  Pass 'SELECT' to pick from a list of saved connections.

### usage()
print a short example program

### dbversion()
returns MySQL version

### savepwd(pwd)
saved password locally so you dont have to pass it in next time

### saveConnectionDefaults(DB_USERNAME,DB_USERPWD,DB_HOST,DB_PORT,DB_NAME)
save all connection details locally

### useConnectionDetails(DB_USERNAME,DB_USERPWD,DB_HOST,DB_PORT,DB_NAME)
Use these connection details and connect.  

### is_an_int(prm)
utility.  check if value it an int

### export_query_to_str(qry,szdelimiter=',')
Run query.
Return results in a string formatted like a table

### export_query_to_csv(qry,csv_filename,szdelimiter=',')
Run query.
Return save results in file 

### export_table_to_csv(csvfile,tblname,szdelimiter=',')
Read Table.
Return results in a file 

### load_csv_to_table(csvfile,tblname,withtruncate=True,szdelimiter=',')
Load a table from a csv file.  The first row must hold the column names.

### does_table_exist(tblname)
utility check if table exists

### close()
close database connection

### connect(self)
Connect to the database

### execute(qry,params=None)
Connect to the database and run the query.  Pass values for %s placeholders in params.

### query(qry)
Connect to the database and run the query.
Return all data from query

### commit()
database commit

### commandline
connect & version check

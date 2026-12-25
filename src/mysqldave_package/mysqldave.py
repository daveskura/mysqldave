"""
  Dave Skura

  File Description: replaceo
"""
from dotenv import find_dotenv, load_dotenv
import csv
import os
import getpass
import locale
import re
import mysql.connector
from datetime import datetime
import time
from garbledave_package.garbledave import garbledave
import logging

def main():
        logging.basicConfig(level=logging.ERROR)
        mydb = mysql_db()

        data = mydb.query("""
                SELECT
                        (@row_number:=@row_number + 1) AS row_num,
                        L.*
                FROM (
                        SELECT DISTINCT table_schema
                        FROM INFORMATION_SCHEMA.TABLES
                        WHERE table_schema NOT IN (
                                'performance_schema',
                                'sys',
                                'information_schema'
                        )
                ) L,
                (SELECT @row_number := 0) x
                ORDER BY table_schema;
        """)

        print(data)
        mydb.close()

def text_encoding(filename):
        """Return utf-8 when the file is valid utf-8, otherwise this computer's own encoding."""
        try:
                with open(filename,'r',encoding='utf-8-sig') as f:
                        while f.read(1024 * 1024):
                                pass
                return 'utf-8-sig'
        except UnicodeDecodeError:
                return locale.getpreferredencoding(False)

class dbconnection_details:
        def __init__(self,DSN):
                self.DSN = DSN

                self.DatabaseType='MySQL'
                self.updated='Feb 28/2023'

                self.settings_loaded_from_file = False

                self.DB_USERNAME=''
                self.DB_USERPWD=''
                self.DB_HOST=''
                self.DB_PORT=''
                self.DB_NAME=''
                self.loadSettingsFromFile()

        def loadSettingsFromFile(self):
                # First load environment defaults.
                # Look in the folder the program runs from, not where this package is installed.
                load_dotenv(find_dotenv(usecwd=True))

                # They only apply to the default connection.  A name that is not saved, such
                # as a mistyped one, must not quietly connect to a different database.
                settings = os.environ if self.DSN in ('default','') else {}
                self.DB_USERNAME = settings.get('MYSQLDAVE_DB_USERNAME', '')
                self.DB_USERPWD = settings.get('MYSQLDAVE_DB_PASSWORD', '')
                self.DB_HOST = settings.get('MYSQLDAVE_DB_HOST', 'localhost')
                self.DB_PORT = settings.get('MYSQLDAVE_DB_PORT', '3306')
                self.DB_NAME = settings.get('MYSQLDAVE_DB_NAME', '')

                self.settings_loaded_from_file = False

                # A saved DBA profile takes priority over .env.
                try:
                        with open('.schemawiz_config2', 'r', encoding=text_encoding('.schemawiz_config2')) as f:
                                connectionfiledata = f.read()

                        for connectionline in connectionfiledata.splitlines():
                                if not connectionline.strip():
                                        continue

                                connectionstr = garbledave().ungarbleit(connectionline)
                                connarr = connectionstr.split(' - ')

                                if len(connarr) >= 6 and connarr[0] == self.DSN:
                                        self.DB_USERNAME = connarr[1]
                                        # the password itself may contain ' - '
                                        self.DB_USERPWD = ' - '.join(connarr[2:-3])
                                        self.DB_HOST = connarr[-3]
                                        self.DB_PORT = connarr[-2]
                                        self.DB_NAME = connarr[-1]
                                        self.settings_loaded_from_file = True
                                        break

                except FileNotFoundError:
                        pass
                except Exception:
                        logging.exception('Unable to read saved database settings.')

        def dbconnectionstr(self):
                return 'dsn=' + self.DSN + '; usr=' + self.DB_USERNAME + '; svr=' + self.DB_HOST + '; port=' + str(self.DB_PORT) + '; DB Name=' + self.DB_NAME

        def saveConnectionDefaults(self, DB_USERNAME='unknown', DB_USERPWD='unknown', DB_HOST='unknown', DB_PORT='unknown', DB_NAME='unknown'):

                connectionstr = (
                        self.DSN + ' - ' +
                        DB_USERNAME + ' - ' +
                        DB_USERPWD + ' - ' +
                        DB_HOST + ' - ' +
                        str(DB_PORT) + ' - ' +
                        DB_NAME
                )

                saved_lines = []

                try:
                        with open('.schemawiz_config2', 'r', encoding=text_encoding('.schemawiz_config2')) as f:
                                for line in f:
                                        line = line.rstrip('\r\n')
                                        if not line:
                                                continue

                                        try:
                                                existing = garbledave().ungarbleit(line)
                                                existing_dsn = existing.split(' - ', 1)[0]
                                        except Exception:
                                                saved_lines.append(line)
                                                continue

                                        if existing_dsn != self.DSN:
                                                saved_lines.append(line)

                except FileNotFoundError:
                        pass

                saved_lines.append(garbledave().garbleit(connectionstr))

                with open('.schemawiz_config2', 'w', encoding='utf-8') as f:
                        f.write('\n'.join(saved_lines) + '\n')

                self.loadSettingsFromFile()

class tfield:
        def __init__(self):
                self.table_name = ''
                self.column_name = ''
                self.data_type = ''
                self.Need_Quotes = ''
                self.ordinal_position = -1
                self.comment = '' # dateformat in csv [%Y/%m/%d]

class mysql_db:
        def showDSNList(self):
                """List the saved connections and return the DSN the user picks."""
                dsnlist = []
                try:
                        with open('.schemawiz_config2','r',encoding=text_encoding('.schemawiz_config2')) as f:
                                connectionlines = f.read().splitlines()
                except FileNotFoundError:
                        connectionlines = []

                for connectionline in connectionlines:
                        connarr = garbledave().ungarbleit(connectionline).split(' - ')
                        if len(connarr) >= 6:
                                print(len(dsnlist),connarr[0],connarr[1],connarr[-3])
                                dsnlist.append(connarr[0])

                if not dsnlist:
                        raise ValueError('There are no saved connections to pick from.')

                return dsnlist[int(input('Pick a DSN :') or 0)]

        def usage(self):
                """Print and return a short example program."""
                msg = 'from mysqldave_package.mysqldave import mysql_db \n'
                msg += 'mydb = mysql_db(dsn) \n'
                msg += 'mydb.connect() \n'
                msg += 'query=""" \n'
                msg += 'SELECT * \n'
                msg += 'FROM INFORMATION_SCHEMA.COLUMNS \n'
                msg += 'ORDER BY table_catalog,table_schema,table_name,ordinal_position \n'
                msg += '""" \n'
                msg += 'csv_filename=dsn + "-columns.csv" \n'
                msg += 'delimiter="\\t" \n'
                msg += 'mydb.export_query_to_csv(query,csv_filename,delimiter) \n'
                msg += 'mydb.close() \n'
                print(msg)
                return msg

        def __init__(self,DSN='default',DB_USERPWD='no-password-supplied',DB_SCHEMA='no-schema-supplied'):
                if DSN.upper().strip() == 'SELECT':
                        self.DSN = self.showDSNList()
                else:
                        self.DSN = DSN.replace('_','')
                self.delimiter = ''
                self.delimiter_replace = '^~^'
                self.enable_logging = False
                self.max_loglines = 500
                self.db_conn_dets = dbconnection_details(self.DSN)
                self.dbconn = None
                self.cur = None
                self.replacing_rows = False     # True while a csv load has uncommitted changes
                self.explicit_details = False   # True once the caller supplies the login, even with a blank password

                if DB_USERPWD != 'no-password-supplied':
                        self.db_conn_dets.DB_USERPWD = DB_USERPWD                       #if you pass in a password it overwrites the stored pwd
                        self.explicit_details = True

                if DB_SCHEMA != 'no-schema-supplied':
                        self.db_conn_dets.DB_SCHEMA = DB_SCHEMA                 #if you pass in a schema it overwrites the stored schema

        def getbetween(self,srch_str,chr_strt,chr_end,srch_position=0):
                foundit = 0
                string_of_interest = ''
                for i in range(srch_position,len(srch_str)):
                        if (srch_str[i] == chr_strt ):
                                foundit += 1

                        if (srch_str[i] == chr_end ):
                                foundit -= 1
                        if (len(string_of_interest) > 0 and (foundit == 0)):
                                break
                        if (foundit > 0):
                                string_of_interest += srch_str[i]

                return string_of_interest[1:]

        def getfielddefs(self,dbname,tablename):
                tablefields = []
                sql = """
SELECT  column_name
    ,CAST(data_type as char(255)) as data_type
        ,CASE
        WHEN lower(data_type) in ('date','timestamp') THEN 'QUOTE'
        WHEN lower(data_type) in ('char','varchar','text','mediumtext','longtext') THEN 'QUOTE'
        WHEN lower(data_type) in ('blob','mediumblob','longblob','json') THEN 'QUOTE'
        ELSE
            'NO QUOTE'
    END as Need_Quotes
    ,ordinal_position
    ,CAST(column_comment as char(255)) as column_comment

FROM INFORMATION_SCHEMA.COLUMNS isc
WHERE upper(table_schema) = upper(%s) and
    upper(table_name) = upper(%s)
ORDER BY ordinal_position
                """

                self.execute(sql,(dbname,tablename))
                data = self.cur.fetchall()
                for row in data:
                        fld = tfield()
                        fld.table_name = tablename
                        fld.column_name = row[0]
                        fld.data_type = row[1]
                        fld.Need_Quotes = row[2]
                        fld.ordinal_position = row[3]
                        fld.comment = row[4]

                        tablefields.append(fld)

                return tablefields

        def dbstr(self):
                return self.db_conn_dets.dbconnectionstr()

        def dbversion(self):
                return self.queryone('SELECT VERSION()')

        def clean_column_name(self,col_name):

                col = col_name.replace(' ','_')
                new_column_name = ''
                for i in range(0,len(col)):
                        if 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_'.find(col[i]) > -1:
                                new_column_name += col[i]

                return new_column_name

        def clean_text(self,ptext): # remove optional double quotes
                text = ptext.replace(self.delimiter_replace,self.delimiter).strip()
                if (text[:1] == '"' and text[-1:] == '"'):
                        return text[1:-1]
                else:
                        return text

        def count_chars(self,data,exceptchars=''):
                chars_in_hdr = {}
                for i in range(0,len(data)):
                        if data[i] != '\n' and exceptchars.find(data[i]) == -1:
                                if data[i] in chars_in_hdr:
                                        chars_in_hdr[data[i]] += 1
                                else:
                                        chars_in_hdr[data[i]] = 1
                return chars_in_hdr

        def count_alpha(self,alphadict):
                count = 0
                for ch in alphadict:
                        if 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'.find(ch) > -1:
                                count += alphadict[ch]
                return count

        def count_nbr(self,alphadict):
                count = 0
                for ch in alphadict:
                        if '0123456789'.find(ch) > -1:
                                count += alphadict[ch]
                return count

        def logquery(self,logline,duration=0.0):
                if self.enable_logging:
                        startat = (datetime.now())
                        startdy = str(startat.year) + '-' + ('0' + str(startat.month))[-2:] + '-' + str(startat.day)
                        starttm = str(startat.hour) + ':' + ('0' + str(startat.minute))[-2:] + ':' + ('0' + str(startat.second))[-2:]
                        start_dtm = startdy + ' ' + starttm
                        preline = start_dtm + '\nduration=' + str(duration) + '\n'

                        # the query has already run, so a logging problem must not look like a failed query
                        try:
                                logs = []
                                if os.path.exists('.querylog'):
                                        with open('.querylog','r',encoding='utf-8',errors='replace') as f:
                                                logs = f.read().splitlines()

                                logs.insert(0,preline + logline + '\n ------------ ')
                                with open('.querylog','w',encoding='utf-8',errors='replace') as f:
                                        for line in logs[:self.max_loglines + 1]:
                                                f.write(line + '\n')
                        except OSError:
                                logging.exception('Unable to write to .querylog')

        def savepwd(self,pwd):
                """Update the password and save the current connection profile locally."""
                self.db_conn_dets.DB_USERPWD = pwd
                if self.db_conn_dets.DB_USERNAME and self.db_conn_dets.DB_HOST and self.db_conn_dets.DB_PORT:
                        self.db_conn_dets.saveConnectionDefaults(
                                self.db_conn_dets.DB_USERNAME,
                                self.db_conn_dets.DB_USERPWD,
                                self.db_conn_dets.DB_HOST,
                                self.db_conn_dets.DB_PORT,
                                self.db_conn_dets.DB_NAME
                        )

        def saveConnectionDefaults(self,DB_USERNAME,DB_USERPWD,DB_HOST,DB_PORT,DB_NAME):
                self.db_conn_dets.saveConnectionDefaults(DB_USERNAME,DB_USERPWD,DB_HOST,DB_PORT,DB_NAME)

        def useConnectionDetails(self,DB_USERNAME,DB_USERPWD,DB_HOST,DB_PORT,DB_NAME):

                self.db_conn_dets.DB_USERNAME = DB_USERNAME
                self.db_conn_dets.DB_USERPWD = DB_USERPWD
                self.db_conn_dets.DB_HOST = DB_HOST
                self.db_conn_dets.DB_PORT = DB_PORT
                self.db_conn_dets.DB_NAME = DB_NAME
                self.db_conn_dets.DB_SCHEMA = ''
                self.explicit_details = True
                self.connect()

        def is_an_int(self,prm):
                        try:
                                if int(prm) == int(prm):
                                        return True
                                else:
                                        return False
                        except:
                                        return False

        def export_query_to_str(self,qry,szdelimiter=','):
                self.execute(qry)
                lines = [szdelimiter.join([i[0] for i in self.cur.description])]
                for row in self.cur:
                        lines.append(szdelimiter.join([str(val) for val in row]))

                return '\n'.join(lines) + '\n'

        def export_query_to_csv(self,qry,csv_filename,szdelimiter=',',encoding='utf-8'):
                """Write query results to a file, quoting values only where the csv format needs it.

                Use encoding='utf-8-sig' for files that will be opened in Excel.
                """
                self.execute(qry)
                hdrs = [i[0] for i in self.cur.description]
                try:
                        with open(csv_filename,'w',newline='',encoding=encoding) as f:
                                if len(szdelimiter) == 1:
                                        writer = csv.writer(f,delimiter=szdelimiter,lineterminator=os.linesep)
                                        writer.writerow(hdrs)
                                        for row in self.cur:
                                                writer.writerow([str(val) for val in row])
                                else:   # the csv module only supports single character delimiters
                                        f.write(szdelimiter.join(hdrs) + os.linesep)
                                        for row in self.cur:
                                                f.write(szdelimiter.join([str(val) for val in row]) + os.linesep)
                except Exception:
                        self.cur.fetchall()     # clear the unread rows so the next query can run
                        raise

        def export_table_to_csv(self,csvfile,tblname,szdelimiter=',',encoding='utf-8'):
                if not self.does_table_exist(tblname):
                        raise Exception('Table does not exist.  Create table first')

                self.export_query_to_csv('SELECT * FROM ' + tblname,csvfile,szdelimiter,encoding)


        def handledblquotes(self,rowwithquotes):
                newstr = ''
                quotecount = 0
                cvtmode = False
                for i in range (0,len(rowwithquotes)):
                        if rowwithquotes[i] == '"':
                                quotecount += 1

                        if (quotecount % 2) == 1:
                                cvtmode = True
                        else:
                                cvtmode = False

                        if cvtmode and rowwithquotes[i] == self.delimiter:
                                newstr += self.delimiter_replace
                        elif rowwithquotes[i] != '"':
                                newstr += rowwithquotes[i]

                return newstr


        def split_table_name(self,tblname):
                """Return (schema, table), using the connected database when no schema is given."""
                if '.' in tblname:
                        return tuple(tblname.split('.',1))
                return self.db_conn_dets.DB_NAME, tblname

        def read_csv_rows(self,f,szdelimiter):
                """Yield (line number, values) for each non blank row."""
                if len(szdelimiter) == 1:
                        reader = csv.reader(f,delimiter=szdelimiter,skipinitialspace=True)
                        for row in reader:
                                if any(val.strip() for val in row):
                                        yield reader.line_num, row
                else:   # the csv module only supports single character delimiters
                        for linenbr, line in enumerate(f,1):
                                if line.strip() != '':
                                        yield linenbr, line.rstrip('\r\n').split(szdelimiter)

        def match_column(self,hdr,fields_by_name):
                """Find the table column for a csv heading, or None."""
                hdr = hdr.strip()
                with_digits = ''.join([ch for ch in hdr.replace(' ','_') if ch == '_' or (ch.isascii() and ch.isalnum())])
                for name in (hdr, with_digits, self.clean_column_name(hdr)):
                        if name.lower() in fields_by_name:
                                return fields_by_name[name.lower()]
                return None

        def csv_value(self,text,fld):
                """Convert csv text to the value to insert into this column."""
                val = text.strip()
                if val.lower() in ('none','null'):
                        return None

                data_type = fld.data_type.strip().lower() if fld else ''
                if fld is None or data_type.endswith(('char','text','blob','binary')):
                        return val
                if val == '':
                        return None
                if val.lower() in ('true','false') and data_type in ('tinyint','smallint','int','bigint','bit'):
                        return int(val.lower() == 'true')
                if data_type == 'bit':
                        return int(val)
                return val

        def date_format(self,fld):
                """Return the csv date format from a column comment such as [%Y/%m/%d], or ''."""
                if fld and fld.data_type.strip().lower() in ('date','datetime','timestamp'):
                        found = re.search(r'\[([^\]]*%[^\]]*)\]',fld.comment or '')
                        if found:
                                return found.group(1).strip()
                return ''

        def check_rows_can_be_replaced(self,tblname):
                """Refuse, as TRUNCATE does, when other tables have foreign keys to this one.

                DELETE could otherwise cascade and remove rows from those tables.
                """
                schema, table = self.split_table_name(tblname)
                self.execute("""
SELECT count(*)
FROM information_schema.referential_constraints
WHERE @@foreign_key_checks = 1 and
    upper(unique_constraint_schema) = upper(%s) and upper(referenced_table_name) = upper(%s) and
    not (upper(constraint_schema) = upper(%s) and upper(table_name) = upper(%s))
                """,(schema,table,schema,table))
                if self.cur.fetchall()[0][0] > 0:
                        raise Exception('Cannot replace the rows in ' + tblname + ' because other tables have foreign keys to it')

        def load_csv_to_table(self,csvfile,tblname,withtruncate=True,szdelimiter=',',fields='',withextrafields={},encoding=None):
                """Load a csv file with a heading row into an existing table.

                withtruncate replaces the existing rows.  The load is one transaction, so
                if any row fails the table is left as it was.  Tables that do not support
                transactions, such as MyISAM, cannot be put back.
                """
                self.delimiter = szdelimiter

                if not self.does_table_exist(tblname):
                        raise Exception('Table does not exist.  Create table first')

                table_fields = self.getfielddefs(*self.split_table_name(tblname))
                fields_by_name = {fld.column_name.lower(): fld for fld in table_fields}
                extravalues = list(withextrafields.values())

                if encoding is None:
                        encoding = text_encoding(csvfile)

                # check the whole file first
                with open(csvfile,'r',newline='',encoding=encoding) as f:
                        rows = self.read_csv_rows(f,szdelimiter)
                        _, hdrs = next(rows,(0,None))
                        if hdrs is None:
                                raise ValueError(csvfile + ' is empty')
                        for linenbr, row in rows:
                                if len(row) != len(hdrs):
                                        raise ValueError(csvfile + ' line ' + str(linenbr) + ' has ' + str(len(row)) + ' values but the heading has ' + str(len(hdrs)))

                if fields != '':
                        column_sql = fields
                        columns = [fields_by_name.get(name.strip().strip('`').lower()) for name in fields.split(',')]
                        if len(columns) != len(extravalues) + len(hdrs):
                                raise ValueError('fields names ' + str(len(columns)) + ' columns but there are ' + str(len(extravalues) + len(hdrs)) + ' values in each row')
                else:
                        names = list(withextrafields) + hdrs
                        columns = [self.match_column(name,fields_by_name) for name in names]
                        missing = [name for name, fld in zip(names,columns) if fld is None]
                        if missing:
                                raise ValueError('No matching column in ' + tblname + ' for: ' + ', '.join(missing))
                        column_sql = ','.join(['`' + fld.column_name.replace('`','``') + '`' for fld in columns])

                # date columns can hold their csv date format in the column comment, such as [%Y/%m/%d]
                placeholders = []
                formats = []
                for fld in columns:
                        dt_fmt = self.date_format(fld)
                        formats.append(dt_fmt)
                        placeholders.append('str_to_date(%s,%s)' if dt_fmt else '%s')

                isqlhdr = 'INSERT INTO ' + tblname + '(' + column_sql + ') VALUES '
                rowsql = '(' + ','.join(placeholders) + ')'

                if withtruncate:
                        self.check_rows_can_be_replaced(tblname)

                # SET autocommit is used because START TRANSACTION would release LOCK TABLES.
                # If the caller already has a transaction open, or turned autocommit off, only the
                # load is undone when it fails, and the commit is left to them.
                own_transaction = self.dbconn.autocommit and not self.dbconn.in_transaction
                try:
                        if own_transaction:
                                self.execute('SET autocommit = 0')
                        else:
                                self.execute('SAVEPOINT mysqldave_load')
                        self.replacing_rows = True

                        if withtruncate:
                                self.execute('DELETE FROM ' + tblname)

                        rowcount = 0
                        params = []
                        with open(csvfile,'r',newline='',encoding=encoding) as f:
                                rows = self.read_csv_rows(f,szdelimiter)
                                next(rows)
                                for _, row in rows:
                                        values = extravalues + [self.csv_value(val,fld) for val, fld in zip(row,columns[len(extravalues):])]
                                        for val, dt_fmt in zip(values,formats):
                                                params.append(val)
                                                if dt_fmt:
                                                        params.append(dt_fmt)
                                        rowcount += 1
                                        if rowcount == 500:
                                                self.execute(isqlhdr + ','.join([rowsql] * rowcount),params)
                                                rowcount = 0
                                                params = []

                        if rowcount > 0:
                                self.execute(isqlhdr + ','.join([rowsql] * rowcount),params)

                        if own_transaction:
                                self.execute('COMMIT')
                        else:
                                self.execute('RELEASE SAVEPOINT mysqldave_load')
                except Exception:
                        self.replacing_rows = False
                        self.undo_load(own_transaction)
                        raise
                except BaseException:
                        # Ctrl+C can stop halfway through a reply from the server, so the connection
                        # can't be used again.  MySQL rolls back when it is dropped.
                        self.replacing_rows = False
                        self.drop_connection()
                        raise

                self.replacing_rows = False
                if own_transaction:
                        self.execute('SET autocommit = 1')

        def undo_load(self,own_transaction):
                """Roll back a failed load."""
                try:
                        if own_transaction:
                                self.cur.execute('ROLLBACK')
                                self.cur.execute('SET autocommit = 1')
                        else:
                                self.cur.execute('ROLLBACK TO SAVEPOINT mysqldave_load')
                except Exception:
                        # the connection is gone or unusable; MySQL rolls back when it is dropped
                        self.drop_connection()

        def drop_connection(self):
                """Disconnect even if the connection is no longer usable."""
                dbconn = self.dbconn
                self.dbconn = None
                self.cur = None
                if dbconn is not None:
                        try:
                                # the C version of the connector may only have close()
                                getattr(dbconn,'shutdown',dbconn.close)()
                        except mysql.connector.Error:
                                logging.debug('Error while dropping the connection',exc_info=True)

        def does_table_exist(self,tblname):
                self.execute("""
SELECT count(*)
FROM information_schema.tables
WHERE upper(table_schema) = upper(%s) and upper(table_name) = upper(%s)
                """,self.split_table_name(tblname))
                return self.cur.fetchall()[0][0] > 0

        def close(self):
                """Close the connection safely; this is also valid before connect()."""
                if self.dbconn is not None:
                        try:
                                if self.dbconn.is_connected():
                                        self.dbconn.close()
                        finally:
                                self.dbconn = None
                                self.cur = None

        def _ensure_connected(self):
                """Open a connection when one does not exist or is no longer active."""
                if self.dbconn is None or not self.dbconn.is_connected():
                        if self.replacing_rows:
                                raise RuntimeError('The connection was lost while loading, so no rows were changed')
                        self.connect()

        def ask_for_database_details(self):
                print('Asking about DSN: ' + self.DSN)

                self.db_conn_dets.DB_HOST = input('DB_HOST (localhost): ') or 'localhost'
                self.db_conn_dets.DB_PORT = input('DB_PORT (3306): ') or '3306'
                self.db_conn_dets.DB_NAME = input('DB_NAME: ')
                self.db_conn_dets.DB_USERNAME = input('DB_USERNAME: ')
                self.db_conn_dets.DB_USERPWD = getpass.getpass('DB_USERPWD: ')

                if not self.db_conn_dets.DB_USERNAME:
                        raise ValueError('Database username is required.')

        def connect(self):
                connects_entered = False
                self.close()    # do not leave an earlier connection open

                # a blank password is valid when it was supplied or saved on purpose
                pwd_known = self.db_conn_dets.DB_USERPWD or self.explicit_details or self.db_conn_dets.settings_loaded_from_file
                if not self.db_conn_dets.DB_USERNAME or not pwd_known:
                        self.ask_for_database_details()
                        connects_entered = True

                try:
                        self.dbconn = mysql.connector.connect(
                                host=self.db_conn_dets.DB_HOST,
                                port=int(self.db_conn_dets.DB_PORT),
                                user=self.db_conn_dets.DB_USERNAME,
                                password=self.db_conn_dets.DB_USERPWD,
                                database=self.db_conn_dets.DB_NAME,
                                autocommit=True
                        )

                        self.cur = self.dbconn.cursor()

                        if connects_entered:
                                user_response_to_save = input(
                                        'Save this connection locally? (y/n): '
                                )

                                if user_response_to_save.upper().startswith('Y'):
                                        self.saveConnectionDefaults(
                                                self.db_conn_dets.DB_USERNAME,
                                                self.db_conn_dets.DB_USERPWD,
                                                self.db_conn_dets.DB_HOST,
                                                self.db_conn_dets.DB_PORT,
                                                self.db_conn_dets.DB_NAME
                                        )

                except mysql.connector.Error as e:
                        self.dbconn = None
                        self.cur = None
                        raise RuntimeError(f'MySQL connection failed: {e}') from e

        def query(self,qry):
                self._ensure_connected()
                self.execute(qry)
                all_rows_of_data = self.cur.fetchall()
                return all_rows_of_data

        def commit(self):
                """Commit a transaction you started.  Otherwise each statement is already committed."""
                if self.dbconn is not None and self.dbconn.in_transaction:
                        self.dbconn.commit()

        def execute(self,qry,params=None):
                """Run a query.  Pass values for %s placeholders in params."""
                try:
                        begin_at = time.time() * 1000
                        self._ensure_connected()
                        if params is None:
                                self.cur.execute(qry)
                        else:
                                self.cur.execute(qry,params)

                        end_at = time.time() * 1000
                except Exception as e:
                        raise Exception("SQL ERROR:\n\n" + str(e)) from e

                self.logquery(qry,end_at - begin_at)

        def queryone(self,select_one_fld):
                """Return the first value of the first row.  Raises an exception if there are no rows."""
                self.execute(select_one_fld)
                try:
                        retval = self.cur.fetchone()
                        self.cur.fetchall()     # clear any other rows so the next query can run
                except Exception as e:
                        raise Exception("SQL ERROR:\n\n" + str(e)) from e

                if retval is None:
                        raise Exception("SQL ERROR:\n\nThe query returned no rows")
                return retval[0]

if __name__ == '__main__':
        main()

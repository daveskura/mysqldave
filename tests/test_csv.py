"""Tests for csv import/export and connecting. No MySQL server is needed."""
import os
import subprocess
import sys
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from mysqldave_package import mysqldave
from mysqldave_package.mysqldave import mysql_db


class FakeCursor:
    """Answers the information_schema lookups and records everything else."""

    def __init__(self, columns=(), rows=(), names=()):
        self.columns = columns
        self.rows = list(rows)
        self.description = [(n,) for n in names]
        self.calls = []     # statements that read or change data
        self.log = []       # those plus transaction control
        self.fail_on = None
        self.foreign_keys = 0
        self.pending = []

    def execute(self, sql, params=None):
        if self.pending:
            raise RuntimeError('Unread result found')
        if self.fail_on and self.fail_on in sql:
            self.log.append('FAILED')
            raise RuntimeError('Incorrect integer value')
        if sql in ('SET autocommit = 0', 'SET autocommit = 1', 'COMMIT', 'ROLLBACK') or 'SAVEPOINT' in sql:
            self.log.append(sql)
        elif 'referential_constraints' in sql:
            self.pending = [(self.foreign_keys,)]
        elif 'information_schema.tables' in sql:
            self.pending = [(1 if self.columns else 0,)]
        elif 'INFORMATION_SCHEMA.COLUMNS' in sql:
            self.lookup = params
            self.pending = list(self.columns)
        else:
            self.calls.append((sql, params))
            self.log.append(sql.split(' ')[0])
            self.pending = list(self.rows)

    def fetchone(self):
        return self.pending.pop(0) if self.pending else None

    def fetchall(self):
        rows, self.pending = self.pending, []
        return rows

    def __iter__(self):
        return iter(self.fetchall())


def col(name, data_type, comment='', pos=1):
    return (name, data_type, 'QUOTE', pos, comment)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.old = os.getcwd()
        os.chdir(self.dir)
        self.env = patch.dict(os.environ, {'MYSQLDAVE_DB_USERNAME': 'u', 'MYSQLDAVE_DB_PASSWORD': 'p',
                                           'MYSQLDAVE_DB_NAME': 'shop'})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        os.chdir(self.old)
        shutil.rmtree(self.dir)

    def db(self, **kw):
        db = mysql_db()
        db.dbconn = MagicMock(in_transaction=False)
        db.cur = FakeCursor(**kw)
        return db

    def write(self, text):
        with open('in.csv', 'w', newline='') as f:
            f.write(text)


class TestLoad(Base):
    def test_values_keep_quotes_and_commas_and_are_not_put_in_the_sql(self):
        self.write('name,qty\n"O\'Brien, ""Pat""",5\nx\'); DROP TABLE t; --,\n')
        db = self.db(columns=[col('name', 'varchar'), col('qty', 'int')])
        db.load_csv_to_table('in.csv', 't')
        self.assertEqual(db.cur.calls[0][0], 'DELETE FROM t')
        sql, params = db.cur.calls[1]
        self.assertEqual(sql, 'INSERT INTO t(`name`,`qty`) VALUES (%s,%s),(%s,%s)')
        self.assertEqual(params, ['O\'Brien, "Pat"', '5', "x'); DROP TABLE t; --", None])

    def test_columns_match_by_name_and_keep_digits(self):
        self.write('address2,id,address1\nb,1,a\n')
        db = self.db(columns=[col('id', 'int'), col('address1', 'varchar'), col('address2', 'varchar')])
        db.load_csv_to_table('in.csv', 't', False)
        self.assertIn('(`address2`,`id`,`address1`)', db.cur.calls[0][0])

    def test_table_whose_columns_lost_their_digits_still_loads(self):
        self.write('address1\na\n')
        db = self.db(columns=[col('address', 'varchar')])
        db.load_csv_to_table('in.csv', 't', False)
        self.assertIn('(`address`)', db.cur.calls[0][0])

    def test_types(self):
        self.write('d,ts,flag,b,txt\n2024/01/31,2024-01-31 10:00:00,true,1,\n,null,0,0,None\n')
        db = self.db(columns=[col('d', 'date', 'when [%Y/%m/%d]'), col('ts', 'datetime', None),
                              col('flag', 'tinyint'), col('b', 'bit'), col('txt', 'text')])
        db.load_csv_to_table('in.csv', 't', False)
        sql, params = db.cur.calls[0]
        self.assertTrue(sql.endswith('VALUES (str_to_date(%s,%s),%s,%s,%s,%s),(str_to_date(%s,%s),%s,%s,%s,%s)'))
        self.assertEqual(params, ['2024/01/31', '%Y/%m/%d', '2024-01-31 10:00:00', 1, 1, '',
                                  None, '%Y/%m/%d', None, '0', 0, None])

    def test_bad_files_do_not_touch_the_table(self):
        columns = [col('a', 'int'), col('b', 'int')]
        for text in ('', 'a,b\n1\n', 'a,nope\n1,2\n'):
            self.write(text)
            db = self.db(columns=columns)
            with self.assertRaises(ValueError):
                db.load_csv_to_table('in.csv', 't')
            self.assertEqual(db.cur.calls, [])
        db = self.db(columns=columns)
        with self.assertRaises(FileNotFoundError):
            db.load_csv_to_table('missing.csv', 't')
        self.assertEqual(db.cur.calls, [])

    def test_schema_extra_fields_and_batches(self):
        self.write('a\n' + '1\n' * 1201)
        db = self.db(columns=[col('src', 'varchar'), col('a', 'int')])
        db.load_csv_to_table('in.csv', 'other.t', False, ',', 'src,a', {'src': 'file1'})
        self.assertEqual(db.cur.lookup, ('other', 't'))
        self.assertEqual([len(p) // 2 for _, p in db.cur.calls], [500, 500, 201])
        self.assertEqual(db.cur.calls[0][1][:2], ['file1', '1'])


class TestLoadTransaction(Base):
    def load(self, setup=None, **kw):
        self.write('n\n1\n')
        db = self.db(columns=[col('n', 'int')])
        if setup:
            setup(db)
        db.load_csv_to_table('in.csv', 't', **kw)
        return db

    def test_success_commits_and_restores_autocommit(self):
        self.assertEqual(self.load().cur.log, ['SET autocommit = 0', 'DELETE', 'INSERT', 'COMMIT', 'SET autocommit = 1'])

    def test_rejected_row_rolls_back(self):
        dbs = []

        def setup(db):
            dbs.append(db)
            db.cur.fail_on = 'INSERT'
        with self.assertRaisesRegex(Exception, 'Incorrect integer value'):
            self.load(setup)
        self.assertEqual(dbs[0].cur.log, ['SET autocommit = 0', 'DELETE', 'FAILED', 'ROLLBACK', 'SET autocommit = 1'])
        self.assertFalse(dbs[0].replacing_rows)

    def test_lost_connection_does_not_reconnect_and_carry_on(self):
        dbs = []

        def setup(db):
            dbs.append(db)
            cur, real = db.cur, db.cur.execute

            def execute(sql, params=None):
                real(sql, params)
                if sql.startswith('DELETE'):
                    db.dbconn.is_connected.return_value = False
            cur.execute = execute
        with patch.object(mysqldave.mysql.connector, 'connect') as connect:
            with self.assertRaisesRegex(Exception, 'connection was lost'):
                self.load(setup)
        connect.assert_not_called()

    def test_callers_own_transaction_is_left_to_them(self):
        db = self.load(lambda db: setattr(db.dbconn, 'autocommit', False))
        self.assertEqual(db.cur.log, ['SAVEPOINT mysqldave_load', 'DELETE', 'INSERT', 'RELEASE SAVEPOINT mysqldave_load'])

    def test_failure_inside_callers_transaction_undoes_only_the_load(self):
        dbs = []

        def setup(db):
            dbs.append(db)
            db.dbconn.in_transaction = True
            db.cur.fail_on = 'INSERT'
        with self.assertRaisesRegex(Exception, 'Incorrect integer value'):
            self.load(setup)
        self.assertEqual(dbs[0].cur.log, ['SAVEPOINT mysqldave_load', 'DELETE', 'FAILED', 'ROLLBACK TO SAVEPOINT mysqldave_load'])

    def test_ctrl_c_drops_the_connection_so_later_work_is_saved(self):
        dbs = []

        def setup(db):
            dbs.append((db, db.dbconn))
            real = db.cur.execute

            def execute(sql, params=None):
                if sql.startswith('INSERT'):
                    raise KeyboardInterrupt
                real(sql, params)
            db.cur.execute = execute
        with self.assertRaises(KeyboardInterrupt):
            self.load(setup)
        db, old = dbs[0]
        old.shutdown.assert_called_once()
        self.assertFalse(db.replacing_rows)
        with patch.object(mysqldave.mysql.connector, 'connect') as connect:
            db.execute('q')
        self.assertTrue(connect.call_args.kwargs['autocommit'])

    def test_refuses_to_cascade_into_other_tables(self):
        dbs = []

        def setup(db):
            dbs.append(db)
            db.cur.foreign_keys = 1
        with self.assertRaisesRegex(Exception, 'foreign keys'):
            self.load(setup)
        self.assertEqual(dbs[0].cur.log, [])
        self.assertEqual(self.load(setup, withtruncate=False).cur.log[1], 'INSERT')

    def test_comment_that_is_not_a_date_format(self):
        self.write('ts,d\n2024-01-31 10:00:00,31/01/2024\n')
        db = self.db(columns=[col('ts', 'datetime', 'created [UTC]'), col('d', 'date', '[local] [%d/%m/%Y]')])
        db.load_csv_to_table('in.csv', 't', False)
        self.assertEqual(db.cur.calls[0][1], ['2024-01-31 10:00:00', '31/01/2024', '%d/%m/%Y'])

    def test_drop_connection_without_shutdown(self):
        db = self.db()
        old = db.dbconn = MagicMock(spec=['close'])
        old.close.side_effect = mysqldave.mysql.connector.Error('gone')
        db.drop_connection()
        old.close.assert_called_once()
        self.assertIsNone(db.dbconn)

    def test_reads_utf8_and_windows_files(self):
        for encoding in ('utf-8', 'utf-8-sig', 'cp1252'):
            with open('in.csv', 'w', encoding=encoding) as f:
                f.write('name\ncaf\u00e9\n')
            db = self.db(columns=[col('name', 'varchar')])
            with patch.object(mysqldave.locale, 'getpreferredencoding', return_value='cp1252'):
                db.load_csv_to_table('in.csv', 't', False)
            self.assertEqual(db.cur.calls[0][1], ['caf\u00e9'])


class TestExportAndQuery(Base):
    def test_any_text_can_be_exported_and_loaded(self):
        self.db(names=('n',), rows=[('\u4e2d\u6587',)]).export_query_to_csv('q', 'in.csv')
        db = self.db(columns=[col('n', 'varchar')])
        db.load_csv_to_table('in.csv', 't', False)
        self.assertEqual(db.cur.calls[0][1], ['\u4e2d\u6587'])

    def test_failed_export_leaves_connection_usable(self):
        db = self.db(names=('n',), rows=[('\u4e2d',), ('b',)])
        with self.assertRaises(UnicodeEncodeError):
            db.export_query_to_csv('q', 'in.csv', encoding='ascii')
        self.assertEqual(len(db.query('q')), 2)

    def test_query_log_problems_do_not_fail_the_query(self):
        db = self.db(rows=[(1,)])
        db.enable_logging = True
        db.query("SELECT '\u4e2d'")
        with open('.querylog', encoding='utf-8') as f:
            self.assertIn('\u4e2d', f.read())
        os.remove('.querylog')
        os.mkdir('.querylog')
        with self.assertLogs(level='ERROR'):
            self.assertEqual(db.query('q'), [(1,)])

    def test_export_table_encoding(self):
        db = self.db(columns=[col('n', 'varchar')], names=('n',), rows=[('caf\u00e9',)])
        db.export_table_to_csv('in.csv', 't', encoding='utf-8-sig')
        with open('in.csv', 'rb') as f:
            self.assertTrue(f.read().startswith(b'\xef\xbb\xbfn'))

    def test_commit(self):
        db = self.db()
        db.commit()
        db.dbconn.commit.assert_not_called()
        db.dbconn.in_transaction = True
        db.commit()
        db.dbconn.commit.assert_called_once()
        mysql_db().commit()

    def test_queryone_without_rows(self):
        with self.assertRaisesRegex(Exception, 'returned no rows'):
            self.db().queryone('q')

    def test_export_quotes_only_where_needed_and_round_trips(self):
        db = self.db(names=('id', 'note'), rows=[(1, 'plain'), (2, 'a, "b"\nc'), (3, None)])
        db.export_query_to_csv('SELECT 1', 'in.csv')
        with open('in.csv', newline='') as f:
            text = f.read()
        self.assertTrue(text.startswith('id,note' + os.linesep + '1,plain' + os.linesep))
        db = self.db(columns=[col('id', 'int'), col('note', 'text')])
        db.load_csv_to_table('in.csv', 't', False)
        self.assertEqual(db.cur.calls[0][1], ['1', 'plain', '2', 'a, "b"\nc', '3', None])

    def test_export_to_str(self):
        db = self.db(names=('a', 'b'), rows=[(1, 2)])
        self.assertEqual(db.export_query_to_str('q', '\t'), 'a\tb\n1\t2\n')

    def test_queryone_leaves_connection_usable(self):
        db = self.db(rows=[(1,), (2,)])
        self.assertEqual(db.queryone('q'), 1)
        self.assertEqual(db.query('q'), [(1,), (2,)])


class TestConnect(Base):
    def test_blank_password_is_used_without_prompting(self):
        with patch.object(mysqldave.mysql.connector, 'connect') as connect:
            mysql_db().useConnectionDetails('root', '', 'localhost', '3306', 'shop')
        self.assertEqual(connect.call_args.kwargs['password'], '')

    def test_reconnecting_closes_the_earlier_connection(self):
        with patch.object(mysqldave.mysql.connector, 'connect', side_effect=lambda **kw: MagicMock()):
            db = mysql_db()
            db.connect()
            first = db.dbconn
            db.connect()
        first.close.assert_called_once()

    def test_unsaved_name_does_not_use_the_env_login(self):
        self.assertEqual(mysql_db().db_conn_dets.DB_USERNAME, 'u')
        self.assertEqual(mysql_db('').db_conn_dets.DB_USERNAME, 'u')
        db = mysql_db('tset')
        self.assertEqual((db.db_conn_dets.DB_USERNAME, db.db_conn_dets.DB_USERPWD, db.db_conn_dets.DB_NAME), ('', '', ''))
        with patch('builtins.input', side_effect=EOFError), patch('builtins.print') as out:
            with patch.object(mysqldave.mysql.connector, 'connect') as connect:
                self.assertRaises(EOFError, db.connect)
        connect.assert_not_called()
        self.assertIn('tset', out.call_args.args[0])

    def test_dbstr_with_numeric_port(self):
        db = mysql_db()
        db.db_conn_dets.DB_PORT = 3306
        self.assertIn('port=3306', db.dbstr())

    def test_saved_file_from_an_older_version(self):
        with open('.schemawiz_config2', 'w', encoding='cp1252') as f:
            f.write(mysqldave.garbledave().garbleit('default - u - caf\u00e9 - h - 3306 - d') + '\n')
        with patch.object(mysqldave.locale, 'getpreferredencoding', return_value='cp1252'):
            mysql_db('other').saveConnectionDefaults('u2', 'p2', 'h', '3306', 'd')
            self.assertEqual(mysql_db().db_conn_dets.DB_USERPWD, 'caf\u00e9')

    def test_password_containing_the_separator(self):
        mysql_db().saveConnectionDefaults('u', 'a - b\u00e9', 'h', '3306', 'd')
        dets = mysql_db().db_conn_dets
        self.assertEqual((dets.DB_USERPWD, dets.DB_HOST, dets.DB_NAME), ('a - b\u00e9', 'h', 'd'))

    def test_pick_a_saved_connection(self):
        mysql_db('one').saveConnectionDefaults('u1', 'a - b', 'h1', '3306', 'd1')
        mysql_db('two').saveConnectionDefaults('u2', 'p2', 'h2', '3306', 'd2')
        with patch('builtins.input', return_value='1'), patch('builtins.print') as out:
            db = mysql_db('SELECT')
        self.assertEqual((db.DSN, db.db_conn_dets.DB_USERNAME), ('two', 'u2'))
        self.assertEqual(out.call_args_list[0].args, (0, 'one', 'u1', 'h1'))
        with patch('builtins.print'):
            compile(db.usage(), 'usage', 'exec')

    def test_pick_with_nothing_saved(self):
        with self.assertRaises(ValueError):
            mysql_db('SELECT')

    def test_env_file_is_found_in_the_users_folder_when_installed_elsewhere(self):
        os.makedirs('site/mysqldave_package')
        os.makedirs('user')
        shutil.copy(mysqldave.__file__, 'site/mysqldave_package/mysqldave.py')
        open('site/mysqldave_package/__init__.py', 'w').close()
        with open('user/.env', 'w') as f:
            f.write('MYSQLDAVE_DB_USERNAME=from_file\n')
        with open('app.py', 'w') as f:
            f.write('from mysqldave_package.mysqldave import mysql_db\nprint(mysql_db().db_conn_dets.DB_USERNAME)')
        env = {k: v for k, v in os.environ.items() if not k.startswith('MYSQLDAVE_')}
        env['PYTHONPATH'] = os.path.abspath('site')
        out = subprocess.run([sys.executable, os.path.abspath('app.py')], cwd='user', env=env,
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(out.strip(), 'from_file')


if __name__ == '__main__':
    unittest.main()

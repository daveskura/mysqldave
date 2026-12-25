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
        self.calls = []
        self.pending = []

    def execute(self, sql, params=None):
        if self.pending:
            raise RuntimeError('Unread result found')
        if 'information_schema.tables' in sql:
            self.pending = [(1 if self.columns else 0,)]
        elif 'INFORMATION_SCHEMA.COLUMNS' in sql:
            self.lookup = params
            self.pending = list(self.columns)
        else:
            self.calls.append((sql, params))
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
        db.dbconn = MagicMock()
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
        self.assertEqual(db.cur.calls[0][0], 'TRUNCATE TABLE t')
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

    def test_bad_files_do_not_truncate(self):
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


class TestExportAndQuery(Base):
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

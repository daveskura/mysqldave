import os
import tempfile
import unittest
from unittest.mock import patch

from mysqldave_package.mysqldave import dbconnection_details
from garbledave_package.garbledave import garbledave


class TestDatabaseCredentials(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_dir = os.getcwd()
        os.chdir(self.temp_dir.name)

        self.env_patcher = patch.dict(os.environ, {
            'MYSQLDAVE_DB_USERNAME': 'env_user',
            'MYSQLDAVE_DB_PASSWORD': 'env_dummy_password',
            'MYSQLDAVE_DB_HOST': 'env_host',
            'MYSQLDAVE_DB_PORT': '3307',
            'MYSQLDAVE_DB_NAME': 'env_database'
        }, clear=True)
        self.env_patcher.start()

        self.dotenv_patcher = patch(
            'mysqldave_package.mysqldave.load_dotenv'
        )
        self.dotenv_patcher.start()

    def tearDown(self):
        self.dotenv_patcher.stop()
        self.env_patcher.stop()
        os.chdir(self.original_dir)
        self.temp_dir.cleanup()

    def test_environment_defaults_load(self):
        settings = dbconnection_details('default')

        self.assertEqual(settings.DB_USERNAME, 'env_user')
        self.assertEqual(settings.DB_HOST, 'env_host')
        self.assertEqual(settings.DB_PORT, '3307')
        self.assertEqual(settings.DB_NAME, 'env_database')
        self.assertFalse(settings.settings_loaded_from_file)

    def test_saved_profile_overrides_environment(self):
        profile = 'default - saved_user - saved_dummy_password - saved_host - 3308 - saved_database'

        with open('.schemawiz_config2', 'w', encoding='utf-8') as f:
            f.write(garbledave().garbleit(profile) + '\n')

        settings = dbconnection_details('default')

        self.assertEqual(settings.DB_USERNAME, 'saved_user')
        self.assertEqual(settings.DB_HOST, 'saved_host')
        self.assertEqual(settings.DB_PORT, '3308')
        self.assertEqual(settings.DB_NAME, 'saved_database')
        self.assertTrue(settings.settings_loaded_from_file)

    def test_saving_replaces_matching_profile_and_preserves_others(self):
        old_profile = 'default - old_user - old_dummy_password - old_host - 3306 - old_database'
        other_profile = 'reporting - report_user - report_dummy_password - report_host - 3306 - report_database'

        with open('.schemawiz_config2', 'w', encoding='utf-8') as f:
            f.write(garbledave().garbleit(old_profile) + '\n')
            f.write(garbledave().garbleit(other_profile) + '\n')

        settings = dbconnection_details('default')
        settings.saveConnectionDefaults(
            'new_user',
            'new_dummy_password',
            'new_host',
            '3309',
            'new_database'
        )

        with open('.schemawiz_config2', 'r', encoding='utf-8') as f:
            lines = f.read().splitlines()

        decoded_profiles = [
            garbledave().ungarbleit(line) for line in lines
        ]

        default_profiles = [
            profile for profile in decoded_profiles
            if profile.startswith('default - ')
        ]

        reporting_profiles = [
            profile for profile in decoded_profiles
            if profile.startswith('reporting - ')
        ]

        self.assertEqual(len(default_profiles), 1)
        self.assertIn('new_user', default_profiles[0])
        self.assertEqual(len(reporting_profiles), 1)
        self.assertIn('report_user', reporting_profiles[0])


if __name__ == '__main__':
    unittest.main()

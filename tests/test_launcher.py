import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import launch_local as launcher


class LauncherTests(unittest.TestCase):
    def test_data_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            self.assertEqual(launcher.default_data_dir({"LOCALAPPDATA":str(root)},"win32",root),root/"FormFieldCMS")
            self.assertEqual(launcher.default_data_dir({},"darwin",root),root/"Library"/"Application Support"/"FormFieldCMS")
            self.assertEqual(launcher.default_data_dir({"XDG_DATA_HOME":"relative"},"linux",root),root/".local"/"share"/"form-field-cms")

    def test_existing_database_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            legacy=root/"legacy.sqlite3"
            user_data=root/"data"
            with patch.object(launcher,"default_data_dir",return_value=user_data):
                self.assertEqual(launcher.choose_database(env={},legacy=legacy),user_data/"cms.sqlite3")
                legacy.write_bytes(b"original")
                self.assertEqual(launcher.choose_database(env={},legacy=legacy),legacy)
                user_data.mkdir()
                (user_data/"cms.sqlite3").write_bytes(b"other")
                with self.assertRaisesRegex(ValueError,"Both"):
                    launcher.choose_database(env={},legacy=legacy)
                self.assertEqual(launcher.choose_database(legacy,{},legacy),legacy)
                self.assertEqual(legacy.read_bytes(),b"original")

    def test_ephemeral_token_and_explicit_token(self):
        a=launcher.server_environment(Path("data.sqlite3"),{})
        b=launcher.server_environment(Path("data.sqlite3"),{})
        self.assertNotEqual(a["CMS_ADMIN_TOKEN"],b["CMS_ADMIN_TOKEN"])
        self.assertGreaterEqual(len(a["CMS_ADMIN_TOKEN"]),32)
        self.assertEqual(launcher.server_environment(Path("data.sqlite3"),{"CMS_ADMIN_TOKEN":"x"*40})["CMS_ADMIN_TOKEN"],"x"*40)
        with self.assertRaises(ValueError):
            launcher.server_environment(Path("data.sqlite3"),{"CMS_ADMIN_TOKEN":"bad"})

    def test_environment_install_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)
            python=launcher.environment_python(directory)
            python.parent.mkdir(parents=True)
            python.touch()
            with patch.object(launcher,"run") as run:
                self.assertEqual(launcher.prepare_environment(directory),python)
                self.assertEqual(run.call_count,3)
                run.reset_mock()
                launcher.prepare_environment(directory)
                self.assertEqual(run.call_count,1)
                run.reset_mock()
                launcher.prepare_environment(directory,reinstall=True)
                self.assertEqual(run.call_count,3)

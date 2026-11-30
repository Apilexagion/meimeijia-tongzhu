import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from sqlalchemy import text
from sqlalchemy.engine import URL, make_url

from app.config import BACKEND_DIRECTORY, DEFAULT_DATABASE_PATH, create_database_engine, get_database_url


class DatabaseConfigTest(unittest.TestCase):
    def test_default_and_relative_sqlite_paths_do_not_follow_working_directory(self):
        original = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                for working_directory in (BACKEND_DIRECTORY, BACKEND_DIRECTORY.parent, Path(directory)):
                    os.chdir(working_directory)
                    with patch.dict(os.environ, {'TONGZHU_DATABASE_URL': ''}):
                        self.assertEqual(Path(get_database_url().database), DEFAULT_DATABASE_PATH)
                    relative = get_database_url('sqlite:///./data/tongzhu-dev.sqlite?timeout=5')
                    self.assertEqual(Path(relative.database), DEFAULT_DATABASE_PATH)
                    self.assertEqual(relative.query['timeout'], '5')
            finally:
                os.chdir(original)

    def test_explicit_url_takes_precedence_over_environment(self):
        with patch.dict(os.environ, {'TONGZHU_DATABASE_URL': 'sqlite:///environment.sqlite'}):
            self.assertEqual(get_database_url('sqlite:///:memory:').database, ':memory:')
            self.assertEqual(Path(get_database_url().database), BACKEND_DIRECTORY / 'environment.sqlite')

    def test_absolute_sqlite_file_and_memory_engine(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory).resolve() / 'nested' / 'roundtrip.sqlite'
            url = URL.create('sqlite', database=database.as_posix())
            engine = create_database_engine(url)
            try:
                with engine.begin() as connection:
                    connection.execute(text('CREATE TABLE probe (value INTEGER)'))
                    connection.execute(text('INSERT INTO probe VALUES (7)'))
                self.assertTrue(database.is_file())
                self.assertEqual(Path(engine.url.database), database)
            finally:
                engine.dispose()
            engine = create_database_engine('sqlite:///:memory:')
            try:
                with engine.begin() as connection:
                    self.assertEqual(connection.scalar(text('SELECT 1')), 1)
            finally:
                engine.dispose()

    def test_other_dialects_and_explicit_sqlite_uris_are_not_rewritten(self):
        for value in ('postgresql://example:fixture@localhost/tongzhu',
                      'sqlite:///file:fixture?mode=memory&cache=shared&uri=true'):
            self.assertEqual(get_database_url(value), make_url(value))

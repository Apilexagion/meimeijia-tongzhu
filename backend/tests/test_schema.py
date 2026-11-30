import tempfile
import unittest
from pathlib import Path

from sqlalchemy import Column, Integer, MetaData, Table, create_engine, inspect
from app.schema import initialize_schema


class SchemaGuardTest(unittest.TestCase):
    def test_old_database_is_not_implicitly_upgraded(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'legacy.sqlite'
            engine = create_engine('sqlite:///' + target.as_posix())
            legacy = MetaData()
            Table('legacy', legacy, Column('id', Integer, primary_key=True))
            legacy.create_all(engine)
            engine.dispose()
            before = target.read_bytes()
            current = MetaData()
            Table('legacy', current, Column('id', Integer, primary_key=True))
            Table('new_feature', current, Column('id', Integer, primary_key=True))
            with self.assertRaisesRegex(RuntimeError, 'maintenance.py migrate'):
                initialize_schema(engine, current)
            self.assertEqual(before, target.read_bytes())
            self.assertEqual(inspect(engine).get_table_names(), ['legacy'])
            engine.dispose()

    def test_empty_database_initializes_and_current_schema_reopens(self):
        engine = create_engine('sqlite:///:memory:')
        self.addCleanup(engine.dispose)
        metadata = MetaData()
        Table('feature', metadata, Column('id', Integer, primary_key=True))
        initialize_schema(engine, metadata)
        initialize_schema(engine, metadata)
        self.assertEqual(inspect(engine).get_table_names(), ['feature'])

    def test_existing_table_missing_column_is_rejected_without_write(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'missing-column.sqlite'
            engine = create_engine('sqlite:///' + target.as_posix())
            old = MetaData()
            Table('feature', old, Column('id', Integer, primary_key=True))
            old.create_all(engine)
            engine.dispose()
            before = target.read_bytes()
            current = MetaData()
            Table('feature', current, Column('id', Integer, primary_key=True), Column('revision', Integer))
            with self.assertRaisesRegex(RuntimeError, 'maintenance.py migrate'):
                initialize_schema(engine, current)
            self.assertEqual(before, target.read_bytes())

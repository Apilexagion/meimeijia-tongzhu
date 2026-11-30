"""Refuse implicit upgrades of a populated database; migrate to a new copy first."""
from sqlalchemy import inspect


def initialize_schema(engine, metadata):
    inspector = inspect(engine)
    existing = set(inspector.get_table_names())
    required = set(metadata.tables)
    missing_columns = any(
        {column.name for column in table.columns}
        - {column['name'] for column in inspector.get_columns(name)}
        for name, table in metadata.tables.items() if name in existing
    )
    if existing and (required - existing or missing_columns):
        engine.dispose()
        raise RuntimeError(
            '数据库结构需要升级。请先使用 backend/maintenance.py migrate '
            '将源库复制升级到新文件，再设置 TONGZHU_DATABASE_URL 指向该副本；原库不会自动修改。'
        )
    metadata.create_all(engine)

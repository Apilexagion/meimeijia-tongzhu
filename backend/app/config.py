"""Shared database configuration for the API and administrator CLI."""

import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.pool import StaticPool

BACKEND_DIRECTORY = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE_PATH = BACKEND_DIRECTORY / 'data' / 'tongzhu-dev.sqlite'


def get_database_url(database_url: str | URL | None = None) -> URL:
    value = database_url or os.getenv('TONGZHU_DATABASE_URL')
    url = make_url(value) if value else URL.create(
        'sqlite', database=DEFAULT_DATABASE_PATH.as_posix()
    )
    if (url.get_backend_name() == 'sqlite'
            and url.database not in (None, '', ':memory:')
            and url.query.get('uri') != 'true'):
        target = Path(url.database)
        if not target.is_absolute():
            target = BACKEND_DIRECTORY / target
        url = url.set(database=target.resolve().as_posix())
    return url


def create_database_engine(database_url: str | URL | None = None):
    url = get_database_url(database_url)
    options = {}
    if url.get_backend_name() == 'sqlite':
        options['connect_args'] = {'check_same_thread': False}
        if url.database in (None, '', ':memory:'):
            options['poolclass'] = StaticPool
        elif url.query.get('uri') != 'true':
            Path(url.database).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(url, **options)

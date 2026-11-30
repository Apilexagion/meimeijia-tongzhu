"""Disposable single-process QA server; every database connection is in memory."""

import argparse
import json
import os
from pathlib import Path
import socket
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=0)
    options = parser.parse_args()
    workspace = Path(__file__).resolve().parents[2]
    backend = workspace / 'backend'
    # Set this BEFORE importing app.main, which creates its default module app.
    os.environ['TONGZHU_DATABASE_URL'] = 'sqlite:///:memory:'
    os.environ['TONGZHU_COOKIE_SECURE'] = 'false'
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(backend))
    from app.main import User, app as module_app, create_app, hash_password
    from sqlalchemy.pool import StaticPool
    import uvicorn

    module_app.state.engine.dispose()
    application = create_app('sqlite:///:memory:', cookie_secure=False)
    assert isinstance(application.state.engine.pool, StaticPool)
    assert application.state.engine.url.database == ':memory:'
    with application.state.session_factory() as session:
        session.add(User(
            username='qa_admin',
            password_hash=hash_password('Tongzhu-QA-Admin-2026'),
            role='admin',
        ))
        session.commit()

    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(('127.0.0.1', options.port))
    listener.listen(128)
    port = listener.getsockname()[1]
    print(json.dumps({
        'url': f'http://127.0.0.1:{port}',
        'pid': os.getpid(),
        'database': 'sqlite:///:memory:',
        'pool': 'StaticPool',
        'seededUsers': ['qa_admin'],
        'workers': 1,
    }), flush=True)
    try:
        config = uvicorn.Config(application, host='127.0.0.1', port=port,
                                workers=1, log_level='info', access_log=False)
        uvicorn.Server(config).run(sockets=[listener])
    finally:
        listener.close()
        application.state.engine.dispose()


if __name__ == '__main__':
    main()

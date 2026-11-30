"""Single development entry point; no application imports before test isolation."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

BACKEND_DIRECTORY = Path(__file__).resolve().parent
VENV_DIRECTORY = BACKEND_DIRECTORY / '.venv'
VENV_PYTHON = VENV_DIRECTORY / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def main():
    parser = argparse.ArgumentParser(description='Tongzhu local development')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('setup', help='Create .venv and install locked dependencies')
    commands.add_parser('test', help='Run tests with an in-memory database')
    serve = commands.add_parser('serve', help='Start the local HTTP API')
    serve.add_argument('--port', type=int, default=8000)
    admin = commands.add_parser('create-admin', help='Create an administrator interactively')
    admin.add_argument('username')
    args = parser.parse_args()
    environment = os.environ.copy()
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    if args.command == 'setup':
        if sys.version_info < (3, 11):
            parser.error('Python 3.11 or newer is required')
        if not VENV_PYTHON.exists():
            result = subprocess.run([sys.executable, '-B', '-m', 'venv', str(VENV_DIRECTORY)], env=environment)
            if result.returncode:
                return result.returncode
        command = [str(VENV_PYTHON), '-B', '-m', 'pip', 'install', '-r',
                   str(BACKEND_DIRECTORY / 'requirements.lock.txt')]
    else:
        if not VENV_PYTHON.exists():
            parser.error('Run setup first: python -B backend/dev.py setup')
        if args.command == 'test':
            environment['TONGZHU_DATABASE_URL'] = 'sqlite:///:memory:'
            environment['TONGZHU_COOKIE_SECURE'] = 'false'
            command = [str(VENV_PYTHON), '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v']
        elif args.command == 'serve':
            environment.setdefault('TONGZHU_COOKIE_SECURE', 'false')
            command = [str(VENV_PYTHON), '-B', '-m', 'uvicorn', 'app.main:app',
                       '--host', '127.0.0.1', '--port', str(args.port), '--reload']
        else:
            command = [str(VENV_PYTHON), '-B', '-m', 'app.cli', 'create-admin', args.username]
    return subprocess.run(command, cwd=BACKEND_DIRECTORY, env=environment).returncode


if __name__ == '__main__':
    raise SystemExit(main())

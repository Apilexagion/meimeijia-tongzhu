"""Explicit SQLite copy/backup/restore/migrate. Never upgrades a source in place."""
from __future__ import annotations
import argparse
import hashlib
import importlib
import json
import os
import sys
from pathlib import Path
import sqlite3
from contextlib import contextmanager, closing
from datetime import datetime, timezone

SCHEMA_VERSION=2
def sha256(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda:handle.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()
@contextmanager
def read_only(path):
    source=Path(path).resolve(strict=True)
    if not source.is_file():raise ValueError('源必须是现有 SQLite 文件')
    connection=sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)
    connection.execute('PRAGMA query_only=ON')
    try:yield connection
    finally:connection.close()
def inspect_database(path,require_current=False):
    with read_only(path) as db:
        integrity=[row[0] for row in db.execute('PRAGMA integrity_check')]
        if integrity!=['ok']:raise ValueError('SQLite integrity_check 未通过')
        violations=db.execute('PRAGMA foreign_key_check').fetchall()
        if violations:raise ValueError('SQLite foreign_key_check 未通过')
        schema=db.execute("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name").fetchall()
        tables={row[1] for row in schema if row[0]=='table'}
        if not tables:raise ValueError('源文件不含业务表')
        columns={name:{item[1] for item in db.execute('PRAGMA table_info("'+name.replace('"','""')+'")')} for name in tables}
        version=db.execute('PRAGMA user_version').fetchone()[0]
    if require_current:
        metadata=load_metadata()
        missing=[name for name,table in metadata.tables.items() if name not in columns or {column.name for column in table.columns}-columns[name]]
        if missing:raise ValueError('缺少当前结构表或列：'+','.join(sorted(missing)))
    return {'integrity':'ok','foreignKeys':'ok','tables':sorted(tables),'userVersion':version,'schemaSha256':hashlib.sha256(json.dumps(schema,ensure_ascii=False).encode()).hexdigest()}
def load_metadata():
    # Import model-only modules, never app.main (which constructs a default app).
    for module in ['app.models','app.lifecycle','app.knowledge_extra','app.operations']:
        importlib.import_module(module)
    from app.models import Base
    return Base.metadata
def verify(source,manifest=None,require_current=False):
    source=Path(source).resolve(strict=True)
    result=inspect_database(source,require_current)
    result.update({'path':str(source),'sha256':sha256(source)})
    if manifest:
        saved=json.loads(Path(manifest).read_text(encoding='utf-8'))
        if saved.get('sha256')!=result['sha256'] or saved.get('schemaSha256')!=result['schemaSha256']:raise ValueError('清单 hash 或结构指纹不匹配')
        result['manifestVerified']=True
    return result
def copy_database(source,target,operation='backup',manifest=None):
    source=Path(source).resolve(strict=True);target=Path(target).resolve()
    sidecar=Path(str(target)+'.manifest.json')
    if source==target:raise ValueError('目标必须与源不同')
    if target.exists() or sidecar.exists():raise FileExistsError('目标或其清单已存在；不会覆盖')
    source_info=verify(source,manifest)
    if operation=='restore' and not manifest:raise ValueError('恢复必须指定备份清单 --manifest')
    target.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.close(fd)
    sidecar_created=False
    try:
        # The SQLite backup API takes a consistent snapshot, including live WAL.
        with read_only(source) as src,closing(sqlite3.connect(target)) as dst:src.backup(dst)
        if operation=='migrate':
            from sqlalchemy import create_engine
            engine=create_engine('sqlite:///'+target.as_posix())
            try:load_metadata().create_all(engine)
            finally:engine.dispose()
            with closing(sqlite3.connect(target)) as db:db.execute('PRAGMA user_version=2');db.commit()
        result=verify(target,require_current=operation=='migrate')
        result.update({'operation':operation,'source':str(source),'sourceSha256':source_info['sha256'],'createdAt':datetime.now(timezone.utc).isoformat(),'schemaVersion':SCHEMA_VERSION if operation=='migrate' else result['userVersion']})
        with sidecar.open('x',encoding='utf-8') as handle:
            sidecar_created=True;json.dump(result,handle,ensure_ascii=False,indent=2)
        return {**result,'manifest':str(sidecar)}
    except Exception:
        # Only outputs created exclusively by this invocation may be removed.
        target.unlink(missing_ok=True)
        if sidecar_created:sidecar.unlink(missing_ok=True)
        raise
def main(argv=None):
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):stream.reconfigure(encoding='utf-8')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['backup','verify','restore','migrate'])
    parser.add_argument('--source',required=True,type=Path)
    parser.add_argument('--target',type=Path)
    parser.add_argument('--manifest',type=Path)
    parser.add_argument('--require-current',action='store_true')
    args=parser.parse_args(argv)
    try:
        if args.command=='verify':result=verify(args.source,args.manifest,args.require_current)
        else:
            if args.target is None:parser.error('复制操作需要 --target 新文件')
            result=copy_database(args.source,args.target,args.command,args.manifest)
        print(json.dumps(result,ensure_ascii=False));return 0
    except (OSError,ValueError,sqlite3.Error,ImportError) as exc:
        parser.exit(1,'维护失败：'+str(exc)+'\n')
if __name__=='__main__':raise SystemExit(main())

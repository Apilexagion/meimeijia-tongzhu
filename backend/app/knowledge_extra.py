"""Knowledge resources added without altering the prototype's existing tables."""
from __future__ import annotations

import difflib
import hashlib
from datetime import date, datetime
from urllib.parse import quote

from fastapi import Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, LargeBinary, String, Text, select, update
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.models import Assignment, Base, Doc, Employee, Space, User, Version

API = '/api/v1'
MAX_ATTACHMENT = 10 * 1024 * 1024


class Folder(Base):
    __tablename__ = 'knowledge_folders'
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    space_id: Mapped[str] = mapped_column(ForeignKey('spaces.id'), index=True)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey('knowledge_folders.id'), nullable=True)
    name: Mapped[str] = mapped_column(String(100))


class Metadata(Base):
    __tablename__ = 'knowledge_metadata'
    document_id: Mapped[str] = mapped_column(ForeignKey('documents.id'), primary_key=True)
    folder_id: Mapped[str | None] = mapped_column(ForeignKey('knowledge_folders.id'), nullable=True)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    review_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class PublishedMetadata(Base):
    __tablename__ = 'knowledge_version_metadata'
    version_id: Mapped[str] = mapped_column(ForeignKey('versions.id'), primary_key=True)
    folder_id: Mapped[str | None] = mapped_column(ForeignKey('knowledge_folders.id'), nullable=True)
    tags: Mapped[list] = mapped_column(JSON, default=list)


class Favorite(Base):
    __tablename__ = 'knowledge_favorites'
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey('documents.id'), primary_key=True)


class Attachment(Base):
    __tablename__ = 'knowledge_attachments'
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey('documents.id'), index=True)
    filename: Mapped[str] = mapped_column(String(180))
    media_type: Mapped[str] = mapped_column(String(80))
    digest: Mapped[str] = mapped_column(String(64))
    content: Mapped[bytes] = mapped_column(LargeBinary)
    size: Mapped[int] = mapped_column(Integer)
    removed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime)


class VersionAttachment(Base):
    __tablename__ = 'knowledge_version_attachments'
    version_id: Mapped[str] = mapped_column(ForeignKey('versions.id'), primary_key=True)
    attachment_id: Mapped[str] = mapped_column(ForeignKey('knowledge_attachments.id'), primary_key=True)


class ReviewEvent(Base):
    __tablename__ = 'knowledge_review_events'
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey('documents.id'), index=True)
    actor_id: Mapped[str] = mapped_column(ForeignKey('users.id'))
    action: Mapped[str] = mapped_column(String(30))
    comment: Mapped[str] = mapped_column(Text, default='')
    revision: Mapped[int] = mapped_column(Integer)
    at: Mapped[datetime] = mapped_column(DateTime)


class Input(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra='forbid')


class FolderInput(Input):
    name: str = Field(min_length=1, max_length=100)
    parent_id: str | None = Field(None, alias='parentId')


class MetadataInput(Input):
    folder_id: str | None = Field(None, alias='folderId')
    tags: list[str] = Field(default_factory=list, max_length=20)
    review_due: date | None = Field(None, alias='reviewDue')
    expected_revision: int | None = Field(None, alias='expectedRevision', ge=1)


class CommentInput(Input):
    comment: str = Field(min_length=1, max_length=2000)


class ArchiveInput(CommentInput):
    archived: bool = True


class ReviewInput(Input):
    comment: str = Field(default='', max_length=2000)
    review_due: date | None = Field(None, alias='reviewDue')


class RollbackInput(CommentInput):
    version: int = Field(ge=1)
    expected_revision: int | None = Field(None, alias='expectedRevision', ge=1)


def _meta(db, document):
    return db.get(Metadata, document.id)


def _ensure_meta(db, document):
    result = _meta(db, document)
    if not result:
        result = Metadata(document_id=document.id, tags=[], archived=False)
        db.add(result)
        db.flush()
    return result


def document_allowed(db, document, user, employee, space):
    visible = user.active and (not employee or employee.status == 'active') and user.role in set(space.read_roles + space.editor_roles + space.reviewer_roles) and (not space.department_ids or user.role == 'admin' or bool(employee and employee.department_id in space.department_ids))
    metadata = _meta(db, document)
    return visible and (not metadata or not metadata.archived or user.role in set(space.editor_roles + space.reviewer_roles))


def ensure_writable(db, document):
    metadata = _meta(db, document)
    if metadata and metadata.archived:
        raise HTTPException(409, '文档已归档，请先恢复后再修改')


def is_archived(db, document):
    metadata = _meta(db, document)
    return bool(metadata and metadata.archived)


def _metadata_json(db, document, version=None):
    metadata = _meta(db, document)
    published = db.get(PublishedMetadata, version.id) if version else None
    source = published if version else metadata
    return {'folderId': source.folder_id if source else None, 'tags': source.tags if source else [], 'archived': bool(metadata and metadata.archived), 'reviewDue': metadata.review_due.isoformat() if metadata and metadata.review_due else None, 'reviewedAt': metadata.reviewed_at.isoformat() + 'Z' if metadata and metadata.reviewed_at else None, 'reviewOverdue': bool(metadata and metadata.review_due and metadata.review_due <= date.today())}


def enrich_document(db, document, result):
    if result is None:
        return None
    version = None
    if result.get('contentVersion') is not None:
        version = db.scalar(select(Version).where(Version.document_id == document.id, Version.number == result['contentVersion']))
    result.update(_metadata_json(db, document, version))
    result.update({'revision': document.revision, 'publishedRevision': document.published_revision})
    return result


def publish_snapshot(db, document, version):
    metadata = _meta(db, document)
    db.add(PublishedMetadata(version_id=version.id, folder_id=metadata.folder_id if metadata else None, tags=list(metadata.tags) if metadata else []))
    for attachment in db.scalars(select(Attachment).where(Attachment.document_id == document.id, Attachment.removed.is_(False))).all():
        db.add(VersionAttachment(version_id=version.id, attachment_id=attachment.id))


def _attachment_json(attachment):
    return {'id': attachment.id, 'filename': attachment.filename, 'mediaType': attachment.media_type, 'size': attachment.size, 'sha256': attachment.digest, 'createdAt': attachment.created_at.isoformat() + 'Z'}


def _detect_format(filename, content):
    if not filename.strip() or len(filename) > 180 or any(c in filename for c in '/\\:\x00\r\n') or filename in {'.', '..'}:
        raise HTTPException(422, '附件名称无效')
    extension = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    valid = False
    media = ''
    if extension == 'pdf':
        valid = content.startswith(b'%PDF-') and b'%%EOF' in content[-1024:]
        media = 'application/pdf'
    elif extension == 'png':
        valid = content.startswith(b'\x89PNG\r\n\x1a\n') and len(content) >= 45 and content[12:16] == b'IHDR' and content[-8:-4] == b'IEND'
        media = 'image/png'
    elif extension in {'jpg', 'jpeg'}:
        valid = len(content) >= 4 and content.startswith(b'\xff\xd8\xff') and content.endswith(b'\xff\xd9')
        media = 'image/jpeg'
    elif extension == 'txt':
        try:
            text = content.decode('utf-8-sig')
            valid = bool(text.strip()) and not any(ord(c) < 32 and c not in '\n\r\t\f' for c in text)
        except UnicodeDecodeError:
            valid = False
        media = 'text/plain; charset=utf-8'
    if not valid:
        raise HTTPException(422, '仅接受真实格式匹配的 PDF、PNG、JPEG 或 UTF-8 TXT 附件')
    return media


def register(app, ctx):
    if not isinstance(ctx, dict):
        ctx = vars(ctx)
    dbdep, current = ctx['dbdep'], ctx['current']
    employee_of, audit, can_read = ctx['employee_of'], ctx['audit'], ctx['can_read']
    now, uid = ctx['now'], ctx['uid']

    def document(db, document_id, actor, mode='read'):
        doc = db.get(Doc, document_id)
        space = db.get(Space, doc.space_id) if doc else None
        employee = employee_of(db, actor)
        if not doc or not space or not document_allowed(db, doc, actor, employee, space):
            raise HTTPException(404, '文档不存在或无权访问')
        if mode != 'read':
            roles = space.editor_roles if mode == 'edit' else space.reviewer_roles
            if actor.role not in roles:
                raise HTTPException(403, '需要空间编辑权限' if mode == 'edit' else '需要空间审核权限')
            ensure_writable(db, doc)
        return doc, space

    def space_for(db, space_id, actor, write=False):
        space = db.get(Space, space_id)
        if not space or not can_read(actor, employee_of(db, actor), space):
            raise HTTPException(404, '空间不存在或无权访问')
        if write and actor.role not in space.editor_roles:
            raise HTTPException(403, '需要空间编辑权限')
        return space

    def version_for(db, doc, number):
        version = db.scalar(select(Version).where(Version.document_id == doc.id, Version.number == number))
        if not version:
            raise HTTPException(404, '已发布版本不存在')
        return version

    def mark_draft(db, doc, expected=None):
        query = update(Doc).where(Doc.id == doc.id)
        if expected is not None:
            query = query.where(Doc.revision == expected)
        changed = db.execute(query.values(status='draft', revision=Doc.revision + 1).execution_options(synchronize_session=False))
        if changed.rowcount != 1:
            db.rollback()
            raise HTTPException(409, '文档已被其他人修改，请刷新后重试')
        db.expire(doc, ['revision', 'status'])

    def event(db, doc, actor, action, comment):
        db.add(ReviewEvent(id=uid(), document_id=doc.id, actor_id=actor.id, action=action, comment=comment, revision=doc.revision, at=now()))
        audit(db, actor, 'document.' + action, 'document', doc.id, {'comment': comment, 'revision': doc.revision})

    def folder_parent(db, space_id, parent_id):
        if parent_id:
            parent = db.get(Folder, parent_id)
            if not parent or parent.space_id != space_id:
                raise HTTPException(422, '上级目录不属于该空间')

    @app.get(API + '/knowledge/spaces/{space_id}/folders')
    def folders(space_id: str, actor: User = Depends(current), db: Session = Depends(dbdep)):
        space_for(db, space_id, actor)
        return {'items': [{'id': item.id, 'spaceId': item.space_id, 'parentId': item.parent_id, 'name': item.name} for item in db.scalars(select(Folder).where(Folder.space_id == space_id).order_by(Folder.name)).all()]}

    @app.post(API + '/knowledge/spaces/{space_id}/folders', status_code=201)
    def create_folder(space_id: str, data: FolderInput, actor: User = Depends(current), db: Session = Depends(dbdep)):
        space_for(db, space_id, actor, True)
        folder_parent(db, space_id, data.parent_id)
        name = data.name.strip()
        if not name:
            raise HTTPException(422, '目录名称不能为空')
        if db.scalar(select(Folder).where(Folder.space_id == space_id, Folder.parent_id == data.parent_id, Folder.name == name)):
            raise HTTPException(409, '同级目录名称已存在')
        item = Folder(id=uid(), space_id=space_id, parent_id=data.parent_id, name=name)
        db.add(item)
        audit(db, actor, 'folder.created', 'folder', item.id)
        db.commit()
        return {'id': item.id, 'spaceId': item.space_id, 'parentId': item.parent_id, 'name': item.name}

    @app.patch(API + '/knowledge/folders/{folder_id}')
    def change_folder(folder_id: str, data: FolderInput, actor: User = Depends(current), db: Session = Depends(dbdep)):
        item = db.get(Folder, folder_id)
        if not item:
            raise HTTPException(404, '目录不存在')
        space_for(db, item.space_id, actor, True)
        folder_parent(db, item.space_id, data.parent_id)
        cursor = data.parent_id
        visited = set()
        while cursor:
            if cursor == item.id or cursor in visited:
                raise HTTPException(422, '目录不能形成循环')
            visited.add(cursor)
            cursor = db.get(Folder, cursor).parent_id
        name = data.name.strip()
        if not name:
            raise HTTPException(422, '目录名称不能为空')
        duplicate = db.scalar(select(Folder).where(Folder.space_id == item.space_id, Folder.parent_id == data.parent_id, Folder.name == name, Folder.id != item.id))
        if duplicate:
            raise HTTPException(409, '同级目录名称已存在')
        item.name, item.parent_id = name, data.parent_id
        audit(db, actor, 'folder.changed', 'folder', item.id)
        db.commit()
        return {'id': item.id, 'parentId': item.parent_id, 'name': item.name}

    @app.delete(API + '/knowledge/folders/{folder_id}', status_code=204)
    def delete_folder(folder_id: str, actor: User = Depends(current), db: Session = Depends(dbdep)):
        item = db.get(Folder, folder_id)
        if not item:
            raise HTTPException(404, '目录不存在')
        space_for(db, item.space_id, actor, True)
        if db.scalar(select(Folder).where(Folder.parent_id == item.id)) or db.scalar(select(Metadata).where(Metadata.folder_id == item.id)) or db.scalar(select(PublishedMetadata).where(PublishedMetadata.folder_id == item.id)):
            raise HTTPException(409, '目录仍有子目录、文档或历史版本引用，不能删除')
        audit(db, actor, 'folder.deleted', 'folder', item.id)
        db.delete(item)
        db.commit()
        return Response(status_code=204)

    @app.get(API + '/knowledge/documents/{document_id}/metadata')
    def get_metadata(document_id: str, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, space = document(db, document_id, actor)
        manage = actor.role in set(space.editor_roles + space.reviewer_roles)
        version = None if manage else version_for(db, doc, doc.version)
        events = db.scalars(select(ReviewEvent).where(ReviewEvent.document_id == doc.id).order_by(ReviewEvent.at.desc())).all() if manage else []
        return {**_metadata_json(db, doc, version), 'favorite': db.get(Favorite, (actor.id, doc.id)) is not None, 'canManage': manage, 'canReview': actor.role in space.reviewer_roles, 'events': [{'id': item.id, 'action': item.action, 'comment': item.comment, 'revision': item.revision, 'actorName': db.get(User, item.actor_id).username, 'at': item.at.isoformat() + 'Z'} for item in events]}

    @app.patch(API + '/knowledge/documents/{document_id}/metadata')
    def change_metadata(document_id: str, data: MetadataInput, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, space = document(db, document_id, actor, 'edit')
        folder_parent(db, space.id, data.folder_id)
        tags = list(dict.fromkeys(tag.strip() for tag in data.tags if tag.strip()))
        if any(len(tag) > 40 for tag in tags):
            raise HTTPException(422, '每个标签最多 40 个字符')
        metadata = _ensure_meta(db, doc)
        if (metadata.folder_id, metadata.tags, metadata.review_due) != (data.folder_id, tags, data.review_due):
            metadata.folder_id, metadata.tags, metadata.review_due = data.folder_id, tags, data.review_due
            mark_draft(db, doc, data.expected_revision)
            audit(db, actor, 'document.metadata_changed', 'document', doc.id)
        db.commit()
        return {**_metadata_json(db, doc), 'revision': doc.revision, 'status': doc.status}

    @app.get(API + '/knowledge/search')
    def search(q: str = '', spaceId: str | None = None, folderId: str | None = None, tag: str | None = None, favorites: bool = False, reviewDue: bool = False, actor: User = Depends(current), db: Session = Depends(dbdep)):
        if len(q) > 200:
            raise HTTPException(422, '关键词最多 200 个字符')
        employee = employee_of(db, actor)
        query = select(Doc).where(Doc.version > 0)
        if spaceId:
            query = query.where(Doc.space_id == spaceId)
        items = []
        for doc in db.scalars(query).all():
            space = db.get(Space, doc.space_id)
            metadata = _meta(db, doc)
            if not can_read(actor, employee, space) or metadata and metadata.archived:
                continue
            version = version_for(db, doc, doc.version)
            meta = _metadata_json(db, doc, version)
            favorite = db.get(Favorite, (actor.id, doc.id)) is not None
            text = version.title + '\n' + version.markdown
            if q.casefold() not in text.casefold() or folderId and meta['folderId'] != folderId or tag and tag.casefold() not in [value.casefold() for value in meta['tags']] or favorites and not favorite or reviewDue and not meta['reviewOverdue']:
                continue
            index = version.markdown.casefold().find(q.casefold()) if q else 0
            snippet = version.markdown[max(0, index - 40):max(0, index - 40) + 180]
            items.append({'id': doc.id, 'spaceId': space.id, 'spaceName': space.name, 'title': version.title, 'version': version.number, 'snippet': snippet, 'favorite': favorite, **meta})
        items.sort(key=lambda item: (item['title'].casefold(), item['id']))
        return {'items': items[:200], 'total': len(items), 'limit': 200}

    @app.post(API + '/knowledge/documents/{document_id}/favorite')
    def favorite(document_id: str, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, _ = document(db, document_id, actor)
        version_for(db, doc, doc.version)
        if not db.get(Favorite, (actor.id, doc.id)):
            db.add(Favorite(user_id=actor.id, document_id=doc.id))
        db.commit()
        return {'favorite': True}

    @app.delete(API + '/knowledge/documents/{document_id}/favorite', status_code=204)
    def unfavorite(document_id: str, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, _ = document(db, document_id, actor)
        item = db.get(Favorite, (actor.id, doc.id))
        if item:
            db.delete(item)
            db.commit()
        return Response(status_code=204)

    @app.post(API + '/knowledge/documents/{document_id}/attachments', status_code=201)
    async def upload_attachment(document_id: str, filename: str, request: Request, expectedRevision: int | None = None, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, _ = document(db, document_id, actor, 'edit')
        length = request.headers.get('content-length')
        if length and (not length.isdigit() or int(length) > MAX_ATTACHMENT):
            raise HTTPException(413, '附件不能超过 10 MB')
        content = bytearray()
        async for chunk in request.stream():
            if len(content) + len(chunk) > MAX_ATTACHMENT:
                raise HTTPException(413, '附件不能超过 10 MB')
            content.extend(chunk)
        if not content:
            raise HTTPException(422, '附件内容不能为空')
        body = bytes(content)
        media = _detect_format(filename, body)
        item = Attachment(id=uid(), document_id=doc.id, filename=filename, media_type=media, digest=hashlib.sha256(body).hexdigest(), content=body, size=len(body), removed=False, created_by=actor.id, created_at=now())
        db.add(item)
        mark_draft(db, doc, expectedRevision)
        audit(db, actor, 'attachment.uploaded', 'attachment', item.id, {'documentId': doc.id, 'filename': filename, 'sha256': item.digest})
        db.commit()
        return _attachment_json(item)

    @app.get(API + '/knowledge/documents/{document_id}/attachments')
    def attachments(document_id: str, version: int | None = None, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, space = document(db, document_id, actor)
        manage = actor.role in set(space.editor_roles + space.reviewer_roles)
        query = select(Attachment).where(Attachment.document_id == doc.id)
        if version is not None or not manage:
            published = version_for(db, doc, version if version is not None else doc.version)
            query = query.join(VersionAttachment, VersionAttachment.attachment_id == Attachment.id).where(VersionAttachment.version_id == published.id)
        else:
            query = query.where(Attachment.removed.is_(False))
        return {'items': [_attachment_json(item) for item in db.scalars(query.order_by(Attachment.created_at)).all()], 'version': version if version is not None else None if manage else doc.version}

    @app.get(API + '/knowledge/attachments/{attachment_id}')
    def download_attachment(attachment_id: str, version: int | None = None, actor: User = Depends(current), db: Session = Depends(dbdep)):
        item = db.get(Attachment, attachment_id)
        if not item:
            raise HTTPException(404, '附件不存在或无权访问')
        doc, space = document(db, item.document_id, actor)
        manage = actor.role in set(space.editor_roles + space.reviewer_roles)
        if version is not None or not manage:
            published = version_for(db, doc, version if version is not None else doc.version)
            if not db.get(VersionAttachment, (published.id, item.id)):
                raise HTTPException(404, '该附件不属于指定发布版本')
        elif item.removed:
            raise HTTPException(404, '附件不在当前草稿中')
        disposition = "attachment; filename=\"download\"; filename*=UTF-8''" + quote(item.filename, safe='')
        return Response(item.content, media_type=item.media_type, headers={'Content-Disposition': disposition, 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store'})

    @app.delete(API + '/knowledge/attachments/{attachment_id}', status_code=204)
    def remove_attachment(attachment_id: str, expectedRevision: int | None = None, actor: User = Depends(current), db: Session = Depends(dbdep)):
        item = db.get(Attachment, attachment_id)
        if not item:
            raise HTTPException(404, '附件不存在')
        doc, _ = document(db, item.document_id, actor, 'edit')
        if not item.removed:
            item.removed = True
            mark_draft(db, doc, expectedRevision)
            audit(db, actor, 'attachment.removed_from_draft', 'attachment', item.id, {'documentId': doc.id})
            db.commit()
        return Response(status_code=204)

    @app.get(API + '/knowledge/documents/{document_id}/versions')
    def versions(document_id: str, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, _ = document(db, document_id, actor)
        return {'items': [{'id': item.id, 'version': item.number, 'title': item.title, 'publishedAt': item.published_at.isoformat() + 'Z', 'requiresAcknowledgement': item.required, **_metadata_json(db, doc, item)} for item in db.scalars(select(Version).where(Version.document_id == doc.id).order_by(Version.number.desc())).all()]}

    @app.get(API + '/knowledge/documents/{document_id}/versions/{number}')
    def read_version(document_id: str, number: int, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, _ = document(db, document_id, actor)
        item = version_for(db, doc, number)
        return {'id': doc.id, 'spaceId': doc.space_id, 'title': item.title, 'markdown': item.markdown, 'version': item.number, 'contentVersion': item.number, 'versionId': item.id, 'status': 'published', 'requiresAcknowledgement': item.required, **_metadata_json(db, doc, item)}

    @app.get(API + '/knowledge/documents/{document_id}/compare')
    def compare(document_id: str, fromVersion: int, toVersion: int, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, _ = document(db, document_id, actor)
        first, second = version_for(db, doc, fromVersion), version_for(db, doc, toVersion)
        diff = ''.join(difflib.unified_diff((first.title + '\n' + first.markdown).splitlines(True), (second.title + '\n' + second.markdown).splitlines(True), fromfile='v' + str(first.number), tofile='v' + str(second.number)))
        return {'fromVersion': first.number, 'toVersion': second.number, 'diff': diff, 'fromMetadata': _metadata_json(db, doc, first), 'toMetadata': _metadata_json(db, doc, second)}

    @app.post(API + '/knowledge/documents/{document_id}/rollback')
    def rollback(document_id: str, data: RollbackInput, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, _ = document(db, document_id, actor, 'edit')
        if not data.comment.strip():
            raise HTTPException(422, '恢复原因不能为空')
        version = version_for(db, doc, data.version)
        metadata, source = _ensure_meta(db, doc), db.get(PublishedMetadata, version.id)
        doc.title, doc.markdown, doc.required = version.title, version.markdown, version.required
        metadata.folder_id, metadata.tags = (source.folder_id, list(source.tags)) if source else (None, [])
        included = set(db.scalars(select(VersionAttachment.attachment_id).where(VersionAttachment.version_id == version.id)).all())
        for attachment in db.scalars(select(Attachment).where(Attachment.document_id == doc.id)).all():
            attachment.removed = attachment.id not in included
        mark_draft(db, doc, data.expected_revision)
        event(db, doc, actor, 'rollback', '恢复 v' + str(version.number) + ' 为草稿：' + data.comment)
        db.commit()
        return {'id': doc.id, 'status': doc.status, 'revision': doc.revision, 'sourceVersion': version.number}

    @app.post(API + '/knowledge/documents/{document_id}/return-review')
    def return_review(document_id: str, data: CommentInput, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, _ = document(db, document_id, actor, 'review')
        if doc.status != 'in_review':
            raise HTTPException(409, '仅待审核文档可退回')
        if not data.comment.strip():
            raise HTTPException(422, '退回意见不能为空')
        changed = db.execute(update(Doc).where(Doc.id == doc.id, Doc.status == 'in_review', Doc.revision == doc.revision, Doc.version == doc.version).values(status='draft'), execution_options={'synchronize_session': False})
        if changed.rowcount != 1:
            db.rollback()
            raise HTTPException(409, '文档状态已变化，请刷新后重新审核')
        db.refresh(doc)
        event(db, doc, actor, 'returned', data.comment.strip())
        db.commit()
        return {'id': doc.id, 'status': doc.status}

    @app.post(API + '/knowledge/documents/{document_id}/archive')
    def archive(document_id: str, data: ArchiveInput, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, space = document(db, document_id, actor)
        if actor.role not in space.reviewer_roles:
            raise HTTPException(403, '需要空间审核权限')
        if not data.comment.strip():
            raise HTTPException(422, '归档或恢复意见不能为空')
        metadata = _ensure_meta(db, doc)
        metadata.archived = data.archived
        tasks = db.scalars(select(Assignment).where(Assignment.document_id == doc.id)).all()
        if data.archived:
            for task in tasks:
                if task.status == 'pending':
                    task.status = 'cancelled'
        else:
            version = db.scalar(select(Version).where(Version.document_id == doc.id, Version.number == doc.version))
            if version and version.required:
                existing = {(task.employee_id, task.version_id): task for task in tasks}
                for employee in db.scalars(select(Employee).where(Employee.status == 'active')).all():
                    account = db.scalar(select(User).where(User.employee_id == employee.id))
                    allowed = bool(account.active and can_read(account, employee, space)) if account else ('employee' in set(space.read_roles + space.editor_roles + space.reviewer_roles) and (not space.department_ids or employee.department_id in space.department_ids))
                    if allowed:
                        task = existing.get((employee.id, version.id))
                        if task and task.status == 'cancelled':
                            task.status = 'pending'
                        elif not task:
                            db.add(Assignment(employee_id=employee.id, document_id=doc.id, version_id=version.id, status='pending'))
        event(db, doc, actor, 'archived' if data.archived else 'restored', data.comment.strip())
        db.commit()
        return {'id': doc.id, 'archived': metadata.archived}

    @app.post(API + '/knowledge/documents/{document_id}/review-check')
    def review_check(document_id: str, data: ReviewInput, actor: User = Depends(current), db: Session = Depends(dbdep)):
        doc, _ = document(db, document_id, actor, 'review')
        version_for(db, doc, doc.version)
        if data.review_due and data.review_due <= date.today():
            raise HTTPException(422, '下次复核日期须晚于今天')
        metadata = _ensure_meta(db, doc)
        metadata.reviewed_at, metadata.review_due = now(), data.review_due
        event(db, doc, actor, 'reviewed', data.comment)
        db.commit()
        return _metadata_json(db, doc)

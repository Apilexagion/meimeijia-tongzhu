from __future__ import annotations
import secrets
from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

def now(): return datetime.utcnow()
def uid(): return secrets.token_hex(16)

class Base(DeclarativeBase):pass
class User(Base):
 __tablename__='users';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);username:Mapped[str]=mapped_column(String(80),unique=True);password_hash:Mapped[str]=mapped_column(String(256));role:Mapped[str]=mapped_column(String(32));employee_id:Mapped[str|None]=mapped_column(ForeignKey('employees.id'),unique=True,nullable=True);active:Mapped[bool]=mapped_column(Boolean,default=True)
class Sess(Base):
 __tablename__='sessions';token:Mapped[str]=mapped_column(String(64),primary_key=True);user_id:Mapped[str]=mapped_column(ForeignKey('users.id'));csrf:Mapped[str]=mapped_column(String(64));expires:Mapped[datetime]=mapped_column(DateTime)
class Dept(Base):
 __tablename__='departments';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);name:Mapped[str]=mapped_column(String(100),unique=True);active:Mapped[bool]=mapped_column(Boolean,default=True)
class Position(Base):
 __tablename__='positions';__table_args__=(UniqueConstraint('department_id','name'),);id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);name:Mapped[str]=mapped_column(String(100));department_id:Mapped[str]=mapped_column(ForeignKey('departments.id'));active:Mapped[bool]=mapped_column(Boolean,default=True)
class Employee(Base):
 __tablename__='employees';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);number:Mapped[str]=mapped_column(String(40),unique=True);name:Mapped[str]=mapped_column(String(100));department_id:Mapped[str]=mapped_column(ForeignKey('departments.id'));position_id:Mapped[str]=mapped_column(ForeignKey('positions.id'));status:Mapped[str]=mapped_column(String(20),default='active');start_date:Mapped[date]=mapped_column(Date)
class Hire(Base):
 __tablename__='onboarding';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);number:Mapped[str]=mapped_column(String(40));name:Mapped[str]=mapped_column(String(100));department_id:Mapped[str]=mapped_column(ForeignKey('departments.id'));position_id:Mapped[str]=mapped_column(ForeignKey('positions.id'));start_date:Mapped[date]=mapped_column(Date);status:Mapped[str]=mapped_column(String(20),default='submitted');created_by:Mapped[str]=mapped_column(ForeignKey('users.id'));decided_by:Mapped[str|None]=mapped_column(String(32),nullable=True);employee_id:Mapped[str|None]=mapped_column(ForeignKey('employees.id'),nullable=True);comment:Mapped[str|None]=mapped_column(String(500),nullable=True);decided_at:Mapped[datetime|None]=mapped_column(DateTime,nullable=True)
class Space(Base):
 __tablename__='spaces';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);name:Mapped[str]=mapped_column(String(120),unique=True);description:Mapped[str]=mapped_column(String(500),default='');read_roles:Mapped[list]=mapped_column(JSON,default=list);editor_roles:Mapped[list]=mapped_column(JSON,default=list);reviewer_roles:Mapped[list]=mapped_column(JSON,default=list);department_ids:Mapped[list]=mapped_column(JSON,default=list)
class Doc(Base):
 __tablename__='documents';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);space_id:Mapped[str]=mapped_column(ForeignKey('spaces.id'));title:Mapped[str]=mapped_column(String(200));markdown:Mapped[str]=mapped_column(Text);required:Mapped[bool]=mapped_column(Boolean,default=False);status:Mapped[str]=mapped_column(String(20),default='draft');version:Mapped[int]=mapped_column(Integer,default=0);revision:Mapped[int]=mapped_column(Integer,default=1);published_revision:Mapped[int]=mapped_column(Integer,default=0);owner:Mapped[str]=mapped_column(ForeignKey('users.id'))
class Version(Base):
 __tablename__='versions';__table_args__=(UniqueConstraint('document_id','number'),);id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);document_id:Mapped[str]=mapped_column(ForeignKey('documents.id'));number:Mapped[int]=mapped_column(Integer);title:Mapped[str]=mapped_column(String(200));markdown:Mapped[str]=mapped_column(Text);required:Mapped[bool]=mapped_column(Boolean);published_by:Mapped[str]=mapped_column(ForeignKey('users.id'));published_at:Mapped[datetime]=mapped_column(DateTime,default=now)
class Assignment(Base):
 __tablename__='assignments';__table_args__=(UniqueConstraint('employee_id','document_id','version_id'),);id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);employee_id:Mapped[str]=mapped_column(ForeignKey('employees.id'));document_id:Mapped[str]=mapped_column(ForeignKey('documents.id'));version_id:Mapped[str]=mapped_column(ForeignKey('versions.id'));status:Mapped[str]=mapped_column(String(20),default='pending');completed_at:Mapped[datetime|None]=mapped_column(DateTime,nullable=True)
class Ack(Base):
 __tablename__='acknowledgements';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);assignment_id:Mapped[str]=mapped_column(ForeignKey('assignments.id'),unique=True);employee_id:Mapped[str]=mapped_column(ForeignKey('employees.id'));document_id:Mapped[str]=mapped_column(ForeignKey('documents.id'));version_id:Mapped[str]=mapped_column(ForeignKey('versions.id'));at:Mapped[datetime]=mapped_column(DateTime,default=now)
class Audit(Base):
 __tablename__='audit';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);actor_id:Mapped[str|None]=mapped_column(String(32),nullable=True);action:Mapped[str]=mapped_column(String(80));kind:Mapped[str]=mapped_column(String(50));resource_id:Mapped[str]=mapped_column(String(64));details:Mapped[dict]=mapped_column(JSON,default=dict);at:Mapped[datetime]=mapped_column(DateTime,default=now)

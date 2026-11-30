# 同筑后端（首期开发切片）

当前先实现“组织/岗位 → 入职审批 → 员工档案 → 分级知识空间 → Markdown 版本发布 → 员工按版本确认阅读与复学待办”的纵向流程。开发栈为 Python 3.11+、FastAPI、SQLAlchemy；默认 SQLite 仅用于本地验证。

## 启动（PowerShell）

    cd backend
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    $env:TONGZHU_COOKIE_SECURE="false"  # 本地 HTTP 开发；HTTPS 部署请移除
    pip install -r requirements.txt
    python -m app.cli create-admin admin
    uvicorn app.main:app --reload

管理员密码通过交互输入。若本机以 HTTP 开发，先设置环境变量 TONGZHU_COOKIE_SECURE=false；正式 HTTPS 环境保持默认 Secure Cookie。默认数据库文件 backend/data/tongzhu-dev.sqlite 会在首次启动时建立。API 文档位于 /docs。测试命令：在 backend 目录运行 python -m unittest discover -s tests -v。

## 当前实现的接口（均以 /api/v1 为前缀）

- 会话：POST /auth/sessions、GET /auth/me、DELETE /auth/session
- 组织人事：GET/POST /departments、GET/POST /positions、POST /onboarding-requests、POST /onboarding-requests/{id}/decision、GET /employees、GET /me/employee
- 知识与学习：GET/POST /knowledge/spaces、GET/POST /knowledge/documents、GET/PATCH /knowledge/documents/{id}、POST /knowledge/documents/{id}/submit-review、POST /knowledge/documents/{id}/publish、GET /me/learning-assignments、POST /me/learning-assignments/{id}/acknowledgements、GET /employees/{id}/learning-records
- 账号及审计：POST /admin/users、GET /admin/audit-events

写请求需要 tz_session Cookie 及 X-CSRF-Token 请求头（值来自 tz_csrf Cookie）。首次使用时用种子管理员建立 HR、知识编辑/审核和员工账号。入职审批人须与申请人不同。员工档案与账号分离；入职学习待办绑定不可变的知识版本，更新发布产生新版本任务。阅读确认不等于能力认证。

## 当前限制

原型阶段：尚未提供数据库迁移、正式文件/附件存储、完整限流、找回密码/邀请、可配置多节点审批、人事异动/离职、招聘、考勤、考试、AI、任务激励或生产部署方案。正式使用前须完成 PostgreSQL 迁移、备份恢复、密钥管理、审计策略、监控及安全评审；不导入真实员工数据。

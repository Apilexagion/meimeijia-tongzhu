# 同筑后端（首期开发切片）

当前先实现“组织/岗位 → 入职审批 → 员工档案 → 分级知识空间 → Markdown 版本发布 → 员工按版本确认阅读与复学待办”的纵向流程。开发栈为 Python 3.11+、FastAPI、SQLAlchemy；默认 SQLite 仅用于本地验证。

## 统一开发入口（PowerShell）

在正式 Git 仓库根目录执行，使用 Python 3.11：

```powershell
python -B backend/dev.py setup
python -B backend/dev.py test
python -B backend/dev.py create-admin admin
python -B backend/dev.py serve
```

`setup` 创建仓库内 `backend/.venv` 并安装 `requirements.lock.txt`；无需激活虚拟环境，其余命令固定使用该环境和正式 `backend` 工作目录。`requirements.txt` 保留直接依赖的允许范围，锁文件用于本次 Windows/Python 3.11 可复现基线。已有环境也可重新执行 `setup` 对齐锁文件。

`create-admin` 隐藏交互输入密码，不在命令行传密码；重复用户名不会重置已有账号。`serve` 默认只监听 `127.0.0.1:8000`，可加 `--port 8001`。本地 HTTP 子进程默认使用非 Secure Cookie；如果显式设置 `TONGZHU_COOKIE_SECURE=true`，脚本保留该配置。API 文档为 `/docs`，存活和就绪探针为 `/health/live`、`/health/ready`。

脚本可通过绝对路径从其他目录调用，仍运行正式库代码。外层工作区的另一套 `backend` 保留，未合并、删除，也不作为开发入口。

## 数据库与环境配置

- API 与管理员 CLI 共用配置和引擎；未设置环境变量时固定使用正式库 `backend/data/tongzhu-dev.sqlite`，不再随启动目录变化。新克隆无本地数据时会初始化空开发库。
- 显式 `TONGZHU_DATABASE_URL` 优先；普通 SQLite 相对文件路径统一相对于正式 `backend` 目录，绝对文件路径保持目标不变。SQLite `uri=true` 连接和其他数据库 URL 按 SQLAlchemy 原语义处理，不重写。
- `.env.example` 仅作参考，程序和开发脚本不自动读取 `.env`。需要自定义时在 PowerShell 设置环境变量，例如 `$env:TONGZHU_DATABASE_URL='sqlite:///./data/demo.sqlite'`。
- 正式库根目录 `data/tongzhu-dev.sqlite` 与 `backend/data/tongzhu-dev.sqlite` 均保留，本次不迁移或合并。两者在 2026-11-30 核查时哈希相同，后续以 `backend/data` 为默认入口；历史来源及保留策略见 [开发基线说明](../docs/开发基线.md)。
- `test` 在启动 Python 前强制覆盖数据库配置为 `sqlite:///:memory:`，不继承本机持久库地址；文件路径测试只操作系统临时目录。其他模式保留显式数据库配置。

如直接使用其他已安装环境复验，必须在导入应用前设置内存库：

```powershell
cd backend
$env:TONGZHU_DATABASE_URL='sqlite:///:memory:'
python -B -m unittest discover -s tests -v
```

## 当前实现的接口（均以 /api/v1 为前缀）

- 会话：POST /auth/sessions、GET /auth/me、DELETE /auth/session
- 组织人事：GET/POST /departments、GET/POST /positions、POST /onboarding-requests、POST /onboarding-requests/{id}/decision、GET /employees、GET /me/employee
- 知识与学习：GET/POST /knowledge/spaces、GET/POST /knowledge/documents、GET/PATCH /knowledge/documents/{id}、POST /knowledge/documents/{id}/submit-review、POST /knowledge/documents/{id}/publish、GET /me/learning-assignments、POST /me/learning-assignments/{id}/acknowledgements、GET /employees/{id}/learning-records
- 账号及审计：POST /admin/users、GET /admin/audit-events

写请求需要 tz_session Cookie 及 X-CSRF-Token 请求头（值来自 tz_csrf Cookie）。首次使用时用种子管理员建立 HR、知识编辑/审核和员工账号。入职审批人须与申请人不同。员工档案与账号分离；入职学习待办绑定不可变的知识版本，更新发布产生新版本任务。阅读确认不等于能力认证。

## 当前验证范围

现有测试涵盖首条业务闭环、CSRF/部分角色与部门范围、创建知识草稿的编辑角色与部门双重校验、拒绝创建无副作用、数据库路径解析以及路由/OpenAPI 唯一性。2026-11-30 修复了跨部门创建草稿绕过及重复提交审核路由。测试通过只代表这些后端原型行为，不代表业务前端完成或一期验收通过。

## 当前限制

原型阶段：尚未提供数据库迁移、正式文件/附件存储、完整限流、找回密码/邀请、可配置多节点审批、人事异动/离职、招聘、考勤、考试、AI、任务激励或生产部署方案。正式数据库和部署方案另行确认，当前未迁移技术栈或数据库。审批列表/详情、通用待办及浏览器 CSRF 接入留待下一步联调。

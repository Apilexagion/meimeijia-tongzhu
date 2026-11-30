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

`create-admin` 隐藏交互输入密码，不在命令行传密码；重复用户名不会重置已有账号。`serve` 默认只监听 `127.0.0.1:8000`，可加 `--port 8001`。本地 HTTP 子进程默认使用非 Secure Cookie；如果显式设置 `TONGZHU_COOKIE_SECURE=true`，脚本保留该配置。业务页面为 `http://127.0.0.1:8000/`，API 文档为 `/docs`，存活和就绪探针为 `/health/live`、`/health/ready`。

业务前端在仓库 `frontend/`，由 FastAPI 提供根页面及 `/assets/` 静态模块，和 API 同源；无独立前端依赖安装或构建步骤。空开发库不会自动建立演示账号；操作流程见 [前端联调验收](../docs/前端联调验收.md)。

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
- 组织人事：GET/POST /departments、GET/POST /positions、GET/POST /onboarding-requests、GET /onboarding-requests/{id}、POST /onboarding-requests/{id}/decision、GET /employees、GET /employees/{id}、GET /me/employee
- 知识与学习：GET/POST /knowledge/spaces、GET/POST /knowledge/documents、GET/PATCH /knowledge/documents/{id}、POST /knowledge/documents/{id}/submit-review、POST /knowledge/documents/{id}/publish、GET /me/learning-assignments、POST /me/learning-assignments/{id}/acknowledgements、GET /employees/{id}/learning-records
- 账号及审计：POST /admin/users、GET /admin/audit-events

登录成功后的受保护写请求需要 tz_session、tz_csrf Cookie 及 X-CSRF-Token 请求头，服务端同时校验会话绑定的 CSRF 摘要。登录和 GET /auth/me 返回 `csrfToken`，前端 JS 副本只在模块内存中保存，不写入 localStorage 或 sessionStorage；浏览器自动携带 Cookie，其中会话 Cookie 为 HttpOnly，两者路径均限定在 /api/v1。刷新页面先查询 /auth/me 恢复身份和 CSRF；响应带 `Cache-Control: no-store`。

知识列表同时支持 `space_id` / `spaceId` 参数，按当前用户返回可见文档和 `canEdit`、`canSubmit`、`canPublish`。编辑/审核角色默认可查看待发布内容；GET /knowledge/documents/{id}?published=true 固定读取最新已发布版本，员工学习页使用此入口。草稿保存不会改变员工正在阅读的已发布正文。

首次使用时通过交互 CLI 创建管理员，再在页面建立 HR、知识编辑/审核和员工账号。入职审批人须与申请人不同。员工档案与账号分离；入职学习待办绑定不可变的知识版本，更新发布产生新版本任务，已完成确认保留，未完成旧任务标记为已被新版替代。阅读确认不等于能力认证。

## 当前验证范围

2026-11-30 后端自动化回归扩展为 17 项，覆盖首条业务闭环、会话恢复与 CSRF、部分角色与部门范围、创建知识草稿的双重校验、入职列表/详情与员工读取、知识草稿和已发布版本分离、静态页面入口、数据库路径及路由唯一性。跨部门创建绕过及重复审核路由已修复。Chrome 桌面与手机模式的完整业务流程各 39 项检查通过，另完成 62 项布局、主题与键盘检查；范围及重放方法见 [前端联调验收](../docs/前端联调验收.md)。这些结果不代表一期产品验收通过。

## 当前限制

原型阶段：尚未提供数据库迁移、正式文件/附件存储、全文搜索与树形目录、完整限流、找回密码/邀请、账号停用与关联会话撤销管理、可配置多节点审批、人事异动/离职、招聘、考勤、考试、AI、任务激励或生产部署方案。当前工作台仅聚合已有入职审批和学习任务，不是通用审批引擎。正式数据库和部署方案另行确认，当前未迁移技术栈或数据库。

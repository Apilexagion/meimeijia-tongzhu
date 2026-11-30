# 同筑后端与本地开发

当前代码实现人事与知识中心一期 MVP 的可操作开发版本，使用 Python 3.11、FastAPI、SQLAlchemy，SQLite 用于本地验证。包含入转调离预置审批、账号生命周期、合同元数据、知识目录/搜索/版本/受控附件、CSV 导入导出和审计。代码与测试通过范围见 [一期 MVP 验收](../docs/一期MVP验收.md)，不等同于公司产品签收或生产上线。

## 统一入口（PowerShell）

在正式 Git 仓库根目录准备环境并运行内存测试：

```powershell
python -B backend/dev.py setup
python -B backend/dev.py test
```

`setup` 创建仓库内的 `backend/.venv` 并安装 `requirements.lock.txt`，无需激活虚拟环境；`requirements.txt` 保留直接依赖允许范围，锁文件记录已验证的 Python 3.11 依赖基线。其余命令固定使用此虚拟环境和正式 `backend` 工作目录。开发入口可通过绝对路径从其他目录调用；外层工作区另一套 `backend` 继续保留，不是此入口。

**已有历史数据库时，先阅读下一节，不要直接运行默认 `serve` 或 `create-admin`。** 从全新空开发库开始的示例：

```powershell
# 选择尚不存在的新开发文件，保留历史数据库。
$newDatabase = Join-Path (Get-Location) 'backend/data/tongzhu-local-new.sqlite'
if (Test-Path -LiteralPath $newDatabase) { throw '请换一个未使用的新文件名' }
$env:TONGZHU_DATABASE_URL = 'sqlite:///./data/tongzhu-local-new.sqlite'
python -B backend/dev.py create-admin admin
python -B backend/dev.py serve
```

空库不会自动建立演示账号。`create-admin` 隐藏交互输入密码，不把密码放进命令行；已有用户名不会被重置。`serve` 默认只监听 `127.0.0.1:8000`，可加 `--port 8001`；本地 HTTP 子进程默认使用非 Secure Cookie，保留显式的 `TONGZHU_COOKIE_SECURE`。直接导入应用时默认 Secure Cookie，应按实际 HTTPS 环境配置。

业务页面为 `http://127.0.0.1:8000/`，API 文档为 `/docs`，探针为 `/health/live` 与 `/health/ready`。前端使用仓库 `frontend/` 原生 JavaScript 模块，由 FastAPI 同源提供根页面和 `/assets/`，无独立前端依赖安装或构建步骤。视觉规范仅约束 UI/VI，不要求更换后端技术栈。

## 数据库配置与历史库保护

- API 与管理员 CLI 共用配置。未设置 `TONGZHU_DATABASE_URL` 时固定使用正式仓库 `backend/data/tongzhu-dev.sqlite`，不再随启动目录变化。
- 普通 SQLite 相对文件地址相对于正式 `backend` 目录；绝对文件地址保持目标。显式配置优先，SQLite `uri=true` 和其他数据库 URL 不重写。
- `.env.example` 仅供参考，程序及开发脚本不自动读取 `.env`；需在进程环境显式设置变量。
- 新的空文件/内存库可初始化。已有数据库只要缺少当前要求的业务表或列，启动即拒绝隐式升级，提示先使用维护工具复制迁移到新文件。保护逻辑不会自动修改旧表来凑合运行。
- 正式仓库 `data/tongzhu-dev.sqlite`、`backend/data/tongzhu-dev.sqlite` 和外层旧后端继续保留。本轮未对这些历史库执行迁移、合并或删除；历史库是旧结构，直接按默认地址启动会被上述保护拒绝。
- `maintenance.py` 使用显式文件参数，不导入会建立默认应用的 `app.main`。先 `backup`、`verify`，再 `migrate` 到新文件并显式设置 URL；完整步骤、恢复演练和 WAL 注意事项见 [数据库备份与恢复](../docs/数据库备份与恢复.md)。

`dev.py test` 在导入应用前强制使用 `sqlite:///:memory:`；路径与维护测试只使用临时夹具。直接运行测试时也须先隔离配置：

```powershell
Set-Location backend
$env:TONGZHU_DATABASE_URL = 'sqlite:///:memory:'
$env:PYTHONDONTWRITEBYTECODE = '1'
& (Join-Path '.venv' 'Scripts/python.exe') -B -m unittest discover -s tests -v
```

## 当前接口

以下路径均以 `/api/v1` 为前缀，实际输入结构可在运行中的 `/docs` 查看。

| 范围 | 接口 |
| --- | --- |
| 会话与密码 | `POST /auth/sessions`、`GET /auth/me`、`DELETE /auth/session`、`POST /auth/change-password` |
| 组织 | `GET/POST /departments`、`GET/POST /positions` |
| 入职 | `GET/POST /onboarding-requests`、`GET /onboarding-requests/{id}`、`POST /onboarding-requests/{id}/decision` |
| 员工 | `GET /employees`、`GET /employees/{id}`、`GET /me/employee`、`GET /employees/{id}/employment-history` |
| 人事变更 | `GET/POST /personnel/requests`、`GET /personnel/requests/{id}`、`POST /personnel/requests/{id}/decision`、`POST /personnel/apply-due` |
| 统一审批待办 | `GET /approvals/tasks`、`GET /approvals/tasks/{kind}/{id}`，目前聚合入职与人事变更 |
| 账号管理 | `GET/POST /admin/users`、`PATCH /admin/users/{id}`、`POST /admin/users/{id}/revoke-sessions`、`POST /admin/users/{id}/reset-password` |
| 合同元数据 | `GET/POST /contracts`、`GET /contracts/reminders?days=30`、`POST /contracts/{id}/renewals` |
| 员工数据工具 | `GET /data/employees/template`、`POST /data/employees/import-preview`、`POST /data/employees/import-confirm`、`GET /data/employees/export` |
| 审计 | `GET /admin/audit-events`；`GET /operations/audit-events` 支持 `action`、`kind`、`actor_id`、`from_date`、`to_date`、`limit` 筛选 |
| 知识空间与文档 | `GET/POST /knowledge/spaces`、`GET/POST /knowledge/documents`、`GET/PATCH /knowledge/documents/{id}`、`POST /knowledge/documents/{id}/submit-review`、`POST /knowledge/documents/{id}/publish` |
| 知识目录与元数据 | `GET/POST /knowledge/spaces/{id}/folders`、`PATCH/DELETE /knowledge/folders/{id}`、`GET/PATCH /knowledge/documents/{id}/metadata` |
| 搜索与收藏 | `GET /knowledge/search`、`POST/DELETE /knowledge/documents/{id}/favorite` |
| 知识版本 | `GET /knowledge/documents/{id}/versions`、`GET /knowledge/documents/{id}/versions/{number}`、`GET /knowledge/documents/{id}/compare?fromVersion=1&toVersion=2`、`POST /knowledge/documents/{id}/rollback` |
| 受控知识附件 | `GET/POST /knowledge/documents/{id}/attachments`、`GET/DELETE /knowledge/attachments/{id}` |
| 审核与归档 | `POST /knowledge/documents/{id}/return-review`、`POST /knowledge/documents/{id}/archive`、`POST /knowledge/documents/{id}/review-check` |
| 学习 | `GET /me/learning-assignments`、`POST /me/learning-assignments/{id}/acknowledgements`、`GET /employees/{id}/learning-records` |

## 权限、状态与时间约定

受保护写请求需要会话 Cookie、CSRF Cookie 与 `X-CSRF-Token`，服务端核对会话绑定摘要。登录和 `/auth/me` 返回 `csrfToken`，前端仅存于模块内存；会话 Cookie 为 HttpOnly，认证 Cookie 路径限定 `/api/v1`，不写入 localStorage/sessionStorage。个人改密撤销本人所有会话并要求重新登录；管理改角色、停用、重置密码或显式撤销会话均按权限执行，保护最后一名管理员与自身停用等情况。

人事操作要求 HR/管理员；普通员工仅能读取本人允许的档案、任职历史和学习记录。HR 账号管理范围有限，管理员账号、高权限分配与管理员重置密码受额外限制。当前预置单节点审批为“申请人以外的人事或管理员”，待公司制度确认，不是可配置多节点引擎。

入职审批建档；转正、异动和离职由申请、他人审批、生效记录组成。到期审批可当场生效；未来日期的批准申请保持 `scheduled`，**没有后台定时自动生效**。HR 须在“人事变更/统一审批待办”点击“执行到期生效”，或显式调用 `POST /personnel/apply-due`。处理有幂等状态控制，失败记录为 `failed` 并保留原因，不伪装为成功历史。离职生效停用关联账号、撤销会话并取消未完成学习任务，保留历史确认。

审计和业务事件时间戳以 UTC 返回，带 `Z`；审计日期筛选按 UTC，页面可将时间格式化为访问者本地时间。入职日期上限、人事生效、合同提醒使用公司日期 `Asia/Shanghai`；没有把未来日期承诺为已经执行。

## CSV 与合同边界

CSV 模板顺序固定为 `employeeNumber,displayName,departmentId,positionId,startDate`，UTF-8，最多 500 行、256000 字节。部门和岗位使用 ID，页面提供对照；日期须为不晚于公司当前日期的 `YYYY-MM-DD`。预览检查字段长度、列数、重复工号、已有待审批申请、部门岗位匹配及公式前缀；禁止多余证件/薪资列。合法预览绑定操作者，有效 30 分钟、一次性确认，确认事务再次校验冲突。**确认只建立 `submitted` 入职申请，不直接创建员工或账号，仍需他人审批。**

员工导出仅含工号、姓名、部门/岗位 ID 与名称、入职日期、在职状态；防护电子表格公式前缀并记录审计。它不是数据库备份，也不能保留审批、账号、附件或阅读历史；完整恢复使用维护工具。

合同台账仅登记员工、合同编号、固定/无固定期限、起止及签署日期与续签关系，不接收证件号码、薪资和合同正文。续签保留原记录并形成新记录，原合同不重复续签；提醒包含已过期及指定窗口到期的有效记录，只是管理提示，不替代劳动合同审查或实际通知送达。

## 知识版本与附件边界

空间授权同时核对角色和部门。编辑/审核角色可按授权查看草稿；`GET /knowledge/documents/{id}?published=true` 固定读取最新发布快照。学习、搜索和普通读者不读取未发布正文或元数据，搜索是已发布内容的简单应用内匹配，最多返回 200 项，不是独立全文检索服务。

目录/标签/附件的草稿修改需要重新审核发布；版本包含已发布正文、目录/标签和附件引用。历史比较与回滚保留原版本，回滚生成新草稿而不是改写历史。原始 HTML 在 Markdown 中按文本显示，链接仅允许 http(s)。编辑接口支持 `expectedRevision` 以拒绝陈旧覆盖。

附件目前保存于数据库 BLOB，支持内容格式检查后的 PDF、PNG、JPEG、UTF-8 TXT，单件不超过 10 MB；上传为原始请求体，文件名使用 `filename` 参数。下载重新核对授权与发布版本归属；从草稿移除不删除历史快照附件。此实现尚非生产附件存储方案，未接对象存储、病毒扫描或内容消毒。文档归档使普通读者、搜索与学习不可用；授权管理者保留管理能力，恢复后按当前发布版本和授权重新计算待学。

## 验证与未完成事项

本地后端自动化、原生 JS 安全回归与桌面/手机浏览器扩展已实际执行；统一统计、证据、重放方法与验收缺口见 [一期 MVP 验收](../docs/一期MVP验收.md)，早期切片记录见 [前端联调验收](../docs/前端联调验收.md)。内存数据库通过不代表已有持久数据库已迁移，也不代表一期产品验收通过。

`.github/workflows/check.yml` 新增依赖安装校验、内存后端回归和 `frontend/tests/security.mjs`；浏览器 E2E 仍按本地说明显式运行。目前仅增加 CI 配置并在本地执行相应检查，未将“已配置”写成远程 CI 已运行。

仍需公司确认审批制度、完整一期业务签收及生产方案；待补生产附件存储/病毒扫描、完整限流、邀请与找回密码、可配置多节点审批、后台到期任务调度、正式部署与监控、备份保留和灾备演练制度、目标手机真机/多浏览器验收。招聘、考勤、考试、AI、任务激励等不因当前 MVP 扩展而宣称已实现。当前维护迁移仅向新副本新增缺失表，不能修复既有表缺列或承担通用数据库版本迁移。

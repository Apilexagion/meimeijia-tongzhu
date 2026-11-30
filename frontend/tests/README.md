# 浏览器业务闭环验收

从任意工作目录运行，路径按实际仓库位置调整：

~~~powershell
pwsh -File 'F:/CODE/美美佳·同筑/meimeijia-tongzhu/frontend/tests/run.ps1'
pwsh -File 'F:/CODE/美美佳·同筑/meimeijia-tongzhu/frontend/tests/run.ps1' -Mobile
node 'F:/CODE/美美佳·同筑/meimeijia-tongzhu/frontend/tests/security.mjs'
pwsh -NoProfile -File 'F:/CODE/美美佳·同筑/meimeijia-tongzhu/frontend/tests/run.ps1' -Mvp
pwsh -NoProfile -File 'F:/CODE/美美佳·同筑/meimeijia-tongzhu/frontend/tests/run.ps1' -Mvp -Mobile
~~~

依赖已建立的 backend/.venv/Scripts/python.exe、Node 22+ 与 Chrome。脚本不安装依赖；请先按 backend/README.md 建立后端环境。Chrome 默认路径为 C:/Program Files/Google/Chrome/Application/chrome.exe，CDP helper 的 launch 支持 executable 参数。

run.ps1 创建随机 loopback 端口的单进程 FastAPI 服务，数据库固定为 sqlite:///:memory:，使用 StaticPool。只有初始 qa_admin 被种入内存；部门、岗位、HR、编辑、审核、员工及知识内容都由页面操作创建。测试账号密码仅用于此一次性进程，不是正式项目凭据。服务不会读取或写入持久化 SQLite，关闭后数据消失。写请求 Cookie Secure 固定为 false，仅供本机 HTTP。

流程覆盖错误登录、刷新恢复、Cookie、组织岗位、人事分工、禁止自批、他人审批、员工建档和账号关联、知识发布、员工阅读、修订草稿保密、发布新版与复学、两版确认记录。浏览器 API 只读取断言证据及执行 UI 无法表达的越权/重复请求反例，业务夹具由 UI 创建。测试结束时只停止自己的 Python PID 和独立 Chrome，不影响其他服务或浏览器。

`-Mvp` 在上述首条闭环之后继续执行 `mvp-knowledge.cjs`、`mvp-operations.cjs`、`mvp-lifecycle.cjs`，覆盖目录/标签/附件/搜索/版本比较与回滚/归档恢复、合同续签/CSV 预览导入/导出审计、转正异动离职/任职历史/账号停用与改密。人事变更最后执行，避免离职账号影响前面的知识验收。也可设 `QA_EXTENSION='./mvp-knowledge.cjs'` 仅扩展一组；逗号分隔多个模块。结果保存在同一 `e2e-results.json`，不要把不同扩展中重复的首条闭环检查数相加。统一最新范围见[一期 MVP 验收](../../docs/一期MVP验收.md)。

security.mjs 无需服务，调用真实前端模块，验证 HTML/Markdown 转义、旧 401 不清除新会话、失效知识页面回包不导航或续发审核，以及旧账号/组织弹窗回包不关闭新弹窗。异步回归同时包含有效页面的正常对照。

默认产物写入系统临时目录，完成后打印路径。可传 -OutputDirectory 指定仓库外目录。产物包括 e2e-results.json 或 e2e-failure.json、截图、Chrome 独立 profile、server.stdout.log 与 server.stderr.log。结果记录步骤、浏览器异常、网络失败和截图文件名。

默认桌面 1440×1000；-Mobile 使用 390×844 与触控模拟。e2e.cjs 也接受 --mobile 或 QA_MOBILE=1，服务地址使用 QA_BASE_URL 或 --base-url=，输出使用 QA_OUTPUT_DIR。直接调用 e2e.cjs 时需要自己提供已启动且仅有初始管理员的内存 QA 服务；run.ps1 已处理启动、就绪检查与清理。

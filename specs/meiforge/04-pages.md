# pages

# 页面模板规范

## 页面分类说明

本文件定义 MeiUI 的统一页面模板规范，用于指导 MeiTemplate、MeiCore、MeiLink、MeiERP、MeiOA、MeiChat 以及未来新项目生成一致的企业软件页面。

页面模板只描述页面用途、页面结构、推荐组件和禁止事项，不定义具体实现方式，不替代组件规范，也不作为组件库文档。

所有页面默认遵循：

* Neutral First
* Brand As Identity
* Simplicity First
* Consistency
* AI First
* DESIGN.md

页面设计应优先服务信息阅读、业务处理和长期办公效率，避免营销化、装饰化和项目各自创造风格。

---

## 页面模板列表

| Page Template | 用途 |
| --- | --- |
| DashboardPage | 用于首页、仪表盘、数据概览和经营分析。 |
| ListPage | 用于客户、员工、商品、工单、审批等对象列表。 |
| DetailPage | 用于客户、员工、商品、审批等对象详情。 |
| FormPage | 用于新建、编辑、提交等录入流程。 |
| SettingPage | 用于系统设置、用户设置、项目设置。 |
| LoginPage | 用于登录、注册、忘记密码等身份入口。 |
| WorkbenchPage | 用于个人待办、消息、快捷入口和我的任务。 |
| ReportPage | 用于财务报表、经营报表和数据分析。 |
| ApprovalPage | 用于 OA 审批、流程审批和工单审批。 |
| ChatPage | 用于 MeiChat、客服系统和内部沟通。 |

---

## DashboardPage

### 用途

DashboardPage 用于首页、仪表盘、数据概览和经营分析。它应帮助用户快速理解当前业务状态、关键指标、风险提醒和下一步行动。

### 页面结构说明

页面组成：

* 页面标题区：展示页面名称、当前业务范围、更新时间和页面级操作。
* 指标概览区：展示核心指标、变化趋势、异常提醒和关键业务状态。
* 图表分析区：展示趋势、对比、分布和构成信息。
* 待办与提醒区：展示待处理任务、告警、审批和系统通知。
* 快捷入口区：提供常用业务模块或高频操作入口。

推荐布局：

* 采用上方概览、下方分析与待办的结构。
* 优先展示高价值数据，避免把低频入口放在首屏核心位置。
* 图表、指标、待办之间应有明确层级，不应平均分配注意力。

常见区域：

* 业务指标
* 趋势图表
* 待办事项
* 系统告警
* 快捷入口
* 最近动态

### 推荐组件

AppShell、PageShell、PageActions、MetricCard、Statistic、Chart、LineChart、BarChart、PieChart、Alert、TodoList、Notification、ActivityFeed、Card、Button、IconButton、Badge、StatusBadge。

### 禁止事项

* 禁止营销风首页布局。
* 禁止大面积品牌红背景。
* 禁止炫酷背景、发光边框和无意义装饰。
* 禁止堆砌大量同质卡片。
* 禁止把品牌展示置于业务数据之前。
* 禁止为了视觉效果削弱数据可读性。

---

## ListPage

### 用途

ListPage 用于客户列表、员工列表、商品列表、工单列表、审批列表等对象集合页面。它应支持查询、筛选、查看、批量处理和进入详情。

### 页面结构说明

页面组成：

* 页面标题区：展示列表名称、业务范围和主要操作。
* 筛选区：承载关键词、状态、分类、时间范围、组织范围等查询条件。
* 工具栏：承载新增、导入、导出、批量操作、视图切换和刷新。
* 表格区：展示主要业务字段、状态、负责人、时间和行级操作。
* 分页区：用于大规模数据的分页浏览。

推荐布局：

* 筛选区位于表格上方，工具栏靠近数据区域。
* 高频筛选条件优先展示，低频条件可收纳。
* 表格应作为主要内容，不应用卡片列表替代表格承担高密度业务数据。

常见区域：

* 筛选区
* 工具栏
* 表格区
* 批量操作区
* 分页区
* 空状态与错误状态

### 推荐组件

PageShell、PageActions、Form、FormItem、SearchInput、Select、MultiSelect、DateRangePicker、QueryBuilder、Button、IconButton、Table、DataGrid、Pagination、ViewSwitcher、Menu、MoreActions、Badge、StatusBadge、EmptyState、LoadingState、ErrorState。

### 禁止事项

* 禁止把列表页做成营销式卡片墙。
* 禁止默认隐藏核心筛选能力。
* 禁止表格区域被无关装饰压缩。
* 禁止行级操作过多且全部外露。
* 禁止分页、空状态、错误状态缺失。
* 禁止每个项目自行发明筛选和工具栏结构。

---

## DetailPage

### 用途

DetailPage 用于客户详情、员工详情、商品详情、审批详情等对象信息页面。它应帮助用户理解对象全貌、查看关键记录并执行与对象相关的操作。

### 页面结构说明

页面组成：

* 页面标题区：展示对象名称、状态、关键标识和页面级操作。
* 摘要区：展示对象最关键的身份信息、核心指标或当前状态。
* 信息分组区：按业务主题展示基础信息、扩展信息、关联信息和备注信息。
* 记录区：展示时间线、操作记录、审批记录、沟通记录或变更记录。
* 操作区域：承载编辑、提交、审批、删除、导出等对象级操作。

推荐布局：

* 先展示身份与状态，再展示分组信息。
* 信息分组应按照业务理解组织，而不是按照数据库字段顺序排列。
* 长详情页应提供清晰分段，必要时使用锚点或标签页组织。

常见区域：

* 对象摘要
* 基础信息
* 业务信息
* 关联数据
* 历史记录
* 操作区

### 推荐组件

PageShell、Breadcrumb、PageActions、Card、DescriptionList、Statistic、StatusBadge、Tag、Tabs、AnchorNav、Timeline、ActivityFeed、Table、CommentThread、DocumentViewer、FileManager、Button、MoreActions、Drawer、Modal。

### 禁止事项

* 禁止超长无分组详情。
* 禁止把所有字段平铺成单一信息流。
* 禁止让低频操作占据主要视觉位置。
* 禁止为了装饰添加无业务意义卡片。
* 禁止隐藏对象状态、负责人和关键时间。
* 禁止详情页与列表页风格割裂。

---

## FormPage

### 用途

FormPage 用于新建、编辑、提交等业务录入流程。它应帮助用户高效、准确地完成信息填写，并清楚理解当前表单的业务目标。

### 页面结构说明

页面组成：

* 页面标题区：展示表单目标、上下文来源和页面级说明。
* 表单主体区：承载主要字段、字段说明和校验反馈。
* 分组区：按业务主题拆分复杂表单。
* 辅助区：展示填写说明、关联信息、预览或风险提示。
* 操作区域：承载保存、提交、取消、重置、上一步、下一步等操作。

推荐布局：

* 简单表单使用单列或清晰分组。
* 复杂表单按业务主题分段，避免一次性暴露过多字段。
* 关键操作应固定在用户容易找到的位置。

分组原则：

* 按业务含义分组，不按技术字段来源分组。
* 必填与高频字段优先。
* 风险、权限、金额、时间等敏感信息应有明确说明。
* 长流程可使用步骤结构组织。

### 推荐组件

PageShell、PageActions、Form、FormSection、FormItem、ValidationMessage、Input、TextArea、NumberInput、Select、MultiSelect、DatePicker、DateRangePicker、Upload、TreeSelect、Cascader、Stepper、Alert、StickyActions、Button、Dialog、Result。

### 禁止事项

* 禁止把复杂表单做成无分组长页面。
* 禁止缺少校验反馈和错误定位。
* 禁止主操作不明确。
* 禁止把说明文字写成大段阅读负担。
* 禁止用弹窗承载过长、过复杂的主流程表单。
* 禁止每个项目自行定义表单排列方式。

---

## SettingPage

### 用途

SettingPage 用于系统设置、用户设置、项目设置等配置类页面。它应帮助用户稳定地查找、理解和修改配置项。

### 页面结构说明

页面组成：

* 页面标题区：展示设置范围、保存状态和关键操作。
* 导航结构：按设置主题组织配置入口。
* 配置内容区：展示当前设置分组下的配置项、说明和操作。
* 辅助说明区：解释配置影响范围、风险和生效方式。
* 操作区域：承载保存、应用、重置、测试连接等配置操作。

推荐布局：

* 左侧或上方提供清晰设置导航，右侧或下方展示配置内容。
* 配置项应按主题和影响范围组织。
* 高风险配置应提供明确提示，不应混在普通配置中。

配置结构：

* 基础设置
* 账号与安全
* 权限与角色
* 通知设置
* 集成配置
* 数据与导入导出
* 系统偏好

### 推荐组件

PageShell、Sidebar、Tabs、AnchorNav、SettingsPanel、SecurityPanel、PermissionPanel、AccessControlPanel、IntegrationPanel、Form、FormSection、FormItem、Switch、Select、Input、Alert、Button、Dialog、Toast。

### 禁止事项

* 禁止把所有配置放在一个无导航长页面。
* 禁止设置项命名随项目变化而失去一致性。
* 禁止隐藏高风险配置的影响说明。
* 禁止把保存、重置、测试等操作混放到难以识别的位置。
* 禁止使用营销化或装饰化布局。
* 禁止通过品牌色大面积强调设置页面。

---

## LoginPage

### 用途

LoginPage 用于登录、注册、忘记密码等身份入口。它应提供清晰、可信、稳定的品牌入口，同时保持表单操作简单直接。

### 页面结构说明

页面组成：

* 品牌展示区：展示 MEIMEIJIA、产品名称或品牌标识。
* 登录区：承载账号、密码、验证码、登录操作和辅助入口。
* 辅助入口区：承载注册、忘记密码、切换登录方式、协议说明等内容。
* 状态反馈区：展示错误、加载、安全提醒和结果反馈。

推荐布局：

* 品牌展示与登录表单应保持清晰分区。
* 登录区应优先服务快速完成身份验证。
* 注册和忘记密码可以共享同类结构，但不应改变整体视觉语言。

允许品牌色出现的位置：

* Logo
* BrandMark
* 品牌名称
* 品牌强调文字
* 主操作按钮中的品牌强调
* 登录页局部品牌识别元素

品牌色不应用于：

* 整页背景
* 大面积装饰区域
* 表单背景
* 输入区域背景
* 炫酷渐变或发光效果

### 推荐组件

Logo、BrandMark、Heading、Text、Form、FormItem、Input、PasswordInput、Button、Link、Checkbox、Alert、LoadingIndicator、Toast、Result。

### 禁止事项

* 禁止大面积品牌红背景。
* 禁止把登录页做成营销落地页。
* 禁止使用炫酷背景、复杂插画或强装饰视觉。
* 禁止弱化登录表单的可读性。
* 禁止隐藏错误提示。
* 禁止不同项目使用不同登录页风格。

---

## WorkbenchPage

### 用途

WorkbenchPage 用于个人工作台，覆盖待办、消息、快捷入口和我的任务。它应帮助用户从个人视角快速进入当天最重要的工作。

### 页面结构说明

页面组成：

* 个人概览区：展示用户身份、当前组织、角色和工作状态。
* 待办区：展示审批、任务、工单、提醒等待处理事项。
* 消息区：展示系统通知、业务消息和协作消息。
* 快捷入口区：展示高频应用、常用功能和最近访问。
* 我的任务区：展示个人任务、负责事项和跟进事项。

推荐布局：

* 待办和消息优先级高于装饰性内容。
* 快捷入口应保持克制，只展示高频入口。
* 个人工作台应比 DashboardPage 更偏个人行动，而不是全局经营分析。

推荐模块：

* 我的待办
* 我的消息
* 我的任务
* 快捷入口
* 最近访问
* 关注事项

### 推荐组件

Workbench、PageShell、OrganizationSwitcher、TodoList、TaskBoard、List、MessageList、NotificationCenter、ApplicationLauncher、QuickSwitcher、ActivityFeed、Card、Badge、Counter、Avatar、Button、IconButton。

### 禁止事项

* 禁止把个人工作台做成公司宣传页。
* 禁止入口数量过多导致无法快速扫描。
* 禁止待办和消息被低价值内容挤压。
* 禁止无意义卡片堆砌。
* 禁止与 DashboardPage 混淆职责。
* 禁止每个项目自行定义工作台结构。

---

## ReportPage

### 用途

ReportPage 用于财务报表、经营报表和数据分析。它应支持用户筛选数据、阅读指标、查看图表并追溯明细。

### 页面结构说明

页面组成：

* 页面标题区：展示报表名称、统计范围、更新时间和导出操作。
* 筛选区：承载时间、组织、门店、分类、状态等分析条件。
* 指标区：展示核心指标、同比环比、异常变化和汇总结果。
* 图表区：展示趋势、对比、构成和分布。
* 明细区：展示可追溯的数据明细或业务记录。

推荐布局：

* 筛选区位于报表内容上方。
* 指标区用于建立结论，图表区用于解释变化，明细区用于追溯数据。
* 报表页面应保持高信息密度，但不应牺牲阅读顺序。

常见区域：

* 筛选区
* 指标区
* 图表区
* 明细区
* 导出区
* 数据说明区

### 推荐组件

PageShell、PageActions、Form、DateRangePicker、Select、MultiSelect、QueryBuilder、MetricCard、Statistic、Chart、LineChart、BarChart、PieChart、FunnelChart、Table、DataGrid、ExportPanel、ReportBuilder、Alert、EmptyState、LoadingState。

### 禁止事项

* 禁止只展示图表而缺少明细追溯。
* 禁止筛选条件分散在多个不一致区域。
* 禁止图表为了炫酷牺牲可读性。
* 禁止用大面积品牌色表达数据。
* 禁止隐藏数据更新时间和统计范围。
* 禁止报表页变成装饰型 Dashboard。

---

## ApprovalPage

### 用途

ApprovalPage 用于 OA 审批、流程审批和工单审批。它应帮助审批人快速理解申请内容、流程进展、风险信息并完成审批操作。

### 页面结构说明

页面组成：

* 审批标题区：展示审批标题、当前状态、申请人、申请时间和关键操作。
* 审批信息区：展示申请内容、业务字段、金额、附件和补充说明。
* 流程信息区：展示当前节点、审批流、处理人和历史记录。
* 沟通记录区：展示评论、补充说明和协作讨论。
* 操作区域：承载同意、拒绝、转交、撤回、加签等审批操作。

推荐布局：

* 审批信息应位于主阅读区域，流程信息与操作区域保持可见或易访问。
* 高风险信息应明确提示。
* 审批操作应集中呈现，不应分散到多个区域。

常见区域：

* 审批摘要
* 申请信息
* 附件信息
* 流程记录
* 评论讨论
* 审批操作

### 推荐组件

PageShell、PageActions、ApprovalFlow、Stepper、Timeline、DescriptionList、StatusBadge、Alert、DocumentViewer、FileManager、CommentThread、Form、TextArea、Button、Dialog、Modal、StickyActions、Toast、Result。

### 禁止事项

* 禁止审批操作位置不明确。
* 禁止流程信息缺失或难以理解。
* 禁止把审批内容拆散到无关卡片中。
* 禁止隐藏申请人、状态、时间和关键金额。
* 禁止用装饰性视觉弱化审批风险。
* 禁止审批页与详情页、表单页规则冲突。

---

## ChatPage

### 用途

ChatPage 用于 MeiChat、客服系统和内部沟通。它应支持会话浏览、消息阅读、消息输入、对象关联和协作处理。

### 页面结构说明

页面组成：

* 会话列表：展示会话、联系人、群组、未读数量和会话状态。
* 消息区域：展示当前会话消息、时间分隔、发送人、附件和系统提示。
* 输入区域：承载文本输入、附件、表情、快捷回复或业务动作。
* 会话信息区：展示联系人信息、客户信息、关联对象、历史记录或快捷操作。
* 搜索与筛选区：支持查找会话、联系人和消息内容。

推荐布局：

* 会话列表、消息区域、输入区域是核心结构。
* 客服或业务沟通场景可加入右侧会话信息区。
* 消息阅读与输入应稳定，不应被过多装饰干扰。

常见区域：

* 会话列表
* 消息区域
* 输入区域
* 会话信息
* 联系人信息
* 附件与记录

### 推荐组件

WorkspaceShell、SplitPane、ResizablePane、MessageList、ConversationPanel、ContactList、CommentThread、TextArea、Upload、FilePicker、Button、IconButton、SearchInput、Badge、Counter、Avatar、StatusDot、Drawer、Notification。

### 禁止事项

* 禁止消息区域被装饰背景干扰。
* 禁止输入区域不稳定或难以找到。
* 禁止会话列表信息密度过低。
* 禁止未读、在线状态和会话状态表达不清。
* 禁止把聊天页做成社交娱乐风格。
* 禁止客服业务信息与消息内容混乱交叠。

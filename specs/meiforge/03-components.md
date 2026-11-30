<!DOCTYPE html>
<html lang="zh-CN">

<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>美美佳 组件库 - 核心规范</title>
    <!-- Font Awesome 6 -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css" />
</head>
<style>
    /* 
    需要额外引入图标库
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css" />
 */


    /* ============================================================
       CSS 变量与重置（对齐 DESIGN.md）
       ============================================================ */
    :root {
        /* 品牌主色（仅用于强调） */
        --color-primary: #C4181F;
        --color-primary-hover: #A3141A;
        --color-primary-active: #8B1015;
        /* 语义色（保留常见色，但趋于中性） */
        --color-success: #2D9B4E;
        --color-warning: #D68A1C;
        --color-error: #C62828;
        --color-info: #2B6FB6;
        /* 中性色（Light Theme） */
        --color-text: #212529;
        --color-text-secondary: #495057;
        --color-text-light: #868E96;
        --color-bg: #F8F9FA;
        --color-bg-white: #FFFFFF;
        --color-border: #DEE2E6;
        /* 阴影（按规范） */
        --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.08);
        --shadow-md: 0 4px 12px rgba(0, 0, 0, 0.12);
        --shadow-lg: 0 8px 24px rgba(0, 0, 0, 0.16);
        /* 尺寸 */
        --sidebar-width: 240px;
        --header-height: 56px;
        /* 圆角（按规范） */
        --radius: 6px;
        /* 按钮、输入框、下拉框 */
        --radius-sm: 4px;
        --radius-lg: 12px;
        /* 抽屉、弹窗 */
        --radius-card: 8px;
        /* 卡片 */
        /* 字体 */
        --font-family: 'Inter', 'MiSans', 'Microsoft YaHei', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;
        --transition: 0.2s ease;
    }

    * {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
    }

    body {
        font-family: var(--font-family);
        background: var(--color-bg);
        color: var(--color-text);
        line-height: 1.6;
        display: flex;
        height: 100vh;
        overflow: hidden;
    }

    /* ============================================================
       滚动条样式
       ============================================================ */
    ::-webkit-scrollbar {
        width: 6px;
        height: 6px;
    }

    ::-webkit-scrollbar-track {
        background: transparent;
    }

    ::-webkit-scrollbar-thumb {
        background: #CED4DA;
        border-radius: 3px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: #ADB5BD;
    }

    /* ============================================================
       应用外壳 — 侧边栏（中性深色，无品牌红背景）
       ============================================================ */
    .app-sidebar {
        width: var(--sidebar-width);
        height: 100vh;
        background: #212529;
        /* Gray 900 */
        color: #DEE2E6;
        display: flex;
        flex-direction: column;
        flex-shrink: 0;
        position: sticky;
        top: 0;
        overflow-y: auto;
        z-index: 100;
        border-right: 1px solid #343A40;
    }

    .app-sidebar .brand {
        padding: 16px 20px;
        font-size: 20px;
        font-weight: 700;
        letter-spacing: 0.5px;
        color: #FFFFFF;
        border-bottom: 1px solid #343A40;
        display: flex;
        align-items: center;
        gap: 10px;
        min-height: var(--header-height);
    }

    .app-sidebar .brand i {
        color: var(--color-primary);
        /* 品牌红仅用于图标 */
        font-size: 22px;
    }

    .app-sidebar .brand span {
        color: #FFFFFF;
        /* 文字白色，无渐变 */
    }

    .sidebar-nav {
        padding: 12px 0 40px;
        flex: 1;
        overflow-y: auto;
    }

    .sidebar-nav .nav-label {
        padding: 12px 20px 6px;
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: #868E96;
        font-weight: 600;
    }

    .sidebar-nav a {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 8px 20px;
        color: #CED4DA;
        text-decoration: none;
        font-size: 14px;
        border-left: 3px solid transparent;
        transition: var(--transition);
        cursor: pointer;
        border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
    }

    .sidebar-nav a:hover {
        background: rgba(255, 255, 255, 0.05);
        color: #FFFFFF;
        border-left-color: var(--color-primary);
    }

    .sidebar-nav a.active {
        background: rgba(196, 24, 31, 0.15);
        color: #FFFFFF;
        border-left-color: var(--color-primary);
    }

    .sidebar-nav a.active i {
        color: var(--color-primary);
    }

    .sidebar-nav a i {
        width: 18px;
        font-size: 14px;
        color: #868E96;
        transition: var(--transition);
    }

    .sidebar-nav a:hover i {
        color: #ADB5BD;
    }

    /* ============================================================
       应用外壳 — 顶部导航
       ============================================================ */
    .app-header {
        height: var(--header-height);
        background: var(--color-bg-white);
        border-bottom: 1px solid var(--color-border);
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 32px;
        flex-shrink: 0;
        position: sticky;
        top: 0;
        z-index: 50;
    }

    .app-header .page-title {
        font-size: 18px;
        font-weight: 600;
        color: var(--color-text);
    }

    .app-header .page-title small {
        font-weight: 400;
        font-size: 13px;
        color: var(--color-text-secondary);
        margin-left: 12px;
    }

    .app-header .header-actions {
        display: flex;
        align-items: center;
        gap: 16px;
    }

    .app-header .header-actions .avatar {
        width: 32px;
        height: 32px;
        border-radius: 50%;
        background: var(--color-primary);
        color: #fff;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 600;
        font-size: 14px;
    }

    /* ============================================================
       应用外壳 — 主内容区（滚动容器）
       ============================================================ */
    .app-content {
        flex: 1;
        overflow-y: auto;
        padding: 32px 40px 80px;
        background: var(--color-bg);
        scroll-behavior: smooth;
    }

    .app-content .section-title {
        font-size: 24px;
        font-weight: 700;
        margin-bottom: 6px;
        color: var(--color-text);
    }

    .app-content .section-desc {
        color: var(--color-text-secondary);
        font-size: 14px;
        margin-bottom: 28px;
        border-bottom: 1px solid var(--color-border);
        padding-bottom: 16px;
    }

    /* ============================================================
       组件展示区块（圆角：卡片 8px）
       ============================================================ */
    .component-block {
        background: var(--color-bg-white);
        border-radius: var(--radius-card);
        border: 1px solid var(--color-border);
        padding: 24px 28px;
        margin-bottom: 36px;
        box-shadow: var(--shadow-sm);
        transition: box-shadow 0.2s;
        position: relative;
        scroll-margin-top: 80px;
    }

    .component-block:hover {
        box-shadow: var(--shadow-md);
    }

    .component-block .comp-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 16px;
        flex-wrap: wrap;
        gap: 8px;
    }

    .component-block .comp-header h3 {
        font-size: 18px;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 10px;
    }

    .component-block .comp-header h3 .comp-id {
        font-size: 12px;
        font-weight: 400;
        color: var(--color-text-light);
        background: var(--color-bg);
        padding: 0 12px;
        border-radius: 20px;
        line-height: 24px;
    }

    .component-block .comp-header .comp-desc {
        font-size: 14px;
        color: var(--color-text-secondary);
    }

    .component-block .comp-body {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 16px 24px;
        padding: 8px 0 4px;
    }

    .component-block .comp-body .variant-label {
        font-size: 12px;
        color: var(--color-text-light);
        font-weight: 500;
        letter-spacing: 0.3px;
        margin-right: 4px;
        min-width: 40px;
    }

    .component-block .comp-body .group {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 12px 20px;
    }

    .component-block .comp-body .divider {
        width: 1px;
        height: 32px;
        background: var(--color-border);
        flex-shrink: 0;
    }

    /* ---- 复制按钮 ---- */
    .copy-btn {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: var(--color-bg);
        border: 1px solid var(--color-border);
        border-radius: var(--radius);
        padding: 4px 12px;
        font-size: 12px;
        color: var(--color-text-secondary);
        cursor: pointer;
        transition: var(--transition);
        font-family: inherit;
        line-height: 26px;
        height: 32px;
    }

    .copy-btn:hover {
        background: var(--color-primary);
        color: #fff;
        border-color: var(--color-primary);
    }

    .copy-btn.copied {
        background: var(--color-success);
        color: #fff;
        border-color: var(--color-success);
    }

    /* ============================================================
       组件：按钮（圆角 6px）
       ============================================================ */
    .btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 6px;
        font-family: inherit;
        font-weight: 500;
        border: none;
        border-radius: var(--radius);
        cursor: pointer;
        transition: background var(--transition), transform 0.1s, box-shadow var(--transition);
        text-decoration: none;
        line-height: 1;
        white-space: nowrap;
    }

    .btn:active {
        transform: scale(0.97);
    }

    .btn:disabled,
    .btn.disabled {
        opacity: 0.5;
        pointer-events: none;
        cursor: not-allowed;
    }

    .btn-sm {
        padding: 6px 14px;
        font-size: 13px;
        height: 32px;
    }

    .btn-md {
        padding: 8px 20px;
        font-size: 14px;
        height: 40px;
    }

    .btn-lg {
        padding: 10px 28px;
        font-size: 16px;
        height: 48px;
    }

    .btn-primary {
        background: var(--color-primary);
        color: #fff;
    }

    .btn-primary:hover {
        background: var(--color-primary-hover);
    }

    .btn-primary:active {
        background: var(--color-primary-active);
    }

    .btn-success {
        background: var(--color-success);
        color: #fff;
    }

    .btn-success:hover {
        background: #1E7E34;
    }

    .btn-warning {
        background: var(--color-warning);
        color: #fff;
    }

    .btn-warning:hover {
        background: #B57514;
    }

    .btn-error {
        background: var(--color-error);
        color: #fff;
    }

    .btn-error:hover {
        background: #A51D1D;
    }

    .btn-outline {
        background: transparent;
        color: var(--color-text);
        border: 1.5px solid var(--color-border);
    }

    .btn-outline:hover {
        background: var(--color-bg);
        border-color: #CED4DA;
    }

    .btn-ghost {
        background: transparent;
        color: var(--color-text-secondary);
    }

    .btn-ghost:hover {
        background: var(--color-bg);
        color: var(--color-text);
    }

    .btn .spinner {
        display: inline-block;
        width: 16px;
        height: 16px;
        border: 2px solid rgba(255, 255, 255, 0.3);
        border-top-color: #fff;
        border-radius: 50%;
        animation: spin 0.7s linear infinite;
    }

    @keyframes spin {
        to {
            transform: rotate(360deg);
        }
    }

    /* ============================================================
       组件：图标按钮
       ============================================================ */
    .icon-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        border: none;
        background: transparent;
        border-radius: var(--radius);
        cursor: pointer;
        color: var(--color-text-secondary);
        transition: background var(--transition), color var(--transition), transform 0.1s;
        line-height: 1;
    }

    .icon-btn:hover {
        background: var(--color-bg);
        color: var(--color-text);
    }

    .icon-btn:active {
        transform: scale(0.92);
    }

    .icon-btn:disabled,
    .icon-btn.disabled {
        opacity: 0.4;
        pointer-events: none;
    }

    .icon-btn-sm {
        width: 32px;
        height: 32px;
        font-size: 16px;
    }

    .icon-btn-md {
        width: 40px;
        height: 40px;
        font-size: 20px;
    }

    /* ============================================================
       组件：输入框（圆角 6px）
       ============================================================ */
    .input {
        font-family: inherit;
        border: 1.5px solid var(--color-border);
        border-radius: var(--radius);
        padding: 0 14px;
        font-size: 14px;
        color: var(--color-text);
        background: var(--color-bg-white);
        transition: border-color var(--transition), box-shadow var(--transition);
        outline: none;
        width: 200px;
        height: 36px;
    }

    .input:focus {
        border-color: var(--color-primary);
        box-shadow: 0 0 0 3px rgba(196, 24, 31, 0.12);
    }

    .input.error {
        border-color: var(--color-error);
    }

    .input.error:focus {
        box-shadow: 0 0 0 3px rgba(198, 40, 40, 0.12);
    }

    .input:disabled {
        background: #F1F3F5;
        cursor: not-allowed;
        opacity: 0.7;
    }

    .input-sm {
        height: 30px;
        font-size: 13px;
        padding: 0 10px;
        width: 160px;
    }

    .input-lg {
        height: 44px;
        font-size: 16px;
        padding: 0 18px;
        width: 240px;
    }

    /* ============================================================
       组件：多行文本框
       ============================================================ */
    .textarea {
        font-family: inherit;
        border: 1.5px solid var(--color-border);
        border-radius: var(--radius);
        padding: 10px 14px;
        font-size: 14px;
        color: var(--color-text);
        background: var(--color-bg-white);
        transition: border-color var(--transition), box-shadow var(--transition);
        outline: none;
        resize: vertical;
        width: 260px;
        min-height: 72px;
    }

    .textarea:focus {
        border-color: var(--color-primary);
        box-shadow: 0 0 0 3px rgba(196, 24, 31, 0.12);
    }

    .textarea.error {
        border-color: var(--color-error);
    }

    .textarea.error:focus {
        box-shadow: 0 0 0 3px rgba(198, 40, 40, 0.12);
    }

    .textarea:disabled {
        background: #F1F3F5;
        cursor: not-allowed;
        opacity: 0.7;
    }

    /* ============================================================
       组件：下拉选择
       ============================================================ */
    .select {
        font-family: inherit;
        border: 1.5px solid var(--color-border);
        border-radius: var(--radius);
        padding: 0 32px 0 14px;
        font-size: 14px;
        color: var(--color-text);
        background: var(--color-bg-white) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%23495057' d='M6 8L1 3h10z'/%3E%3C/svg%3E")no-repeat right 12px center;
        appearance: none;
        cursor: pointer;
        transition: border-color var(--transition), box-shadow var(--transition);
        outline: none;
        height: 36px;
        width: 180px;
    }

    .select:focus {
        border-color: var(--color-primary);
        box-shadow: 0 0 0 3px rgba(196, 24, 31, 0.12);
    }

    .select:disabled {
        background-color: #F1F3F5;
        cursor: not-allowed;
        opacity: 0.7;
    }

    /* ============================================================
       组件：复选框 / 单选框 / 开关
       ============================================================ */
    .checkbox-wrapper,
    .radio-wrapper {
        display: flex;
        align-items: center;
        gap: 8px;
        cursor: pointer;
        font-size: 14px;
        color: var(--color-text);
    }

    .checkbox-wrapper input[type="checkbox"],
    .radio-wrapper input[type="radio"] {
        width: 18px;
        height: 18px;
        accent-color: var(--color-primary);
        cursor: pointer;
        flex-shrink: 0;
    }

    .checkbox-wrapper input:disabled,
    .radio-wrapper input:disabled {
        opacity: 0.5;
        cursor: not-allowed;
    }

    .switch {
        position: relative;
        width: 44px;
        height: 24px;
        flex-shrink: 0;
        cursor: pointer;
    }

    .switch input {
        opacity: 0;
        width: 0;
        height: 0;
    }

    .switch .slider {
        position: absolute;
        inset: 0;
        background: #CED4DA;
        border-radius: 12px;
        transition: background var(--transition);
    }

    .switch .slider::before {
        content: "";
        position: absolute;
        height: 18px;
        width: 18px;
        left: 3px;
        bottom: 3px;
        background: #fff;
        border-radius: 50%;
        transition: transform var(--transition);
        box-shadow: 0 1px 4px rgba(0, 0, 0, 0.15);
    }

    .switch input:checked+.slider {
        background: var(--color-primary);
    }

    .switch input:checked+.slider::before {
        transform: translateX(20px);
    }

    .switch input:disabled+.slider {
        opacity: 0.5;
        cursor: not-allowed;
    }

    .switch-label {
        font-size: 14px;
        color: var(--color-text);
    }

    /* ============================================================
       组件：卡片（圆角 8px）
       ============================================================ */
    .card {
        border: 1px solid var(--color-border);
        border-radius: var(--radius-card);
        background: var(--color-bg-white);
        overflow: hidden;
        width: 280px;
        box-shadow: var(--shadow-sm);
    }

    .card .card-header {
        padding: 16px 20px 12px;
        font-weight: 600;
        font-size: 16px;
        border-bottom: 1px solid var(--color-border);
        background: var(--color-bg);
    }

    .card .card-body {
        padding: 20px;
        font-size: 14px;
        color: var(--color-text-secondary);
    }

    .card .card-footer {
        padding: 12px 20px;
        border-top: 1px solid var(--color-border);
        background: var(--color-bg);
        display: flex;
        gap: 8px;
        justify-content: flex-end;
    }

    /* ============================================================
       组件：表格
       ============================================================ */
    .table-wrap {
        width: 100%;
        overflow-x: auto;
        border: 1px solid var(--color-border);
        border-radius: var(--radius-sm);
    }

    .table-wrap table {
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
        text-align: left;
    }

    .table-wrap thead {
        background: var(--color-bg);
        border-bottom: 1px solid var(--color-border);
    }

    .table-wrap th {
        padding: 12px 16px;
        font-weight: 600;
        color: var(--color-text-secondary);
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.4px;
    }

    .table-wrap td {
        padding: 12px 16px;
        border-bottom: 1px solid var(--color-border);
        color: var(--color-text);
    }

    .table-wrap tbody tr:last-child td {
        border-bottom: none;
    }

    .table-wrap tbody tr:hover {
        background: #F8F9FA;
    }

    /* ============================================================
       组件：分页
       ============================================================ */
    .pagination {
        display: flex;
        align-items: center;
        gap: 4px;
        flex-wrap: wrap;
    }

    .pagination .page-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 36px;
        height: 36px;
        border-radius: var(--radius);
        border: 1px solid var(--color-border);
        background: var(--color-bg-white);
        color: var(--color-text-secondary);
        font-size: 14px;
        cursor: pointer;
        transition: var(--transition);
    }

    .pagination .page-btn:hover {
        border-color: var(--color-primary);
        color: var(--color-primary);
    }

    .pagination .page-btn.active {
        background: var(--color-primary);
        border-color: var(--color-primary);
        color: #fff;
    }

    .pagination .page-btn:disabled {
        opacity: 0.4;
        cursor: not-allowed;
    }

    /* ============================================================
       组件：对话框 / 抽屉（圆角 12px）
       ============================================================ */
    .overlay {
        position: fixed;
        inset: 0;
        background: rgba(33, 37, 41, 0.45);
        backdrop-filter: blur(2px);
        display: none;
        align-items: center;
        justify-content: center;
        z-index: 999;
        padding: 20px;
        animation: fadeIn 0.2s ease;
    }

    .overlay.open {
        display: flex;
    }

    @keyframes fadeIn {
        from {
            opacity: 0;
        }

        to {
            opacity: 1;
        }
    }

    @keyframes slideUp {
        from {
            transform: translateY(20px);
            opacity: 0;
        }

        to {
            transform: translateY(0);
            opacity: 1;
        }
    }

    @keyframes slideRight {
        from {
            transform: translateX(100%);
        }

        to {
            transform: translateX(0);
        }
    }

    .dialog {
        background: var(--color-bg-white);
        border-radius: var(--radius-lg);
        max-width: 480px;
        width: 100%;
        box-shadow: var(--shadow-lg);
        animation: slideUp 0.25s ease;
        overflow: hidden;
    }

    .dialog .dialog-header {
        padding: 20px 24px 12px;
        font-size: 18px;
        font-weight: 600;
        border-bottom: 1px solid var(--color-border);
        display: flex;
        align-items: center;
        justify-content: space-between;
    }

    .dialog .dialog-header .close-btn {
        background: none;
        border: none;
        font-size: 20px;
        color: var(--color-text-light);
        cursor: pointer;
        padding: 4px;
        line-height: 1;
    }

    .dialog .dialog-header .close-btn:hover {
        color: var(--color-text);
    }

    .dialog .dialog-body {
        padding: 24px;
        font-size: 14px;
        color: var(--color-text-secondary);
    }

    .dialog .dialog-footer {
        padding: 12px 24px 20px;
        display: flex;
        gap: 10px;
        justify-content: flex-end;
        border-top: 1px solid var(--color-border);
    }

    .drawer {
        position: fixed;
        top: 0;
        right: 0;
        height: 100%;
        width: 380px;
        max-width: 90vw;
        background: var(--color-bg-white);
        box-shadow: -8px 0 40px rgba(0, 0, 0, 0.1);
        animation: slideRight 0.25s ease;
        overflow-y: auto;
        display: flex;
        flex-direction: column;
        z-index: 1000;
        border-radius: var(--radius-lg) 0 0 var(--radius-lg);
    }

    .drawer .drawer-header {
        padding: 20px 24px 12px;
        font-size: 18px;
        font-weight: 600;
        border-bottom: 1px solid var(--color-border);
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-shrink: 0;
    }

    .drawer .drawer-header .close-btn {
        background: none;
        border: none;
        font-size: 20px;
        color: var(--color-text-light);
        cursor: pointer;
        padding: 4px;
        line-height: 1;
    }

    .drawer .drawer-header .close-btn:hover {
        color: var(--color-text);
    }

    .drawer .drawer-body {
        padding: 24px;
        flex: 1;
        font-size: 14px;
        color: var(--color-text-secondary);
    }

    .drawer .drawer-footer {
        padding: 12px 24px 20px;
        border-top: 1px solid var(--color-border);
        display: flex;
        gap: 10px;
        justify-content: flex-end;
        flex-shrink: 0;
    }

    /* ============================================================
       组件：标签页
       ============================================================ */
    .tabs {
        display: flex;
        gap: 0;
        border-bottom: 2px solid var(--color-border);
        width: 100%;
    }

    .tabs .tab-item {
        padding: 10px 20px;
        font-size: 14px;
        font-weight: 500;
        color: var(--color-text-secondary);
        cursor: pointer;
        border-bottom: 2px solid transparent;
        margin-bottom: -2px;
        transition: var(--transition);
        background: none;
        border-top: none;
        border-left: none;
        border-right: none;
        font-family: inherit;
        border-radius: var(--radius) var(--radius) 0 0;
    }

    .tabs .tab-item:hover {
        color: var(--color-text);
    }

    .tabs .tab-item.active {
        color: var(--color-primary);
        border-bottom-color: var(--color-primary);
    }

    .tabs .tab-item:disabled {
        opacity: 0.4;
        cursor: not-allowed;
    }

    .tab-content {
        padding: 20px 0 8px;
        font-size: 14px;
        color: var(--color-text-secondary);
    }

    .tab-content .tab-pane {
        display: none;
    }

    .tab-content .tab-pane.active {
        display: block;
    }

    /* ============================================================
       组件：徽章 / 标签
       ============================================================ */
    .badge {
        display: inline-flex;
        align-items: center;
        padding: 0 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 500;
        line-height: 22px;
        height: 22px;
        white-space: nowrap;
    }

    .badge-success {
        background: #E6F4EA;
        color: #1E7E34;
    }

    .badge-warning {
        background: #FFF3E0;
        color: #B57514;
    }

    .badge-error {
        background: #FDE8E8;
        color: #A51D1D;
    }

    .badge-info {
        background: #E3EEFA;
        color: #1A5A9E;
    }

    .badge-neutral {
        background: #F1F3F5;
        color: #495057;
    }

    .tag {
        display: inline-flex;
        align-items: center;
        padding: 0 12px;
        border-radius: var(--radius);
        font-size: 13px;
        font-weight: 500;
        line-height: 28px;
        height: 28px;
        background: var(--color-bg);
        color: var(--color-text-secondary);
        border: 1px solid var(--color-border);
        white-space: nowrap;
    }

    .tag-primary {
        background: #FDE8E8;
        color: #8B1015;
        border-color: #F5C2C4;
    }

    .tag-success {
        background: #E6F4EA;
        color: #1E7E34;
        border-color: #C2E5D0;
    }

    .tag-error {
        background: #FDE8E8;
        color: #A51D1D;
        border-color: #F5C2C4;
    }

    .tag-warning {
        background: #FFF3E0;
        color: #B57514;
        border-color: #FDE2B8;
    }

    /* ============================================================
       组件：提示
       ============================================================ */
    .alert {
        padding: 14px 18px;
        border-radius: var(--radius);
        font-size: 14px;
        display: flex;
        align-items: flex-start;
        gap: 12px;
        border: 1px solid transparent;
        width: 100%;
        max-width: 480px;
    }

    .alert i {
        font-size: 18px;
        margin-top: 1px;
    }

    .alert-success {
        background: #E6F4EA;
        border-color: #C2E5D0;
        color: #1E7E34;
    }

    .alert-warning {
        background: #FFF3E0;
        border-color: #FDE2B8;
        color: #B57514;
    }

    .alert-error {
        background: #FDE8E8;
        border-color: #F5C2C4;
        color: #A51D1D;
    }

    .alert-info {
        background: #E3EEFA;
        border-color: #C2D9F0;
        color: #1A5A9E;
    }

    /* ============================================================
       组件：加载
       ============================================================ */
    .loading-spinner {
        display: inline-flex;
        align-items: center;
        gap: 10px;
        font-size: 14px;
        color: var(--color-text-secondary);
    }

    .loading-spinner .spinner-dots {
        display: flex;
        gap: 6px;
    }

    .loading-spinner .spinner-dots span {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: var(--color-primary);
        animation: dots 1.2s ease-in-out infinite;
    }

    .loading-spinner .spinner-dots span:nth-child(2) {
        animation-delay: 0.2s;
    }

    .loading-spinner .spinner-dots span:nth-child(3) {
        animation-delay: 0.4s;
    }

    @keyframes dots {

        0%,
        80%,
        100% {
            transform: scale(0.6);
            opacity: 0.4;
        }

        40% {
            transform: scale(1);
            opacity: 1;
        }
    }

    .loading-spinner .spinner-ring {
        width: 28px;
        height: 28px;
        border: 3px solid var(--color-border);
        border-top-color: var(--color-primary);
        border-radius: 50%;
        animation: spin 0.8s linear infinite;
    }

    /* ============================================================
       组件：空状态
       ============================================================ */
    .empty-state {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 40px 20px;
        color: var(--color-text-secondary);
        text-align: center;
    }

    .empty-state i {
        font-size: 56px;
        color: var(--color-border);
        margin-bottom: 16px;
    }

    .empty-state h4 {
        font-size: 18px;
        font-weight: 600;
        color: var(--color-text);
        margin-bottom: 6px;
    }

    .empty-state p {
        font-size: 14px;
        max-width: 280px;
    }

    /* ============================================================
       API 文档表格
       ============================================================ */
    .api-section {
        margin-top: 24px;
        padding-top: 20px;
        border-top: 1px solid var(--color-border);
    }

    .api-section h4 {
        font-size: 15px;
        font-weight: 600;
        color: var(--color-text);
        margin-bottom: 12px;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .api-section h4 i {
        color: var(--color-primary);
    }

    .doc-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
        border-radius: var(--radius-sm);
        overflow: hidden;
        border: 1px solid var(--color-border);
    }

    .doc-table th {
        background: var(--color-bg);
        text-align: left;
        padding: 10px 16px;
        font-weight: 600;
        color: var(--color-text-secondary);
        border-bottom: 1px solid var(--color-border);
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.3px;
    }

    .doc-table td {
        padding: 10px 16px;
        border-bottom: 1px solid var(--color-border);
        color: var(--color-text);
    }

    .doc-table tr:last-child td {
        border-bottom: none;
    }

    .doc-table .prop {
        font-weight: 600;
        color: var(--color-primary);
        font-family: monospace;
        font-size: 13px;
    }

    .doc-table .type {
        color: var(--color-text-secondary);
        font-family: monospace;
        font-size: 12px;
        background: var(--color-bg);
        padding: 2px 8px;
        border-radius: 4px;
        display: inline-block;
    }

    .doc-table .default {
        color: var(--color-text-light);
        font-family: monospace;
        font-size: 12px;
    }

    /* ============================================================
       响应式适配
       ============================================================ */
    @media (max-width: 768px) {
        .app-sidebar {
            width: 60px;
        }

        .app-sidebar .brand span,
        .app-sidebar .nav-label,
        .app-sidebar .badge-count,
        .app-sidebar .sidebar-nav a span:not(.badge-count) {
            display: none;
        }

        .app-sidebar .brand {
            justify-content: center;
            padding: 16px 0;
        }

        .app-sidebar .sidebar-nav a {
            justify-content: center;
            padding: 10px 0;
            border-left: none;
        }

        .app-sidebar .sidebar-nav a i {
            font-size: 18px;
            width: auto;
        }

        .app-content {
            padding: 16px 16px 60px;
        }

        .app-header {
            padding: 0 16px;
        }

        .app-header .page-title small {
            display: none;
        }

        .component-block {
            padding: 16px;
        }

        .component-block .comp-body {
            gap: 12px;
        }

        .dialog {
            max-width: 100%;
            margin: 16px;
        }

        .drawer {
            width: 100%;
            max-width: 100%;
            border-radius: var(--radius-lg) var(--radius-lg) 0 0;
        }

        .doc-table {
            font-size: 12px;
        }

        .doc-table th,
        .doc-table td {
            padding: 8px 10px;
        }
    }

    @media (max-width: 480px) {
        .app-sidebar {
            width: 48px;
        }

        .app-sidebar .brand {
            font-size: 16px;
            padding: 12px 0;
        }

        .app-sidebar .brand i {
            font-size: 18px;
        }

        .component-block .comp-header {
            flex-direction: column;
            align-items: flex-start;
        }

        .component-block .comp-header .comp-desc {
            font-size: 12px;
        }
    }

    .appshell-demo-note {
        font-size: 13px;
        color: var(--color-text-light);
        background: var(--color-bg);
        padding: 10px 16px;
        border-radius: var(--radius);
        margin-top: 12px;
        border: 1px dashed var(--color-border);
    }

    .appshell-demo-note code {
        background: #E9ECEF;
        padding: 1px 8px;
        border-radius: 4px;
        font-size: 12px;
        color: var(--color-text);
    }
</style>

<body>

    <!-- ============================================================
    应用外壳 — 侧边栏（中性深色）
    ============================================================ -->
    <aside class="app-sidebar" id="appSidebar">
        <div class="brand">
            <i class="fas fa-cube"></i>
            <span>美美佳</span>
        </div>
        <nav class="sidebar-nav">
            <div class="nav-label">组件导航</div>
            <a href="#comp-button" data-target="comp-button"><i class="fas fa-square"></i> 按钮</a>
            <a href="#comp-iconbutton" data-target="comp-iconbutton"><i class="fas fa-icons"></i> 图标按钮</a>
            <a href="#comp-input" data-target="comp-input"><i class="fas fa-pen"></i> 输入框</a>
            <a href="#comp-textarea" data-target="comp-textarea"><i class="fas fa-align-left"></i> 多行文本</a>
            <a href="#comp-select" data-target="comp-select"><i class="fas fa-chevron-down"></i> 下拉选择</a>
            <a href="#comp-checkbox" data-target="comp-checkbox"><i class="fas fa-check-square"></i> 多选</a>
            <a href="#comp-radio" data-target="comp-radio"><i class="fas fa-circle"></i> 单选</a>
            <a href="#comp-switch" data-target="comp-switch"><i class="fas fa-toggle-on"></i> 开关</a>
            <a href="#comp-card" data-target="comp-card"><i class="fas fa-credit-card"></i> 卡片</a>
            <a href="#comp-table" data-target="comp-table"><i class="fas fa-table"></i> 表格</a>
            <a href="#comp-pagination" data-target="comp-pagination"><i class="fas fa-ellipsis-h"></i> 分页</a>
            <a href="#comp-dialog" data-target="comp-dialog"><i class="fas fa-window-maximize"></i> 对话框</a>
            <a href="#comp-drawer" data-target="comp-drawer"><i class="fas fa-chevron-left"></i> 抽屉</a>
            <a href="#comp-tabs" data-target="comp-tabs"><i class="fas fa-folder-open"></i> 标签页</a>
            <a href="#comp-badge" data-target="comp-badge"><i class="fas fa-tag"></i> 徽章</a>
            <a href="#comp-tag" data-target="comp-tag"><i class="fas fa-hashtag"></i> 标签</a>
            <a href="#comp-alert" data-target="comp-alert"><i class="fas fa-bell"></i> 提示</a>
            <a href="#comp-loading" data-target="comp-loading"><i class="fas fa-spinner"></i> 加载</a>
            <a href="#comp-empty" data-target="comp-empty"><i class="fas fa-inbox"></i> 空状态</a>
            <a href="#comp-appshell" data-target="comp-appshell"><i class="fas fa-layer-group"></i> 应用框架</a>
        </nav>
    </aside>

    <!-- ============================================================
    应用外壳 — 主区域
    ============================================================ -->
    <div class="app-main" style="flex:1;display:flex;flex-direction:column;min-width:0;">

        <!-- 顶部导航 -->
        <header class="app-header">
            <div class="page-title">
                核心组件库
                <small>圆角规范 · 一键复制 · API 文档</small>
            </div>
            <div class="header-actions">
                <button class="icon-btn icon-btn-sm" title="搜索" style="font-size:18px;">
                    <i class="fas fa-search"></i>
                </button>
                <button class="icon-btn icon-btn-sm" title="通知" style="font-size:18px;">
                    <i class="fas fa-bell"></i>
                </button>
                <div class="avatar">美</div>
            </div>
        </header>

        <!-- 内容区（滚动容器） -->
        <main class="app-content" id="appContent">

            <!-- ============================================================
            组件：按钮
            ============================================================ -->
            <section id="comp-button" class="component-block"
                data-code='<button class="btn btn-primary btn-md">主要按钮</button>'>
                <div class="comp-header">
                    <h3>01 按钮 <span class="comp-id">触发操作</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">尺寸 · 状态 · 场景</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <div class="group">
                        <span class="variant-label">尺寸</span>
                        <button class="btn btn-primary btn-sm">小号</button>
                        <button class="btn btn-primary btn-md">中号</button>
                        <button class="btn btn-primary btn-lg">大号</button>
                    </div>
                    <div class="divider"></div>
                    <div class="group">
                        <span class="variant-label">状态</span>
                        <button class="btn btn-primary btn-md">默认</button>
                        <button class="btn btn-primary btn-md" style="background:#A3141A;">悬停</button>
                        <button class="btn btn-primary btn-md" style="background:#8B1015;">激活</button>
                        <button class="btn btn-primary btn-md disabled">禁用</button>
                        <button class="btn btn-primary btn-md"><span class="spinner"></span> 加载中</button>
                    </div>
                    <div class="divider"></div>
                    <div class="group">
                        <span class="variant-label">场景</span>
                        <button class="btn btn-primary btn-md"><i class="fas fa-save"></i> 保存</button>
                        <button class="btn btn-success btn-md"><i class="fas fa-check"></i> 提交</button>
                        <button class="btn btn-primary btn-md"><i class="fas fa-check-circle"></i> 确认</button>
                        <button class="btn btn-error btn-md"><i class="fas fa-trash"></i> 删除</button>
                        <button class="btn btn-outline btn-md"><i class="fas fa-download"></i> 导出</button>
                    </div>
                </div>
                <!-- API 文档 -->
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">size</td>
                                <td>按钮尺寸</td>
                                <td><span class="type">'small' | 'medium' | 'large'</span></td>
                                <td class="default">'medium'</td>
                            </tr>
                            <tr>
                                <td class="prop">type</td>
                                <td>按钮类型</td>
                                <td><span class="type">'primary' | 'success' | 'warning' | 'error' | 'outline' |
                                        'ghost'</span></td>
                                <td class="default">'primary'</td>
                            </tr>
                            <tr>
                                <td class="prop">disabled</td>
                                <td>是否禁用</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">loading</td>
                                <td>加载状态</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：图标按钮
            ============================================================ -->
            <section id="comp-iconbutton" class="component-block"
                data-code='<button class="icon-btn icon-btn-md"><i class="fas fa-pen"></i></button>'>
                <div class="comp-header">
                    <h3>02 图标按钮 <span class="comp-id">图标操作按钮</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">尺寸 · 状态 · 场景</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <div class="group">
                        <span class="variant-label">尺寸</span>
                        <button class="icon-btn icon-btn-sm"><i class="fas fa-pen"></i></button>
                        <button class="icon-btn icon-btn-md"><i class="fas fa-pen"></i></button>
                    </div>
                    <div class="divider"></div>
                    <div class="group">
                        <span class="variant-label">状态</span>
                        <button class="icon-btn icon-btn-md"><i class="fas fa-pen"></i></button>
                        <button class="icon-btn icon-btn-md"
                            style="background:var(--color-bg);color:var(--color-text);"><i
                                class="fas fa-pen"></i></button>
                        <button class="icon-btn icon-btn-md disabled"><i class="fas fa-pen"></i></button>
                    </div>
                    <div class="divider"></div>
                    <div class="group">
                        <span class="variant-label">场景</span>
                        <button class="icon-btn icon-btn-md"><i class="fas fa-edit"></i></button>
                        <button class="icon-btn icon-btn-md" style="color:var(--color-error);"><i
                                class="fas fa-trash"></i></button>
                        <button class="icon-btn icon-btn-md"><i class="fas fa-ellipsis-v"></i></button>
                        <button class="icon-btn icon-btn-md"><i class="fas fa-sync-alt"></i></button>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">size</td>
                                <td>图标按钮尺寸</td>
                                <td><span class="type">'small' | 'medium'</span></td>
                                <td class="default">'medium'</td>
                            </tr>
                            <tr>
                                <td class="prop">disabled</td>
                                <td>是否禁用</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">icon</td>
                                <td>图标名称 (FontAwesome)</td>
                                <td><span class="type">string</span></td>
                                <td class="default">—</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：输入框
            ============================================================ -->
            <section id="comp-input" class="component-block" data-code='<input class="input" placeholder="请输入内容" />'>
                <div class="comp-header">
                    <h3>03 输入框 <span class="comp-id">单行文本输入</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">尺寸 · 状态 · 场景</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <div class="group">
                        <span class="variant-label">尺寸</span>
                        <input class="input input-sm" placeholder="小号" />
                        <input class="input" placeholder="中号" />
                        <input class="input input-lg" placeholder="大号" />
                    </div>
                    <div class="divider"></div>
                    <div class="group">
                        <span class="variant-label">状态</span>
                        <input class="input" placeholder="默认" />
                        <input class="input" placeholder="聚焦" value="已聚焦" />
                        <input class="input error" placeholder="错误" value="错误状态" />
                        <input class="input" placeholder="禁用" disabled value="不可用" />
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">size</td>
                                <td>输入框尺寸</td>
                                <td><span class="type">'small' | 'medium' | 'large'</span></td>
                                <td class="default">'medium'</td>
                            </tr>
                            <tr>
                                <td class="prop">placeholder</td>
                                <td>占位文本</td>
                                <td><span class="type">string</span></td>
                                <td class="default">—</td>
                            </tr>
                            <tr>
                                <td class="prop">disabled</td>
                                <td>是否禁用</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">error</td>
                                <td>错误状态</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：多行文本
            ============================================================ -->
            <section id="comp-textarea" class="component-block"
                data-code='<textarea class="textarea" placeholder="请输入多行文本"></textarea>'>
                <div class="comp-header">
                    <h3>04 多行文本 <span class="comp-id">多行文本输入</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">状态 · 场景</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <div class="group">
                        <span class="variant-label">状态</span>
                        <textarea class="textarea" placeholder="默认">默认文本</textarea>
                        <textarea class="textarea" placeholder="聚焦">已聚焦状态</textarea>
                        <textarea class="textarea error" placeholder="错误">错误状态</textarea>
                        <textarea class="textarea" placeholder="禁用" disabled>不可编辑</textarea>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">placeholder</td>
                                <td>占位文本</td>
                                <td><span class="type">string</span></td>
                                <td class="default">—</td>
                            </tr>
                            <tr>
                                <td class="prop">disabled</td>
                                <td>是否禁用</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">rows</td>
                                <td>行数 (最小高度)</td>
                                <td><span class="type">number</span></td>
                                <td class="default">3</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：下拉选择
            ============================================================ -->
            <section id="comp-select" class="component-block"
                data-code='<select class="select"><option>选项一</option><option>选项二</option></select>'>
                <div class="comp-header">
                    <h3>05 下拉选择 <span class="comp-id">下拉选择</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">状态 · 场景</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <div class="group">
                        <span class="variant-label">状态</span>
                        <select class="select">
                            <option>默认</option>
                            <option>选项一</option>
                        </select>
                        <select class="select" style="border-color:var(--color-primary);">
                            <option>展开</option>
                            <option selected>已选中</option>
                        </select>
                        <select class="select" disabled>
                            <option>禁用</option>
                        </select>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">disabled</td>
                                <td>是否禁用</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">options</td>
                                <td>选项列表</td>
                                <td><span class="type">Array&lt;{label, value}&gt;</span></td>
                                <td class="default">[]</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：多选
            ============================================================ -->
            <section id="comp-checkbox" class="component-block"
                data-code='<label class="checkbox-wrapper"><input type="checkbox" /> 复选框</label>'>
                <div class="comp-header">
                    <h3>06 多选 <span class="comp-id">多选</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">状态 · 场景</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <div class="group">
                        <span class="variant-label">状态</span>
                        <label class="checkbox-wrapper"><input type="checkbox" checked /> 已选</label>
                        <label class="checkbox-wrapper"><input type="checkbox" /> 未选</label>
                        <label class="checkbox-wrapper"><input type="checkbox" disabled /> 禁用</label>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">checked</td>
                                <td>是否选中</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">disabled</td>
                                <td>是否禁用</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">label</td>
                                <td>复选框文字</td>
                                <td><span class="type">string</span></td>
                                <td class="default">—</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：单选
            ============================================================ -->
            <section id="comp-radio" class="component-block"
                data-code='<label class="radio-wrapper"><input type="radio" name="group" /> 单选框</label>'>
                <div class="comp-header">
                    <h3>07 单选 <span class="comp-id">单选</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">状态 · 场景</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <div class="group">
                        <span class="variant-label">状态</span>
                        <label class="radio-wrapper"><input type="radio" name="r1" checked /> 已选</label>
                        <label class="radio-wrapper"><input type="radio" name="r1" /> 未选</label>
                        <label class="radio-wrapper"><input type="radio" name="r2" disabled /> 禁用</label>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">checked</td>
                                <td>是否选中</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">disabled</td>
                                <td>是否禁用</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">name</td>
                                <td>分组名称</td>
                                <td><span class="type">string</span></td>
                                <td class="default">—</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：开关
            ============================================================ -->
            <section id="comp-switch" class="component-block"
                data-code='<label class="switch"><input type="checkbox" checked /><span class="slider"></span></label>'>
                <div class="comp-header">
                    <h3>08 开关 <span class="comp-id">开关</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">状态 · 场景</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <div class="group">
                        <span class="variant-label">状态</span>
                        <label class="switch"><input type="checkbox" checked /><span class="slider"></span></label>
                        <span class="switch-label">开</span>
                        <label class="switch"><input type="checkbox" /><span class="slider"></span></label>
                        <span class="switch-label">关</span>
                        <label class="switch"><input type="checkbox" disabled /><span class="slider"></span></label>
                        <span class="switch-label">禁用</span>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">checked</td>
                                <td>是否开启</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">disabled</td>
                                <td>是否禁用</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：卡片
            ============================================================ -->
            <section id="comp-card" class="component-block"
                data-code='<div class="card"><div class="card-header">标题</div><div class="card-body">内容</div><div class="card-footer">底部</div></div>'>
                <div class="comp-header">
                    <h3>09 卡片 <span class="comp-id">内容容器</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">头部 · 主体 · 底部</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body" style="gap:24px;">
                    <div class="card">
                        <div class="card-header"><i class="fas fa-chart-line" style="margin-right:6px;"></i> 数据概览</div>
                        <div class="card-body">今日访问量 12,847，较昨日增长 8.3%。</div>
                        <div class="card-footer"><button class="btn btn-primary btn-sm">查看详情</button></div>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">header</td>
                                <td>卡片头部内容 (插槽)</td>
                                <td><span class="type">slot</span></td>
                                <td class="default">—</td>
                            </tr>
                            <tr>
                                <td class="prop">body</td>
                                <td>卡片主体内容 (插槽)</td>
                                <td><span class="type">slot</span></td>
                                <td class="default">—</td>
                            </tr>
                            <tr>
                                <td class="prop">footer</td>
                                <td>卡片底部内容 (插槽)</td>
                                <td><span class="type">slot</span></td>
                                <td class="default">—</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：表格
            ============================================================ -->
            <section id="comp-table" class="component-block"
                data-code='<div class="table-wrap"><table><thead><tr><th>列1</th><th>列2</th></tr></thead><tbody><tr><td>数据1</td><td>数据2</td></tr></tbody></table></div>'>
                <div class="comp-header">
                    <h3>10 表格 <span class="comp-id">数据列表展示</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">表头 · 表体 · 分页</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body" style="flex-direction:column;align-items:stretch;gap:16px;width:100%;">
                    <div class="table-wrap">
                        <table>
                            <thead>
                                <tr>
                                    <th>姓名</th>
                                    <th>部门</th>
                                    <th>状态</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr>
                                    <td>张美美</td>
                                    <td>产品设计</td>
                                    <td><span class="badge badge-success">在线</span></td>
                                </tr>
                                <tr>
                                    <td>李佳佳</td>
                                    <td>技术研发</td>
                                    <td><span class="badge badge-neutral">离线</span></td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">data</td>
                                <td>表格数据</td>
                                <td><span class="type">Array&lt;Object&gt;</span></td>
                                <td class="default">[]</td>
                            </tr>
                            <tr>
                                <td class="prop">columns</td>
                                <td>列配置</td>
                                <td><span class="type">Array&lt;{prop, label}&gt;</span></td>
                                <td class="default">[]</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：分页
            ============================================================ -->
            <section id="comp-pagination" class="component-block"
                data-code='<div class="pagination"><button class="page-btn active">1</button><button class="page-btn">2</button><button class="page-btn">3</button></div>'>
                <div class="comp-header">
                    <h3>11 分页 <span class="comp-id">分页导航</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">表格 · 列表</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <div class="pagination">
                        <button class="page-btn" disabled><i class="fas fa-chevron-left"></i></button>
                        <button class="page-btn active">1</button>
                        <button class="page-btn">2</button>
                        <button class="page-btn">3</button>
                        <button class="page-btn">4</button>
                        <button class="page-btn">5</button>
                        <button class="page-btn"><i class="fas fa-chevron-right"></i></button>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">total</td>
                                <td>总条目数</td>
                                <td><span class="type">number</span></td>
                                <td class="default">0</td>
                            </tr>
                            <tr>
                                <td class="prop">pageSize</td>
                                <td>每页条数</td>
                                <td><span class="type">number</span></td>
                                <td class="default">10</td>
                            </tr>
                            <tr>
                                <td class="prop">current</td>
                                <td>当前页</td>
                                <td><span class="type">number</span></td>
                                <td class="default">1</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：对话框
            ============================================================ -->
            <section id="comp-dialog" class="component-block"
                data-code='<div class="dialog"><div class="dialog-header">标题</div><div class="dialog-body">内容</div><div class="dialog-footer"><button class="btn btn-primary">确认</button></div></div>'>
                <div class="comp-header">
                    <h3>12 对话框 <span class="comp-id">模态弹窗</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">头部 · 主体 · 底部</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <button class="btn btn-primary btn-md"
                        onclick="document.getElementById('dialogDemo').classList.add('open')"><i
                            class="fas fa-window-maximize"></i> 打开对话框</button>
                    <button class="btn btn-error btn-md"
                        onclick="document.getElementById('dialogDemo').classList.add('open')"><i
                            class="fas fa-trash"></i> 删除确认</button>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">visible</td>
                                <td>是否显示</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">title</td>
                                <td>对话框标题</td>
                                <td><span class="type">string</span></td>
                                <td class="default">—</td>
                            </tr>
                            <tr>
                                <td class="prop">onConfirm</td>
                                <td>确认回调</td>
                                <td><span class="type">Function</span></td>
                                <td class="default">—</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：抽屉
            ============================================================ -->
            <section id="comp-drawer" class="component-block"
                data-code='<div class="drawer"><div class="drawer-header">标题</div><div class="drawer-body">内容</div><div class="drawer-footer"><button class="btn btn-primary">保存</button></div></div>'>
                <div class="comp-header">
                    <h3>13 抽屉 <span class="comp-id">侧边抽屉</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">快速编辑 · 详情查看</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <button class="btn btn-primary btn-md"
                        onclick="document.getElementById('drawerDemo').classList.add('open')"><i
                            class="fas fa-chevron-left"></i> 打开抽屉</button>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">visible</td>
                                <td>是否显示</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                            <tr>
                                <td class="prop">title</td>
                                <td>抽屉标题</td>
                                <td><span class="type">string</span></td>
                                <td class="default">—</td>
                            </tr>
                            <tr>
                                <td class="prop">placement</td>
                                <td>方向 (固定右侧)</td>
                                <td><span class="type">'right'</span></td>
                                <td class="default">'right'</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：标签页
            ============================================================ -->
            <section id="comp-tabs" class="component-block"
                data-code='<div class="tabs"><button class="tab-item active">标签1</button><button class="tab-item">标签2</button></div><div class="tab-content"><div class="tab-pane active">内容1</div><div class="tab-pane">内容2</div></div>'>
                <div class="comp-header">
                    <h3>14 标签页 <span class="comp-id">内容切换</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">激活 · 未激活</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body" style="flex-direction:column;align-items:stretch;width:100%;">
                    <div class="tabs" id="tabsDemo">
                        <button class="tab-item active" data-tab="tab1">设置</button>
                        <button class="tab-item" data-tab="tab2">详情</button>
                        <button class="tab-item" data-tab="tab3">权限</button>
                    </div>
                    <div class="tab-content">
                        <div class="tab-pane active" id="tab1"><strong>设置面板</strong><br />管理您的系统偏好。</div>
                        <div class="tab-pane" id="tab2"><strong>详情信息</strong><br />查看完整数据。</div>
                        <div class="tab-pane" id="tab3"><strong>权限管理</strong><br />配置角色和访问控制。</div>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">active</td>
                                <td>当前激活的标签</td>
                                <td><span class="type">string | number</span></td>
                                <td class="default">—</td>
                            </tr>
                            <tr>
                                <td class="prop">items</td>
                                <td>标签项列表</td>
                                <td><span class="type">Array&lt;{label, key}&gt;</span></td>
                                <td class="default">[]</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：徽章
            ============================================================ -->
            <section id="comp-badge" class="component-block" data-code='<span class="badge badge-success">在线</span>'>
                <div class="comp-header">
                    <h3>15 徽章 <span class="comp-id">状态标识</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">场景</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <span class="badge badge-success"><i class="fas fa-circle"
                            style="font-size:8px;margin-right:4px;"></i> 在线</span>
                    <span class="badge badge-neutral"><i class="fas fa-circle"
                            style="font-size:8px;margin-right:4px;"></i> 离线</span>
                    <span class="badge badge-success">已完成</span>
                    <span class="badge badge-warning">处理中</span>
                    <span class="badge badge-error">已驳回</span>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">type</td>
                                <td>徽章类型</td>
                                <td><span class="type">'success' | 'warning' | 'error' | 'info' | 'neutral'</span></td>
                                <td class="default">'neutral'</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：标签
            ============================================================ -->
            <section id="comp-tag" class="component-block" data-code='<span class="tag tag-primary">标签</span>'>
                <div class="comp-header">
                    <h3>16 标签 <span class="comp-id">分类标签</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">商品分类 · 客户标签</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <span class="tag tag-primary">电子产品</span>
                    <span class="tag tag-success">热销</span>
                    <span class="tag tag-warning">新品</span>
                    <span class="tag tag-error">限量</span>
                    <span class="tag">普通</span>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">type</td>
                                <td>标签类型</td>
                                <td><span class="type">'primary' | 'success' | 'warning' | 'error'</span></td>
                                <td class="default">—</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：提示
            ============================================================ -->
            <section id="comp-alert" class="component-block"
                data-code='<div class="alert alert-success"><i class="fas fa-check-circle"></i> 操作成功！</div>'>
                <div class="comp-header">
                    <h3>17 提示 <span class="comp-id">消息提示</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">成功 · 警告 · 错误 · 信息</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body"
                    style="flex-direction:column;align-items:stretch;gap:12px;width:100%;max-width:560px;">
                    <div class="alert alert-success"><i class="fas fa-check-circle"></i> 操作成功！数据已更新。</div>
                    <div class="alert alert-warning"><i class="fas fa-exclamation-triangle"></i> 部分字段未填写。</div>
                    <div class="alert alert-error"><i class="fas fa-times-circle"></i> 提交失败，请检查网络。</div>
                    <div class="alert alert-info"><i class="fas fa-info-circle"></i> 系统将于今晚 22:00 维护。</div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">type</td>
                                <td>提示类型</td>
                                <td><span class="type">'success' | 'warning' | 'error' | 'info'</span></td>
                                <td class="default">'info'</td>
                            </tr>
                            <tr>
                                <td class="prop">closable</td>
                                <td>是否可关闭</td>
                                <td><span class="type">boolean</span></td>
                                <td class="default">false</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：加载
            ============================================================ -->
            <section id="comp-loading" class="component-block"
                data-code='<div class="loading-spinner"><div class="spinner-ring"></div><span>加载中…</span></div>'>
                <div class="comp-header">
                    <h3>18 加载 <span class="comp-id">加载状态</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">页面加载 · 数据请求</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body">
                    <div class="loading-spinner">
                        <div class="spinner-ring"></div><span>加载中…</span>
                    </div>
                    <div class="loading-spinner">
                        <div class="spinner-dots"><span></span><span></span><span></span></div><span>请求中</span>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">size</td>
                                <td>加载图标大小</td>
                                <td><span class="type">'small' | 'medium' | 'large'</span></td>
                                <td class="default">'medium'</td>
                            </tr>
                            <tr>
                                <td class="prop">text</td>
                                <td>加载文字</td>
                                <td><span class="type">string</span></td>
                                <td class="default">'加载中…'</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：空状态
            ============================================================ -->
            <section id="comp-empty" class="component-block"
                data-code='<div class="empty-state"><i class="fas fa-inbox"></i><h4>暂无数据</h4><p>当前列表为空</p></div>'>
                <div class="comp-header">
                    <h3>19 空状态 <span class="comp-id">空数据状态</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">无数据 · 无搜索结果</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body" style="justify-content:center;width:100%;">
                    <div class="empty-state" style="padding:20px;">
                        <i class="fas fa-inbox"></i>
                        <h4>暂无数据</h4>
                        <p>当前列表为空，请添加新记录。</p>
                        <button class="btn btn-primary btn-sm" style="margin-top:12px;">+ 添加数据</button>
                    </div>
                    <div class="empty-state" style="padding:20px;border-left:1px solid var(--color-border);">
                        <i class="fas fa-search"></i>
                        <h4>未找到结果</h4>
                        <p>试试其他关键词。</p>
                        <button class="btn btn-outline btn-sm" style="margin-top:12px;">返回列表</button>
                    </div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">description</td>
                                <td>描述文字</td>
                                <td><span class="type">string</span></td>
                                <td class="default">'暂无数据'</td>
                            </tr>
                            <tr>
                                <td class="prop">image</td>
                                <td>自定义图标</td>
                                <td><span class="type">string (icon)</span></td>
                                <td class="default">'fa-inbox'</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <!-- ============================================================
            组件：应用框架
            ============================================================ -->
            <section id="comp-appshell" class="component-block"
                style="border-color:var(--color-primary);border-width:2px;"
                data-code='<div style="display:flex;height:100vh;"><aside style="width:240px;background:#212529;">侧边栏</aside><main style="flex:1;"><header style="height:56px;">顶部导航</header><div>主内容</div></main></div>'>
                <div class="comp-header">
                    <h3>20 应用框架 <span class="comp-id">系统主框架</span></h3>
                    <div style="display:flex;gap:8px;align-items:center;">
                        <span class="comp-desc">侧边栏 240px · 顶部栏 56px</span>
                        <button class="copy-btn" onclick="copyCode(this)"><i class="fas fa-copy"></i> 复制代码</button>
                    </div>
                </div>
                <div class="comp-body" style="flex-direction:column;align-items:stretch;width:100%;">
                    <div
                        style="display:flex;border:1px solid var(--color-border);border-radius:var(--radius-card);overflow:hidden;min-height:200px;background:var(--color-bg);">
                        <div
                            style="width:240px;background:#212529;color:#DEE2E6;padding:16px 20px;flex-shrink:0;display:flex;flex-direction:column;gap:8px;font-size:13px;">
                            <div style="font-weight:700;color:#fff;margin-bottom:8px;"><i class="fas fa-cube"
                                    style="color:#C4181F;margin-right:8px;"></i> 美美佳</div>
                            <div style="color:#CED4DA;padding:6px 0;border-left:3px solid #C4181F;padding-left:12px;">
                                仪表盘</div>
                            <div style="color:#CED4DA;padding:6px 0;padding-left:15px;">客户管理</div>
                        </div>
                        <div
                            style="flex:1;padding:20px 24px;background:#fff;display:flex;flex-direction:column;gap:12px;">
                            <div
                                style="display:flex;justify-content:space-between;border-bottom:1px solid var(--color-border);padding-bottom:10px;">
                                <span style="font-weight:600;">页面标题</span>
                                <span style="color:var(--color-text-secondary);font-size:13px;">操作区</span>
                            </div>
                            <div style="color:var(--color-text-secondary);font-size:14px;flex:1;">主内容区域</div>
                        </div>
                    </div>
                    <div class="appshell-demo-note"><i class="fas fa-info-circle"></i> 当前整个页面就是 <code>AppShell</code>
                        的实例。</div>
                </div>
                <div class="api-section">
                    <h4><i class="fas fa-code"></i> 参数说明</h4>
                    <table class="doc-table">
                        <thead>
                            <tr>
                                <th>参数名</th>
                                <th>说明</th>
                                <th>类型</th>
                                <th>默认值</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td class="prop">sidebarWidth</td>
                                <td>侧边栏宽度</td>
                                <td><span class="type">number</span></td>
                                <td class="default">240</td>
                            </tr>
                            <tr>
                                <td class="prop">headerHeight</td>
                                <td>顶部导航高度</td>
                                <td><span class="type">number</span></td>
                                <td class="default">56</td>
                            </tr>
                            <tr>
                                <td class="prop">menu</td>
                                <td>导航菜单数据</td>
                                <td><span class="type">Array</span></td>
                                <td class="default">[]</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <div
                style="text-align:center;padding:32px 0 12px;color:var(--color-text-light);font-size:13px;border-top:1px solid var(--color-border);margin-top:16px;">
                美美佳 核心组件库 · 所有项目必须优先复用本文件定义的组件
            </div>

        </main>
    </div>

    <!-- ============================================================
    对话框遮罩层
    ============================================================ -->
    <div class="overlay" id="dialogDemo">
        <div class="dialog">
            <div class="dialog-header">
                <span>删除确认</span>
                <button class="close-btn"
                    onclick="document.getElementById('dialogDemo').classList.remove('open')">&times;</button>
            </div>
            <div class="dialog-body">
                <p>确定要删除这条记录吗？此操作不可撤销。</p>
            </div>
            <div class="dialog-footer">
                <button class="btn btn-outline btn-md"
                    onclick="document.getElementById('dialogDemo').classList.remove('open')">取消</button>
                <button class="btn btn-error btn-md"
                    onclick="alert('已删除（演示）');document.getElementById('dialogDemo').classList.remove('open')"><i
                        class="fas fa-trash"></i> 确认删除</button>
            </div>
        </div>
    </div>

    <!-- ============================================================
    抽屉遮罩层
    ============================================================ -->
    <div class="overlay" id="drawerDemo" style="justify-content:flex-end;background:rgba(33,37,41,0.3);">
        <div class="drawer">
            <div class="drawer-header">
                <span>快速编辑</span>
                <button class="close-btn"
                    onclick="document.getElementById('drawerDemo').classList.remove('open')">&times;</button>
            </div>
            <div class="drawer-body">
                <div style="display:flex;flex-direction:column;gap:16px;">
                    <div><label style="font-weight:500;display:block;margin-bottom:4px;font-size:13px;">名称</label><input
                            class="input" style="width:100%;" placeholder="输入名称" value="张美美" /></div>
                    <div><label style="font-weight:500;display:block;margin-bottom:4px;font-size:13px;">部门</label><input
                            class="input" style="width:100%;" placeholder="输入部门" value="产品设计部" /></div>
                </div>
            </div>
            <div class="drawer-footer">
                <button class="btn btn-outline btn-md"
                    onclick="document.getElementById('drawerDemo').classList.remove('open')">取消</button>
                <button class="btn btn-primary btn-md"
                    onclick="alert('已保存（演示）');document.getElementById('drawerDemo').classList.remove('open')"><i
                        class="fas fa-save"></i> 保存</button>
            </div>
        </div>
    </div>

    <!-- ============================================================
    JavaScript 交互脚本（含导航高亮与滚动恢复）
    ============================================================ -->
    <script>
        (function () {
            'use strict';

            // ---------- DOM 引用 ----------
            const content = document.getElementById('appContent');
            const navLinks = document.querySelectorAll('.sidebar-nav a');
            const sections = document.querySelectorAll('.component-block');

            // ---------- 存储键名 ----------
            const STORAGE_KEY = 'meimeijia_scroll_pos';

            // ---------- 高亮更新函数 ----------
            function updateActiveNav() {
                if (!content || sections.length === 0) return;

                const containerRect = content.getBoundingClientRect();
                const viewportTop = containerRect.top;

                let activeId = null;
                let minDistance = Infinity;

                sections.forEach(section => {
                    const rect = section.getBoundingClientRect();
                    const distance = rect.top - viewportTop;
                    if (distance >= 0 && distance < minDistance) {
                        minDistance = distance;
                        activeId = section.id;
                    }
                });

                // 滚动到底部时选中最后一个
                if (!activeId && sections.length > 0) {
                    const lastSection = sections[sections.length - 1];
                    const rect = lastSection.getBoundingClientRect();
                    if (rect.top < viewportTop) {
                        activeId = lastSection.id;
                    }
                }

                navLinks.forEach(link => {
                    const target = link.dataset.target;
                    if (target === activeId) {
                        link.classList.add('active');
                    } else {
                        link.classList.remove('active');
                    }
                });
            }

            // ---------- 滚动位置存储 ----------
            function saveScrollPosition() {
                if (content) {
                    sessionStorage.setItem(STORAGE_KEY, String(content.scrollTop));
                }
            }

            function restoreScrollPosition() {
                if (content) {
                    const saved = sessionStorage.getItem(STORAGE_KEY);
                    if (saved !== null) {
                        content.scrollTop = parseInt(saved, 10) || 0;
                    }
                }
            }

            // ---------- 事件绑定 ----------
            if (content) {
                content.addEventListener('scroll', function () {
                    updateActiveNav();
                    saveScrollPosition();
                });

                navLinks.forEach(link => {
                    link.addEventListener('click', function (e) {
                        e.preventDefault();
                        const targetId = this.dataset.target;
                        if (targetId) {
                            const targetEl = document.getElementById(targetId);
                            if (targetEl) {
                                const contentRect = content.getBoundingClientRect();
                                const targetRect = targetEl.getBoundingClientRect();
                                const offset = targetRect.top - contentRect.top + content.scrollTop;
                                content.scrollTo({
                                    top: offset - 20,
                                    behavior: 'smooth'
                                });
                            }
                        }
                    });
                });
            }

            // ---------- 初始化 ----------
            restoreScrollPosition();

            if (content) {
                requestAnimationFrame(function () {
                    updateActiveNav();
                });
            }

            let resizeTimer;
            window.addEventListener('resize', function () {
                clearTimeout(resizeTimer);
                resizeTimer = setTimeout(function () {
                    updateActiveNav();
                }, 100);
            });

            // ---------- 复制功能 ----------
            window.copyCode = function (btn) {
                const block = btn.closest('.component-block');
                if (!block) return;

                let code = block.dataset.code;
                if (!code) {
                    const body = block.querySelector('.comp-body');
                    if (body) {
                        const firstChild = body.querySelector('.group, .card, .table-wrap, .tabs, .empty-state, .alert, .loading-spinner, .pagination, .switch, .checkbox-wrapper, .radio-wrapper, input, textarea, select, button');
                        if (firstChild) {
                            let target = firstChild;
                            if (firstChild.classList.contains('group')) {
                                const inner = firstChild.querySelector('button, input, textarea, select, .card, .table-wrap, .tabs, .empty-state, .alert, .loading-spinner, .pagination, .switch, .checkbox-wrapper, .radio-wrapper, .tag, .badge');
                                if (inner) target = inner;
                            }
                            code = target.outerHTML;
                        }
                    }
                }

                if (!code) {
                    alert('没有可复制的代码片段');
                    return;
                }

                if (navigator.clipboard && navigator.clipboard.writeText) {
                    navigator.clipboard.writeText(code).then(() => {
                        showCopied(btn);
                    }).catch(() => {
                        fallbackCopy(code, btn);
                    });
                } else {
                    fallbackCopy(code, btn);
                }
            };

            function fallbackCopy(text, btn) {
                const textarea = document.createElement('textarea');
                textarea.value = text;
                document.body.appendChild(textarea);
                textarea.select();
                try {
                    document.execCommand('copy');
                    showCopied(btn);
                } catch (e) {
                    alert('复制失败，请手动复制代码。');
                }
                document.body.removeChild(textarea);
            }

            function showCopied(btn) {
                const originalHtml = btn.innerHTML;
                btn.innerHTML = '<i class="fas fa-check"></i> 已复制';
                btn.classList.add('copied');
                setTimeout(() => {
                    btn.innerHTML = originalHtml;
                    btn.classList.remove('copied');
                }, 2000);
            }

            // ---------- 标签页交互 ----------
            document.addEventListener('DOMContentLoaded', function () {
                const tabs = document.querySelectorAll('#tabsDemo .tab-item');
                tabs.forEach(tab => {
                    tab.addEventListener('click', function () {
                        tabs.forEach(t => t.classList.remove('active'));
                        this.classList.add('active');
                        const target = this.dataset.tab;
                        const panes = document.querySelectorAll('.tab-content .tab-pane');
                        panes.forEach(p => p.classList.remove('active'));
                        const activePane = document.getElementById(target);
                        if (activePane) activePane.classList.add('active');
                    });
                });

                document.querySelectorAll('.overlay').forEach(overlay => {
                    overlay.addEventListener('click', function (e) {
                        if (e.target === this) this.classList.remove('open');
                    });
                });

                document.addEventListener('keydown', function (e) {
                    if (e.key === 'Escape') {
                        document.querySelectorAll('.overlay.open').forEach(el => el.classList.remove('open'));
                    }
                });
            });

        })();
    </script>

</body>

</html>
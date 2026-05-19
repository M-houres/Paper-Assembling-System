"""全局样式 — 轻量增强，不破坏 Streamlit 原生布局"""

import streamlit as st


def inject_global_css():
    st.html("""
    <style>
    /* === 基础字体 — 用系统字体，不用 Google Fonts === */
    html, body, .stApp {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", "Helvetica Neue", sans-serif;
    }
    .stApp { font-size: 18px; }

    /* === 标题间距 === */
    h1 { margin-top: 0 !important; padding-top: 0 !important; font-size: 2rem !important; }
    h2 { margin-top: 0.2rem !important; font-size: 1.5rem !important; }
    h3 { margin-top: 0.4rem !important; font-size: 1.25rem !important; }

    /* === 主按钮 === */
    button[kind="primary"] {
        background: #4F46E5 !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
    }
    button[kind="primary"]:hover {
        background: #4338CA !important;
        box-shadow: 0 4px 12px rgba(79,70,229,0.3) !important;
    }

    /* === 次要按钮 === */
    button[kind="secondary"] { border-radius: 10px !important; }

    /* === 告警圆角 === */
    [data-testid="stAlert"] { border-radius: 10px !important; }

    /* === 指标卡片 === */
    [data-testid="stMetric"] {
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 12px;
    }

    /* === 侧边栏 — 浅色主题 === */
    [data-testid="stSidebar"] {
        background: #FFFFFF !important;
        border-right: 1px solid #E2E8F0 !important;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span {
        color: #334155 !important;
    }
    [data-testid="stSidebar"] a { color: #4F46E5 !important; }
    [data-testid="stSidebar"] a:hover { color: #4338CA !important; }
    [data-testid="stSidebar"] hr { border-color: #E2E8F0 !important; }
    [data-testid="stSidebar"] [data-testid="stCaption"] { color: #94A3B8 !important; }

    /* === 侧边栏当前页高亮 === */
    [data-testid="stSidebar"] a[aria-current="page"] {
        color: #3730A3 !important;
        font-weight: 700 !important;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { font-size: 18px !important; }
    [data-testid="stSidebar"] a { font-size: 19px !important; font-weight: 500 !important; }
    [data-testid="stSidebar"] [data-testid="stCaption"] { font-size: 17px !important; }

    /* === 上传区 === */
    [data-testid="stFileUploader"] {
        border-radius: 12px !important;
        border: 2px dashed #CBD5E1 !important;
    }
    [data-testid="stFileUploader"]:hover { border-color: #A5B4FC !important; }

    /* === 输入框 === */
    input[type="text"], input[type="password"] {
        border-radius: 8px !important;
        border: 1px solid #CBD5E1 !important;
    }

    /* === 展开器 === */
    [data-testid="stExpander"] {
        border-radius: 10px !important;
        border: 1px solid #E2E8F0 !important;
    }

    /* === 进度条 === */
    [data-testid="stProgress"] > div > div {
        background: #4F46E5 !important;
        border-radius: 8px !important;
    }

    /* === Tabs === */
    [data-testid="stTabs"] [data-baseweb="tab"] {
        font-weight: 500 !important;
    }

    /* === 隐藏 Streamlit 页脚/菜单 === */
    footer { visibility: hidden; }
    #MainMenu { visibility: hidden; }

    /* === 滚动条 === */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: #F1F5F9; }
    ::-webkit-scrollbar-thumb { background: #CBD5E1; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #94A3B8; }

    /* === 自定义卡片（页面中手动注入的 HTML） === */
    .card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 24px 20px;
    }
    .card-tag {
        font-size: 12px;
        color: #818CF8;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 13px;
        margin: 2px;
    }
    .badge-green { background: #DCFCE7; color: #166534; }
    .badge-red   { background: #FEF2F2; color: #991B1B; }
    .badge-indigo { background: #DDD6FE; color: #3730A3; }
    .summary-box {
        border-radius: 12px;
        padding: 18px;
    }
    .summary-box-indigo { background: #EEF2FF; }
    .summary-box-gray   { background: #F8FAFC; }
    </style>
    """)

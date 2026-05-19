"""AI 智能组卷系统 Pro — 首页"""

import streamlit as st

st.set_page_config(
    page_title="AI 智能组卷 Pro",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded",
)

from src.style import inject_global_css
from src.db import init_db, get_stats
from src.sidebar import render_sidebar
import config

inject_global_css()
init_db()
render_sidebar()

# Session state
if "wizard_step" not in st.session_state:
    st.session_state.wizard_step = 0

# === 首页 ===
if not config.OPENAI_API_KEY:
    st.warning("⚠️ 尚未配置 API Key，请先进入「设置」配置模型和 Key")

st.title("首页")
st.caption("上传教材 → 配置结构 → AI 生成 → 多格式导出")

# 三步卡片
col1, col2, col3 = st.columns(3)
with col1:
    with st.container(border=True):
        st.subheader("📄 Step 1 · 上传教材")
        st.write("支持 PDF / TXT 批量上传")
        st.write("AI 自动分析知识结构")
        st.page_link("pages/1_📄_教材.py", label="→ 开始上传")
with col2:
    with st.container(border=True):
        st.subheader("⚙️ Step 2 · 配置组卷")
        st.write("自由增减 Section")
        st.write("设定题型、数量、分值")
        st.page_link("pages/2_⚙️_配置.py", label="→ 去配置")
with col3:
    with st.container(border=True):
        st.subheader("🚀 Step 3 · AI 出卷")
        st.write("并行生成 + 一键换题")
        st.write("Word / PDF / 答题卡导出")
        st.page_link("pages/3_🚀_出卷.py", label="→ 去出卷")

st.divider()

# 数据面板
col_a, col_b, _, _ = st.columns(4)
try:
    stats = get_stats()
    col_a.metric("📋 历史试卷", stats.get("total_papers", 0))
    col_b.metric("📚 题库总量", stats.get("total_questions", 0))
except Exception:
    pass

# 模式选择
st.divider()
st.subheader("💡 选择模式")
mode = st.radio(
    "模式", ["🧭 新手引导", "⚡ 快捷出卷", "🔧 高级配置"],
    horizontal=True, label_visibility="collapsed"
)
if mode == "🧭 新手引导":
    st.info("按左侧 ①②③ 顺序操作，每步完成后自动进入下一步")
elif mode == "⚡ 快捷出卷":
    st.info("使用默认 3-Section 模板一键出卷，适合快速生成")
    st.page_link("pages/2_⚙️_配置.py", label="→ 快捷出卷")
else:
    st.info("完全自定义 Section、题型、模板，适合经验用户")

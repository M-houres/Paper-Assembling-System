"""Step 1 — 教材上传、RAG 构建、知识点提取"""

import streamlit as st
import os, json
from pathlib import Path

Path("data/uploads").mkdir(parents=True, exist_ok=True)

_cfg_path = os.path.expanduser("~/.local/share/opencode/auth.json")
if os.path.exists(_cfg_path):
    with open(_cfg_path) as f:
        auth = json.load(f)
    if "deepseek" in auth:
        os.environ.setdefault("OPENAI_API_KEY", auth["deepseek"]["key"])

from src.loader import load_document
from src.rag_engine import RAGEngine
from src.knowledge import extract_knowledge_points, extract_knowledge_tree
from src.style import inject_global_css
from src.sidebar import render_sidebar

st.set_page_config(page_title="教材上传", page_icon="📄", layout="wide")
inject_global_css()
render_sidebar()

if "wizard_step" not in st.session_state:
    st.session_state.wizard_step = 0

st.title("📄 Step 1 · 上传教材")
st.caption("上传教学资料（PDF / TXT），AI 将自动分析知识结构")

for key in ["text", "file_names", "knowledge_points", "knowledge_tree",
            "chunk_count", "rag_ready"]:
    if key not in st.session_state:
        st.session_state[key] = [] if key in ("file_names", "knowledge_points") else (
            "" if key == "text" else None if key == "knowledge_tree" else
            0 if key == "chunk_count" else False)

uploaded_files = st.file_uploader("选择文件（支持批量 PDF / TXT）", type=["pdf", "txt"],
                                  accept_multiple_files=True,
                                  help="支持教材、大纲、课件、笔记")

if uploaded_files:
    all_texts = []
    file_names = []
    for uf in uploaded_files:
        tmp_path = f"data/uploads/{uf.name}"
        with open(tmp_path, "wb") as f:
            f.write(uf.getbuffer())
        try:
            txt = load_document(tmp_path)
            all_texts.append(txt)
            file_names.append(uf.name)
        except Exception as e:
            st.error(f"加载 {uf.name} 失败：{e}")

    if all_texts:
        full_text = "\n\n".join(all_texts)
        st.session_state.text = full_text
        st.session_state.file_names = file_names
        st.success(f"已加载 {len(all_texts)} 个文件，共 {len(full_text):,} 字符")

        with st.expander("📋 文件详情 & 预览"):
            for fn, txt in zip(file_names, all_texts):
                st.caption(f"**{fn}** — {len(txt):,} 字")
                st.text(txt[:400] + ("..." if len(txt) > 400 else ""))

        st.divider()
        st.subheader("🔬 AI 分析教材")

        col1, col2 = st.columns([1, 1.5])

        with col1:
            if st.button("🔍 分析知识结构", type="primary", use_container_width=True):
                with st.spinner("切分文本..."):
                    rag = RAGEngine()
                    cc = rag.build(full_text)
                    st.session_state.chunk_count = cc
                    st.session_state.rag_ready = True
                st.info(f"已切分 {cc} 个知识块")

                with st.spinner("AI 提取知识点..."):
                    try:
                        kp = extract_knowledge_points(full_text)
                        st.session_state.knowledge_points = kp
                        st.success(f"识别到 {len(kp)} 个知识点")
                    except Exception as e:
                        err = str(e)
                        if "API Key" in err or "api_key" in err.lower():
                            st.error("未配置 API Key，请先到「设置」配置")
                            st.page_link("pages/6_🔧_设置.py", label="→ 前往设置")
                        else:
                            st.warning(f"知识点提取失败：{e}")
                        st.session_state.knowledge_points = []

                with st.spinner("AI 构建知识树..."):
                    try:
                        kt = extract_knowledge_tree(full_text)
                        st.session_state.knowledge_tree = kt
                    except Exception:
                        st.session_state.knowledge_tree = None

        with col2:
            if st.session_state.knowledge_points:
                st.write(f"**知识点列表**（{len(st.session_state.knowledge_points)} 个）")
                cols = st.columns(3)
                for i, pt in enumerate(st.session_state.knowledge_points):
                    cols[i % 3].markdown(
                        f'<span class="badge badge-indigo">{pt}</span>',
                        unsafe_allow_html=True,
                    )

            if st.session_state.knowledge_tree:
                st.json(st.session_state.knowledge_tree)

        if st.session_state.rag_ready:
            st.divider()
            st.success("分析完成，可以进入下一步配置了")
            st.session_state.wizard_step = max(st.session_state.wizard_step, 1)
            st.page_link("pages/2_⚙️_配置.py", label="→ 进入 Step 2：配置组卷")

else:
    st.info("👆 请上传教学资料文件（PDF / TXT）")
    with st.expander("💡 支持格式"):
        st.write("• PDF 教材、讲义")
        st.write("• TXT 大纲、笔记")
        st.write("• 支持批量上传多章节")

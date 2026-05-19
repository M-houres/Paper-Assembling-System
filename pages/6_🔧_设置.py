"""设置：模型配置、提示词模板、数据管理"""

import streamlit as st
import config
from src.style import inject_global_css
from src.sidebar import render_sidebar

st.set_page_config(page_title="设置", page_icon="🔧", layout="wide")
inject_global_css()
render_sidebar()

st.markdown('<h2>🔧 系统设置</h2>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["🔑 模型配置", "📝 提示词模板", "💾 数据管理"])

# === Tab 1 ===
with tab1:
    st.markdown('<h4>选择模型提供商</h4>', unsafe_allow_html=True)

    preset_names = [m["name"] for m in config.PRESET_MODELS]
    col_preset, _ = st.columns([1, 2])
    selected_preset = col_preset.selectbox("预设平台", preset_names, index=0, label_visibility="collapsed")

    preset = next((m for m in config.PRESET_MODELS if m["name"] == selected_preset), None)

    if preset and preset["name"] != "自定义":
        st.markdown(
            f'<div style="background:#EEF2FF;border-radius:10px;padding:12px 16px;margin:8px 0;">'
            f'<span style="color:#3730A3;font-weight:600;">{preset["name"]}</span>'
            f'<span style="color:#64748B;font-size:13px;margin-left:12px;">{preset["base_url"]}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    col1, col2 = st.columns(2)
    with col1:
        api_key = st.text_input("API Key", type="password", value=config.OPENAI_API_KEY,
                               placeholder="sk-...", help="从对应平台获取 API Key")
    with col2:
        if preset and preset["name"] != "自定义":
            base_url = st.text_input("Base URL", value=preset["base_url"])
        else:
            base_url = st.text_input("Base URL", value=config.OPENAI_BASE_URL,
                                    placeholder="https://api.deepseek.com")

    if preset and preset["models"] and preset["name"] != "火山引擎":
        try:
            idx = preset["models"].index(config.MODEL_NAME) if config.MODEL_NAME in preset["models"] else 0
        except Exception:
            idx = 0
        model = st.selectbox("模型", preset["models"], index=min(idx, len(preset["models"]) - 1))
    elif preset and preset["name"] == "火山引擎":
        model = st.text_input("接入点 ID", value=config.MODEL_NAME)
    else:
        model = st.text_input("模型名称", value=config.MODEL_NAME, placeholder="deepseek-chat")

    cs1, cs2 = st.columns(2)
    if cs1.button("💾 保存配置", type="primary", use_container_width=True):
        config.OPENAI_API_KEY = api_key
        config.OPENAI_BASE_URL = base_url
        config.MODEL_NAME = model
        config.save_config()
        st.success(f"✅ 已保存 — {model}")

    if cs2.button("🔬 测试连接", use_container_width=True):
        try:
            from openai import OpenAI
            import httpx
            c = OpenAI(api_key=api_key, base_url=base_url,
                       http_client=httpx.Client(verify=False), timeout=30)
            r = c.chat.completions.create(model=model, messages=[{"role":"user","content":"hi"}], max_tokens=10)
            st.success(f"✅ 连接成功 — {r.choices[0].message.content}")
        except Exception as e:
            st.error(f"失败：{e}")

    with st.expander("🔧 高级参数"):
        c_adv1, c_adv2 = st.columns(2)
        config.TEMPERATURE = c_adv1.slider("Temperature", 0.0, 2.0, config.TEMPERATURE, 0.1)
        config.MAX_TOKENS = c_adv2.slider("Max Tokens", 256, 16384, config.MAX_TOKENS, 256)
        if st.button("💾 保存高级参数"):
            config.save_config()
            st.success("✅ 已保存")

# === Tab 2 ===
with tab2:
    st.markdown('<h4>自定义出题提示词</h4>', unsafe_allow_html=True)
    st.caption("自定义 AI 出题风格，可用占位符：{count} {question_type} {marks} {context}")

    from src.prompts import DEFAULT_PROMPTS
    from src.db import save_prompt_template, list_prompt_templates, get_prompt_template

    saved = list_prompt_templates()
    if saved:
        st.caption(f"已保存 {len(saved)} 个模板")

    sec = st.selectbox("Section", ["A", "B", "C"],
                       format_func=lambda x: {"A": "A — 基础题", "B": "B — 中档题", "C": "C — 综合题"}[x],
                       label_visibility="collapsed")

    current = DEFAULT_PROMPTS.get(sec, "")
    user_tmpl = get_prompt_template("default", sec)
    if user_tmpl:
        current = user_tmpl["content"]

    custom_prompt = st.text_area(f"Section {sec} 提示词", value=current, height=250)

    cb1, cb2 = st.columns(2)
    if cb1.button(f"💾 保存 Section {sec}", use_container_width=True):
        save_prompt_template("default", sec, custom_prompt)
        st.success(f"✅ Section {sec} 已保存")
    if cb2.button("🔄 恢复默认", use_container_width=True):
        save_prompt_template("default", sec, DEFAULT_PROMPTS[sec])
        st.success(f"✅ 已恢复默认")

# === Tab 3 ===
with tab3:
    st.markdown('<h4>数据库 & 用量</h4>', unsafe_allow_html=True)

    from src.db import get_stats, DB_PATH

    stats = get_stats()

    cd1, cd2, _ = st.columns(3)
    cd1.metric("历史试卷", stats.get("total_papers", 0))
    cd2.metric("题库总量", stats.get("total_questions", 0))

    st.caption(f"数据库：`{DB_PATH}`")

    if st.button("🗑️ 清空所有数据", type="secondary"):
        import os
        st.warning("⚠️ 此操作不可恢复")
        if st.button("⚠️ 确认清空", type="primary"):
            try:
                os.remove(DB_PATH)
                st.success("已清空，刷新页面重建")
            except Exception as e:
                st.error(f"失败：{e}")

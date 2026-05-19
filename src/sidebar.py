"""共享侧边栏 — 所有页面统一调用"""

import streamlit as st
import config


def render_sidebar():
    with st.sidebar:
        # 首页卡片
        st.markdown(
            '<div style="background:#EEF2FF;border-radius:14px;padding:16px 14px;margin-bottom:4px;cursor:pointer;" '
            'onclick="window.location.href=\'/\'">'
            '<span style="font-size:22px;">📝</span> '
            '<span style="font-size:18px;font-weight:700;color:#3730A3;">AI 组卷 Pro</span>'
            '<p style="font-size:13px;color:#64748B;margin:4px 0 0 0;">智能出卷工具</p>'
            '</div>',
            unsafe_allow_html=True,
        )

        # 状态灯
        if config.OPENAI_API_KEY:
            st.markdown(
                '<p style="font-size:13px;margin:8px 0;">🟢 ' + config.MODEL_NAME + '</p>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<p style="font-size:13px;margin:8px 0;">🔴 未配置 Key</p>',
                unsafe_allow_html=True,
            )

        st.divider()

        # 工作流
        st.caption("🔀 工作流")
        st.page_link("pages/1_📄_教材.py", label="📄 上传教材")
        st.page_link("pages/2_⚙️_配置.py", label="⚙️ 配置组卷")
        st.page_link("pages/3_🚀_出卷.py", label="🚀 开始出卷")

        st.divider()

        # 管理
        st.caption("📂 管理")
        st.page_link("pages/4_📚_题库.py", label="📚 题库")
        st.page_link("pages/5_📋_历史.py", label="📋 历史")
        st.page_link("pages/6_🔧_设置.py", label="🔧 设置")

        st.divider()
        st.caption("v2.0")

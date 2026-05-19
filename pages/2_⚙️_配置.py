"""Step 2 — 配置组卷：动态 Section + 模板 + 费用预估"""

import streamlit as st
from src.utils import calc_paper_estimate
from src.db import save_template, get_template, list_templates, delete_template
from src.style import inject_global_css
from src.sidebar import render_sidebar
import config

st.set_page_config(page_title="配置组卷", page_icon="⚙️", layout="wide")
inject_global_css()
render_sidebar()

# session state init
if "wizard_step" not in st.session_state:
    st.session_state.wizard_step = 0

st.title("⚙️ Step 2 · 配置组卷")

if not st.session_state.get("rag_ready"):
    st.warning("⚠️ 请先在 Step 1 上传教材并完成分析")
    st.page_link("pages/1_📄_教材.py", label="→ 回到 Step 1")
    st.stop()

if "sections" not in st.session_state:
    st.session_state.sections = [
        {"name": "一、选择题", "type": "选择题", "count": 5, "marks": 2},
        {"name": "二、简答题", "type": "简答题", "count": 3, "marks": 5},
        {"name": "三、论述题", "type": "论述题", "count": 2, "marks": 10},
    ]

QUESTION_TYPES = [
    "选择题", "填空题", "判断题", "简答题", "名词解释", "计算题",
    "论述题", "案例分析", "综合分析题", "实验设计题", "读图题", "编程题",
]

# 基本信息
st.subheader("📋 试卷基本信息")
c1, c2, c3, c4 = st.columns(4)
with c1:
    paper_title = st.text_input("试卷标题", st.session_state.get("paper_title", "期末考试"))
with c2:
    exam_time = st.text_input("考试时间", st.session_state.get("exam_time", "120 分钟"))
with c3:
    difficulty = st.selectbox("难度", ["easy", "medium", "hard"],
                              format_func=lambda x: {"easy": "简单", "medium": "中等", "hard": "困难"}[x],
                              index=1)
with c4:
    parallel_count = st.number_input("平行卷数量", 1, 5, st.session_state.get("parallel_count", 1))

extra_req = st.text_input("额外出题要求（可选）", st.session_state.get("extra_requirement", ""),
                          placeholder="如：侧重计算题和案例分析，避免纯记忆题")

with st.expander("🏫 页眉信息 & 自定义题型"):
    cc1, cc2, cc3 = st.columns(3)
    school = cc1.text_input("学校名称", "")
    semester = cc2.text_input("学期", "")
    course = cc3.text_input("课程名称", "")
    custom_type = st.text_input("添加自定义题型", placeholder="如：读图题")
    if st.button("添加") and custom_type and custom_type not in QUESTION_TYPES:
        QUESTION_TYPES.append(custom_type)
        st.success(f"已添加：{custom_type}")

st.divider()

# Section 列表
st.subheader("📐 试卷结构")
st.caption("每个 Section 定义一种题型，可自由增减")

del_indices = []
total_score = 0
total_count = 0

for i, sec in enumerate(st.session_state.sections):
    with st.container(border=True):
        c_name, c_type, c_count, c_marks, c_del = st.columns([3, 2.5, 1.2, 1.2, 0.4])
        with c_name:
            sec["name"] = st.text_input("名称", sec["name"], key=f"sn_{i}", label_visibility="collapsed",
                                        placeholder="如：一、选择题")
        with c_type:
            type_idx = min(QUESTION_TYPES.index(sec["type"]) if sec["type"] in QUESTION_TYPES else 0,
                          len(QUESTION_TYPES) - 1) if QUESTION_TYPES else 0
            type_choices = QUESTION_TYPES + (["自定义..."] if "自定义..." not in QUESTION_TYPES else [])
            sel = st.selectbox("题型", type_choices, index=min(type_idx, len(type_choices)-1),
                              key=f"st_{i}", label_visibility="collapsed")
            if sel == "自定义...":
                cst = st.text_input("输入", key=f"cst_{i}", label_visibility="collapsed")
                if cst:
                    sec["type"] = cst
            else:
                sec["type"] = sel
        with c_count:
            sec["count"] = st.number_input("数量", 1, 20, sec["count"], key=f"sc_{i}", label_visibility="collapsed")
        with c_marks:
            sec["marks"] = st.number_input("分值", 1, 50, sec["marks"], key=f"sm_{i}", label_visibility="collapsed")
        with c_del:
            st.write("")
            if st.button("✕", key=f"del_{i}", help="删除此 Section"):
                del_indices.append(i)

        score = sec["count"] * sec["marks"]
        total_score += score
        total_count += sec["count"]
        st.caption(f"小计：{score} 分")

for i in sorted(del_indices, reverse=True):
    st.session_state.sections.pop(i)

if st.button("➕ 添加 Section", use_container_width=True):
    new_idx = len(st.session_state.sections)
    st.session_state.sections.append({
        "name": f"Section {new_idx+1}", "type": "简答题",
        "count": 2, "marks": 5,
    })
    st.rerun()

# 摘要
st.divider()
col_s, _ = st.columns(2)
with col_s:
    with st.container(border=True):
        st.metric("总分", f"{total_score} 分", f"{total_count} 题 · {len(st.session_state.sections)} Section")

# 模板
st.subheader("💾 配置模板")

# 保存
template_name = st.text_input("模板名称", placeholder="如：标准期末模板", label_visibility="collapsed")
if st.button("💾 保存当前配置", use_container_width=True) and template_name:
    save_template(template_name, st.session_state.sections,
                 paper_title, exam_time, difficulty, extra_req)
    st.success(f"模板「{template_name}」已保存")

# 加载 & 删除
templates = list_templates()
if templates:
    ct_load, ct_load_btn, ct_del_btn = st.columns([2.5, 1, 1])
    tmpl_names = [t["name"] for t in templates]
    with ct_load:
        selected_tmpl = st.selectbox("加载模板", tmpl_names, label_visibility="collapsed")
    with ct_load_btn:
        st.write("")
        if st.button("📂 加载", use_container_width=True):
            t = get_template(selected_tmpl) if selected_tmpl else None
            if t:
                st.session_state.sections = t.get("sections", st.session_state.sections)
                st.rerun()
    with ct_del_btn:
        st.write("")
        if st.button("🗑 删除", use_container_width=True) and selected_tmpl:
            delete_template(selected_tmpl)
            st.rerun()

# 保存状态
for k, v in [("paper_title", paper_title), ("exam_time", exam_time),
             ("difficulty", difficulty), ("parallel_count", parallel_count),
             ("extra_requirement", extra_req),
             ("school", school), ("semester", semester), ("course", course)]:
    st.session_state[k] = v

st.divider()
if st.button("🚀 确认配置，开始出卷 →", type="primary", use_container_width=True):
    st.session_state.wizard_step = max(st.session_state.wizard_step, 2)
    st.switch_page("pages/3_🚀_出卷.py")

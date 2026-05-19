"""题库管理：搜索、拼卷、Excel 导出"""

import streamlit as st
import uuid
from src.db import search_questions, compose_paper, get_stats, save_paper_record, log_usage
from src.exporter import export_excel
from src.formatter import format_paper, save_paper
from src.style import inject_global_css
from src.sidebar import render_sidebar

st.set_page_config(page_title="题库", page_icon="📚", layout="wide")
inject_global_css()
render_sidebar()

st.markdown('<h2>📚 题库管理</h2>', unsafe_allow_html=True)

stats = get_stats()
c1, c2, c3 = st.columns(3)
c1.metric("题库总量", stats.get("total_questions", 0))
c2.metric("历史试卷", stats.get("total_papers", 0))
c3.metric("题型种类", len(stats.get("by_type", {})))

st.divider()

# 搜索
col_type, col_keyword = st.columns([1, 2])
with col_type:
    qtype = st.selectbox("题型筛选", ["全部", "选择题", "填空题", "判断题", "简答题", "名词解释",
                                      "计算题", "论述题", "案例分析", "综合分析题", "实验设计题"])
with col_keyword:
    keyword = st.text_input("关键词搜索", placeholder="如：OSI 七层模型")

if st.button("🔍 搜索", use_container_width=True):
    qt = "" if qtype == "全部" else qtype
    st.session_state.search_results = search_questions(qt, keyword, limit=200)

if "search_results" not in st.session_state:
    st.session_state.search_results = []
if "selected_ids" not in st.session_state:
    st.session_state.selected_ids = set()

questions = st.session_state.search_results
if questions:
    st.write(f"共 {len(questions)} 题")

    with st.expander("📦 拼卷模式", expanded=bool(st.session_state.selected_ids)):
        compose_title = st.text_input("拼卷标题", "组合试卷")
        if st.button("📦 合成试卷", type="primary"):
            if st.session_state.selected_ids and compose_title:
                selected = compose_paper(list(st.session_state.selected_ids))
                sections_map = {}
                for q in selected:
                    sec = q["section"]
                    if sec not in sections_map:
                        sections_map[sec] = {"questions": [], "marks": q["marks"], "count": 0, "type": q["qtype"]}
                    sections_map[sec]["questions"].append(q["content"])
                    sections_map[sec]["count"] += 1

                sections_for_fmt = []
                section_names = {"A": "一、", "B": "二、", "C": "三、"}
                marks_sum = 0
                for sk in ["A", "B", "C"]:
                    if sk in sections_map:
                        sd = sections_map[sk]
                        sd["questions"] = "\n\n".join(f"{j+1}. {c}" for j, c in enumerate(sd["questions"]))
                        sections_for_fmt.append({
                            "name": f"{section_names.get(sk, sk)}{sd['type']}",
                            "questions": sd["questions"], "marks": sd["marks"], "count": sd["count"],
                        })
                        marks_sum += sd["marks"] * sd["count"]

                paper = format_paper(compose_title, sections_for_fmt, marks_sum)
                fp = save_paper(paper, "data/output", compose_title)
                pid = str(uuid.uuid4())[:8]
                save_paper_record(pid, compose_title, marks_sum, "120 分钟", "题库拼卷", {})
                log_usage(pid, "compose_paper")
                st.success(f"✅ 已保存入历史：{fp}")
                st.text_area("", paper, height=400)
                with open(fp, "r", encoding="utf-8") as f:
                    st.download_button("📥 下载", f.read(), file_name=f"{compose_title}.txt")

    if st.button("📊 导出全部为 Excel", use_container_width=True):
        fp = export_excel(questions, "题库导出")
        with open(fp, "rb") as f:
            st.download_button("📥 下载 Excel", f.read(), file_name="题库导出.xlsx")

    st.divider()
    for q in questions:
        with st.container():
            cc1, cc2 = st.columns([0.04, 0.96])
            with cc1:
                checked = st.checkbox("", key=f"q_{q['id']}", value=q["id"] in st.session_state.selected_ids)
                if checked:
                    st.session_state.selected_ids.add(q["id"])
                else:
                    st.session_state.selected_ids.discard(q["id"])
            with cc2:
                st.markdown(
                    f'<span style="display:inline-block;background:#DDD6FE;color:#3730A3;'
                    f'padding:2px 8px;border-radius:8px;font-size:12px;margin-right:8px;">{q["qtype"]}</span>'
                    f'<span style="color:#64748B;font-size:13px;">{q["marks"]}分 | {q.get("source_file","")[:20]}</span>',
                    unsafe_allow_html=True,
                )
                st.write(q["content"][:200])
                with st.expander("查看答案 & 解析"):
                    st.write(q["answer"])
                    if q.get("analysis"):
                        st.caption(f"解析：{q['analysis']}")
            st.divider()
else:
    st.info("👆 先生成试卷或点击搜索，题目会自动入库")

"""Step 3 — 出卷：进度生成、预览、多格式导出、覆盖报告"""

import streamlit as st
import uuid
import time
from pathlib import Path

Path("data/output").mkdir(parents=True, exist_ok=True)

from src.rag_engine import RAGEngine
from src.generator import QuestionGenerator
from src.formatter import format_paper, format_answer_only, save_paper
from src.exporter import export_word, export_pdf, export_answer_sheet
from src.db import save_questions, save_paper_record, log_usage
from src.knowledge import compute_coverage
from src.utils import calc_paper_estimate, estimate_tokens
from src.style import inject_global_css
from src.sidebar import render_sidebar
import config

st.set_page_config(page_title="出卷", page_icon="🚀", layout="wide")
inject_global_css()
render_sidebar()

if "wizard_step" not in st.session_state:
    st.session_state.wizard_step = 0

# === 内联函数：展示结果（定义在前，调用在后）===
def _show_paper(p, paper_title):
    label = f" ({p['label']}卷)" if p["label"] else ""

    if p.get("coverage") and p["coverage"]["total"] > 0:
        cov = p["coverage"]
        c1, c2 = st.columns([1, 2])
        with c1:
            st.metric("知识点覆盖率", f"{cov['coverage_rate']}%",
                     f"{cov['covered_count']}/{cov['total']}")
        with c2:
            chips = ""
            for pt in cov.get("covered", [])[:8]:
                chips += f'<span class="badge badge-green">{pt}</span>'
            for pt in cov.get("uncovered", [])[:5]:
                chips += f'<span class="badge badge-red">{pt}</span>'
            st.markdown(chips, unsafe_allow_html=True)

    st.subheader("📥 下载")

    meta = dict(
        school=school, semester=semester, course=course,
        total_score=p.get("total_score", 0), exam_time=exam_time,
        sections_info=[
            {"name": s["name"], "count": s["count"], "marks": s["marks"]}
            for s in sections
        ]
    )

    dw1, dw2, dw3 = st.columns(3)

    try:
        wp = export_word(p["full"], paper_title + label, **meta)
        with open(wp, "rb") as f:
            dw1.download_button("📄 Word 含答案", f.read(),
                               file_name=f"{paper_title}{label}.docx",
                               use_container_width=True, key=f"dw1_{p['label']}",
                               type="primary")
    except Exception:
        pass
    try:
        wp2 = export_word(p["no_answer"], paper_title + label + "_无答案",
                          with_answer=False, **meta)
        with open(wp2, "rb") as f:
            dw2.download_button("📄 Word 无答案", f.read(),
                               file_name=f"{paper_title}{label}_无答案.docx",
                               use_container_width=True, key=f"dw2_{p['label']}",
                               type="primary")
    except Exception:
        pass
    try:
        pp = export_pdf(p["full"], paper_title + label)
        with open(pp, "rb") as f:
            dw3.download_button("📕 PDF", f.read(),
                               file_name=f"{paper_title}{label}.pdf",
                               use_container_width=True, key=f"dw3_{p['label']}")
    except Exception:
        pass

    total_q = sum(s["count"] for s in st.session_state.sections if s["type"] in ("选择题", "判断题"))
    if total_q > 0:
        _, dw4, _ = st.columns([1, 1, 1])
        try:
            asc = export_answer_sheet(total_q, paper_title + label)
            with open(asc, "rb") as f:
                dw4.download_button("📝 答题卡 Excel", f.read(),
                                   file_name=f"{paper_title}{label}_答题卡.xlsx",
                                   use_container_width=True, key=f"as_{p['label']}")
        except Exception:
            pass

    with st.expander("📋 试卷预览"):
        st.text(p["full"])


st.title("🚀 Step 3 · AI 出卷")

if not st.session_state.get("rag_ready") or not st.session_state.get("sections"):
    st.warning("请先完成 Step 1 和 Step 2")
    st.stop()

sections = st.session_state.sections
paper_title = st.session_state.get("paper_title", "期末考试")
exam_time = st.session_state.get("exam_time", "120 分钟")
difficulty = st.session_state.get("difficulty", "medium")
parallel_count = st.session_state.get("parallel_count", 1)
extra_req = st.session_state.get("extra_requirement", "")
school = st.session_state.get("school", "")
semester = st.session_state.get("semester", "")
course = st.session_state.get("course", "")
text = st.session_state.text

with st.expander("📋 配置回顾"):
    st.caption(f"{paper_title} | {exam_time} | 难度：{difficulty} | 平行卷：{parallel_count}")
    for sec in sections:
        st.write(f"• {sec['name']}：{sec['type']} ×{sec['count']}，{sec['marks']}分/题")

if "all_papers" not in st.session_state:
    st.session_state.all_papers = []

if st.button("🚀 开始出卷", type="primary", use_container_width=True):
    if not config.OPENAI_API_KEY:
        st.error("请先在「设置」页配置 API Key")
        st.stop()

    rag = RAGEngine()
    rag.build(text)

    all_papers = []

    for p_idx in range(parallel_count):
        label = chr(65 + p_idx) if p_idx > 0 else ""
        label_display = f" ({label}卷)" if label else ""
        st.subheader(f"正在生成{label_display}...")

        gen = QuestionGenerator(rag, difficulty=difficulty)
        sections_for_gen = [{
            "section": chr(65 + i), "type": s["type"],
            "count": s["count"], "marks": s["marks"],
            "extra_requirement": extra_req,
        } for i, s in enumerate(sections)]

        t0 = time.time()
        results = gen.generate_all_parallel(sections_for_gen, perturb=(p_idx > 0))
        dur_ms = int((time.time() - t0) * 1000)

        progress_bar = st.progress(0)
        results_dict = {}
        all_ok = True
        status_cols = st.columns(len(results))
        for i, r in enumerate(results):
            if r["error"]:
                status_cols[i].error(f"Section {chr(65+i)} 失败")
                all_ok = False
            else:
                results_dict[r["index"]] = r["questions"]
                status_cols[i].success(f"Section {chr(65+i)} ✓")
            progress_bar.progress((i + 1) / len(results))

        if not all_ok:
            continue

        sections_for_fmt = []
        total_score = 0
        for i, sec in enumerate(sections):
            q_text = results_dict.get(i, "")
            sections_for_fmt.append({
                "name": sec["name"], "questions": q_text,
                "marks": sec["marks"], "count": sec["count"],
            })
            total_score += sec["count"] * sec["marks"]

        paper_full = format_paper(paper_title, sections_for_fmt, total_score, exam_time,
                                  with_answer=True, school=school, semester=semester, course=course)
        paper_no_ans = format_paper(paper_title, sections_for_fmt, total_score, exam_time,
                                    with_answer=False, school=school, semester=semester, course=course)
        answer_only = format_answer_only(paper_full)

        paper_id = str(uuid.uuid4())[:8]
        fp_full = save_paper(paper_full, "data/output", f"{paper_title}{label_display}")
        fp_no = save_paper(paper_no_ans, "data/output", f"{paper_title}{label_display}_无答案")
        fp_ans = save_paper(answer_only, "data/output", f"{paper_title}{label_display}_仅答案")

        save_paper_record(paper_id, f"{paper_title}{label_display}", total_score,
                         exam_time, ", ".join(st.session_state.get("file_names", [])),
                         {"sections": sections, "difficulty": difficulty})
        for i, sec in enumerate(sections):
            q_text = results_dict.get(i, "")
            if q_text:
                save_questions(paper_id, chr(65+i), sec["type"], sec["marks"],
                              q_text, ", ".join(st.session_state.get("file_names", [])))
        log_usage(paper_id, "generate_paper", config.MODEL_NAME,
                 estimate_tokens(str(sections)), estimate_tokens(q_text) * 3,
                 0.0, dur_ms)

        coverage = {}
        if st.session_state.get("knowledge_points"):
            all_q = "\n".join(results_dict.get(i, "") for i in range(len(sections)))
            coverage = compute_coverage(st.session_state.knowledge_points, all_q)

        all_papers.append({
            "label": label, "paper_id": paper_id,
            "full": paper_full, "no_answer": paper_no_ans,
            "answer_only": answer_only,
            "fp_full": fp_full, "fp_no": fp_no, "fp_ans": fp_ans,
            "total_score": total_score, "coverage": coverage,
            "results_dict": results_dict,
        })

    st.session_state.all_papers = all_papers
    st.session_state.wizard_step = 3
    st.success(f"已生成 {len(all_papers)} 份试卷 · 耗时 {dur_ms:,}ms")

# 显示结果
if st.session_state.all_papers:
    st.divider()
    papers = st.session_state.all_papers
    if len(papers) > 1:
        tabs = st.tabs([f" {p['label']}卷 " if p['label'] else " 主卷 " for p in papers])
        for tab, p in zip(tabs, papers):
            with tab:
                _show_paper(p, paper_title)
    else:
        _show_paper(papers[0], paper_title)

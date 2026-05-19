"""历史记录：浏览、查看、重下载、删除"""

import streamlit as st
from src.db import list_papers, delete_paper, get_questions_by_paper
from src.formatter import format_paper, format_answer_only, save_paper
from src.exporter import export_word, export_pdf
from src.style import inject_global_css
from src.sidebar import render_sidebar

st.set_page_config(page_title="历史", page_icon="📋", layout="wide")
inject_global_css()
render_sidebar()

st.markdown('<h2>📋 历史记录</h2>', unsafe_allow_html=True)

papers = list_papers(200)

if not papers:
    st.info("暂无历史记录，请先生成试卷")
    st.stop()

st.write(f"共 {len(papers)} 条记录")

for p in papers:
    with st.expander(f"📄 {p['title']} — {p['created_at']} — {p['total_score']} 分"):
        col1, col2, col3 = st.columns(3)
        col1.metric("总分", f"{p['total_score']} 分")
        col2.metric("时间", p["exam_time"])
        col3.metric("来源", p.get("source_file", "-")[:30])

        questions = get_questions_by_paper(p["id"])
        if questions:
            st.caption(f"**题目列表** ({len(questions)} 题)：")
            for q in questions[:10]:
                st.markdown(
                    f'<span style="display:inline-block;background:#E0E7FF;color:#3730A3;'
                    f'padding:1px 7px;border-radius:6px;font-size:11px;margin-right:6px;">{q["qtype"]}</span>'
                    f'<span style="font-size:13px;">{q["content"][:60]}...</span>',
                    unsafe_allow_html=True,
                )

            sections_map = {}
            for q in questions:
                sec = q["section"]
                if sec not in sections_map:
                    sections_map[sec] = {"questions": [], "marks": q["marks"], "count": 0, "type": q["qtype"]}
                sections_map[sec]["questions"].append(q["content"])
                sections_map[sec]["count"] += 1

            section_names = {"A": "一、", "B": "二、", "C": "三、"}
            sects_fmt = []
            for sk in ["A", "B", "C"]:
                if sk in sections_map:
                    sd = sections_map[sk]
                    sd["questions"] = "\n\n".join(f"{i+1}. {c}" for i, c in enumerate(sd["questions"]))
                    sects_fmt.append({
                        "name": f"{section_names.get(sk, sk)}{sd['type']}",
                        "questions": sd["questions"], "marks": sd["marks"], "count": sd["count"],
                    })

            if sects_fmt:
                paper_full = format_paper(p["title"], sects_fmt, p["total_score"], p.get("exam_time", "120"),
                                         with_answer=True)
                paper_no = format_paper(p["title"], sects_fmt, p["total_score"], p.get("exam_time", "120"),
                                       with_answer=False)
                answer_only = format_answer_only(paper_full)

                st.text_area("试卷预览", paper_full, height=250, key=f"ta_hist_{p['id']}")

                da, db, dc, dd, de, df = st.columns(6)
                fp = save_paper(paper_full, "data/output", f"历史_{p['title']}")
                fp_no = save_paper(paper_no, "data/output", f"历史_{p['title']}_无答案")
                fp_ans = save_paper(answer_only, "data/output", f"历史_{p['title']}_仅答案")

                with open(fp, "r", encoding="utf-8") as f:
                    da.download_button("📥 含答案", f.read(), file_name=f"{p['title']}_含答案.txt", key=f"da_{p['id']}")
                with open(fp_no, "r", encoding="utf-8") as f:
                    db.download_button("📥 无答案", f.read(), file_name=f"{p['title']}_无答案.txt", key=f"db_{p['id']}")
                with open(fp_ans, "r", encoding="utf-8") as f:
                    dc.download_button("📥 仅答案", f.read(), file_name=f"{p['title']}_仅答案.txt", key=f"dc_{p['id']}")

                try:
                    wp = export_word(paper_full, p["title"])
                    with open(wp, "rb") as f:
                        dd.download_button("📄 Word", f.read(), file_name=f"{p['title']}.docx", key=f"dd_{p['id']}")
                except Exception:
                    pass
                try:
                    pp = export_pdf(paper_full, p["title"])
                    with open(pp, "rb") as f:
                        de.download_button("📕 PDF", f.read(), file_name=f"{p['title']}.pdf", key=f"de_{p['id']}")
                except Exception:
                    pass
                try:
                    wp2 = export_word(paper_no, p["title"] + "_无答案", with_answer=False)
                    with open(wp2, "rb") as f:
                        df.download_button("📄 Word无答案", f.read(), file_name=f"{p['title']}_无答案.docx", key=f"df_{p['id']}")
                except Exception:
                    pass

        if st.button(f"🗑️ 删除", key=f"del_{p['id']}", type="secondary"):
            delete_paper(p["id"])
            st.rerun()

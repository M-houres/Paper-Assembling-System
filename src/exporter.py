"""Word / PDF / Excel / 答题卡 导出 — 标准试卷排版"""

from datetime import datetime
from pathlib import Path
import re

BOX_CHARS = set("═╔╗╚╝╠╣║─┌┐└┘├┤┬┴┼│")
CN_NUMS = "一二三四五六七八九十"


def _strip_box(s: str) -> str:
    return "".join(ch for ch in s if ch not in BOX_CHARS).strip()


def _is_decor_line(s: str) -> bool:
    if not s:
        return True
    allowed = BOX_CHARS | {" ", "=", "　"}
    return set(s).issubset(allowed)


def _is_section_header(s: str) -> bool:
    """检测 一、选择题... 这样的 Section 标题"""
    return bool(re.match(r'^[一二三四五六七八九十]、', s))


def _num_to_cn(n: int) -> str:
    if 1 <= n <= 10:
        return CN_NUMS[n - 1]
    return str(n)


def export_word(paper_text: str, paper_title: str, with_answer: bool = True,
                school: str = "", semester: str = "", course: str = "",
                total_score: int = 0, exam_time: str = "120 分钟",
                sections_info: list = None) -> str:
    from docx import Document
    from docx.shared import Pt, Cm, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    doc = Document()

    # --- 页面设置 ---
    section_page = doc.sections[0]
    section_page.page_width = Cm(21)
    section_page.page_height = Cm(29.7)
    section_page.top_margin = Cm(2)
    section_page.bottom_margin = Cm(2)
    section_page.left_margin = Cm(2.5)
    section_page.right_margin = Cm(2.5)

    # --- 默认样式 ---
    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    pf = style.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.5

    # ===== 密封线/考生信息区（左侧）=====
    # 简化处理：在正文顶部添加考生信息条
    info_para = doc.add_paragraph()
    info_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    info_para.paragraph_format.space_after = Pt(6)
    run = info_para.add_run("姓名：______________    班级：______________    学号：______________    得分：______")
    run.font.size = Pt(10.5)
    run.font.name = "宋体"
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # 分隔线
    line_para = doc.add_paragraph()
    line_para.paragraph_format.space_after = Pt(2)
    line_para.paragraph_format.space_before = Pt(2)
    run = line_para.add_run("─" * 50)
    run.font.size = Pt(6)
    run.font.color.rgb = RGBColor(128, 128, 128)

    # ===== 标题 =====
    if school:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(school)
        r.font.size = Pt(14)
        r.font.name = "黑体"
        r.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')

    if semester or course:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run("  ".join(filter(None, [semester, course])))
        r.font.size = Pt(12)
        r.font.name = "宋体"
        r.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # 主标题
    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_para.paragraph_format.space_before = Pt(8)
    title_para.paragraph_format.space_after = Pt(8)
    run = title_para.add_run(paper_title)
    run.bold = True
    run.font.size = Pt(18)
    run.font.name = "黑体"
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')

    # ===== 得分表 =====
    if sections_info:
        cols = len(sections_info) + 2
        table = doc.add_table(rows=3, cols=cols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = 'Table Grid'

        # 表头
        table.cell(0, 0).text = "题号"
        table.cell(1, 0).text = "得分"
        for j, sec in enumerate(sections_info):
            table.cell(0, j + 1).text = f"{_num_to_cn(j + 1)}、{sec.get('name', '')}"
            sec_score = sec.get("count", 0) * sec.get("marks", 0)
            table.cell(1, j + 1).text = ""
        table.cell(0, cols - 1).text = "总分"
        table.cell(1, cols - 1).text = ""

        # 合并题号列
        table.cell(0, 0).merge(table.cell(1, 0))
        table.cell(0, cols - 1).merge(table.cell(1, cols - 1))

        # 分值行
        table.cell(2, 0).text = "分值"
        for j, sec in enumerate(sections_info):
            sec_score = sec.get("count", 0) * sec.get("marks", 0)
            table.cell(2, j + 1).text = str(sec_score)
        table.cell(2, cols - 1).text = str(total_score)

        # 居中 + 宋体
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for r in p.runs:
                        r.font.size = Pt(9)
                        r.font.name = "宋体"
                        r.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

        doc.add_paragraph()  # 空行

    # ===== 注意事项 =====
    notes = [
        f"注意事项：",
        f"1. 本试卷考试时间 {exam_time}，满分 {total_score} 分。",
        f"2. 请将答案写在答题纸上，试卷上作答无效。",
        f"3. 考试结束后，试卷和答题纸一并交回。",
    ]
    for note in notes:
        p = doc.add_paragraph(note)
        p.paragraph_format.space_after = Pt(2)
        for r in p.runs:
            r.font.size = Pt(10.5)
            r.font.name = "宋体"
            r.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    doc.add_paragraph()

    # ===== 试题正文 =====
    in_answer_section = False

    for line in paper_text.split("\n"):
        s = _strip_box(line)
        if not s or _is_decor_line(s):
            continue

        # 跳过非答案模式下答案
        if not with_answer:
            ls = s.lstrip()
            if (ls.startswith("【") or ls.startswith("答案") or
                    ls.startswith("参考答案") or ls.startswith("解析") or
                    ls.startswith("评分要点") or ls.startswith("考点")):
                continue

        # 跳过注意事项（已在前面处理好）
        ls = s.lstrip()
        if ls.startswith("注意事项") or ls.startswith("1. 本试卷") or \
           ls.startswith("2. 请将答案") or ls.startswith("3. 考试结束"):
            continue
        # 跳过考生信息
        if ls.startswith("姓名：") or ls.startswith("合计"):
            continue

        # Section 标题
        if _is_section_header(ls):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            r = p.add_run(s)
            r.bold = True
            r.font.size = Pt(13)
            r.font.name = "黑体"
            r.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            continue

        # 题干（数字开头）
        if re.match(r'^\d+[\.．、]', ls):
            p = doc.add_paragraph(s)
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.left_indent = Cm(0.5)
            for r in p.runs:
                r.font.size = Pt(12)
                r.font.name = "宋体"
                r.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        else:
            # 选项 / 答案 / 解析
            p = doc.add_paragraph(s)
            p.paragraph_format.left_indent = Cm(1)
            for r in p.runs:
                r.font.size = Pt(11)
                r.font.name = "宋体"
                r.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # ===== 结束线 =====
    doc.add_paragraph()
    end_para = doc.add_paragraph()
    end_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = end_para.add_run("=== 试卷到此结束 ===")
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(128, 128, 128)

    Path("data/output").mkdir(parents=True, exist_ok=True)
    output = f"data/output/{paper_title}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
    doc.save(output)
    return output


def export_pdf(paper_text: str, paper_title: str) -> str:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    import os

    font_name = "Helvetica"
    font_size = 9
    title_size = 16
    section_size = 12

    for fp, fn in [
        ("C:/Windows/Fonts/simsun.ttc", "SimSun"),
        ("C:/Windows/Fonts/msyh.ttc", "YaHei"),
        ("C:/Windows/Fonts/simhei.ttf", "SimHei"),
        ("C:/Windows/Fonts/simkai.ttf", "KaiTi"),
    ]:
        if os.path.exists(fp):
            try:
                pdfmetrics.registerFont(TTFont(fn, fp))
                font_name = fn
                break
            except Exception:
                continue

    Path("data/output").mkdir(parents=True, exist_ok=True)
    output = f"data/output/{paper_title}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    c = canvas.Canvas(output, pagesize=A4)
    width, height = A4
    left_margin = 50
    right_margin = 50
    usable_width = width - left_margin - right_margin
    y = height - 50
    page = 1

    def _char_width(fn: str, sz: float, text: str) -> float:
        w = 0.0
        for ch in text:
            if '\u4e00' <= ch <= '\u9fff' or '\u3000' <= ch <= '\u303f' or '\uff00' <= ch <= '\uffef':
                w += sz
            else:
                w += sz * 0.5
        return w

    def _wrap_text(text: str, fn: str, sz: float, max_w: float) -> list[str]:
        lines = []
        cur = ""
        for ch in text:
            if _char_width(fn, sz, cur + ch) > max_w:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        return lines if lines else [""]

    def _new_page():
        nonlocal y, page
        c.showPage()
        page += 1
        c.setFont(font_name, 10)
        c.drawRightString(width - 40, 20, f"- {page} -")
        return height - 50

    # 标题
    c.setFont(font_name, title_size)
    title_w = _char_width(font_name, title_size, paper_title)
    c.drawString((width - title_w) / 2, y, paper_title)
    y -= 30

    for line in paper_text.split("\n"):
        s = _strip_box(line)
        if not s or _is_decor_line(s):
            continue

        if _is_section_header(s):
            c.setFont(font_name, section_size)
        else:
            c.setFont(font_name, font_size)

        wrapped = _wrap_text(s, font_name, c._fontsize, usable_width)

        for wline in wrapped:
            if y < 50:
                y = _new_page()
            if _is_section_header(s):
                c.setFont(font_name, section_size)
            else:
                c.setFont(font_name, font_size)
            c.drawString(left_margin, y, wline)
            y -= 15 if c._fontsize == section_size else 13

    c.save()
    return output


def export_excel(questions: list[dict], filename: str) -> str:
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "题库"
    ws.append(["序号", "题型", "分值", "题目", "答案", "解析"])

    for i, q in enumerate(questions, 1):
        ws.append([
            i,
            q.get("qtype", ""),
            q.get("marks", 0),
            q.get("content", ""),
            q.get("answer", ""),
            q.get("analysis", ""),
        ])

    Path("data/output").mkdir(parents=True, exist_ok=True)
    output = f"data/output/{filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    wb.save(output)
    return output


def export_answer_sheet(question_count: int, title: str) -> str:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, Border, Side
    wb = Workbook()
    ws = wb.active
    ws.title = "答题卡"

    ws.merge_cells("A1:E1")
    ws["A1"] = f"{title} — 答题卡"
    ws["A1"].font = Font(size=16, bold=True)
    ws["A1"].alignment = Alignment(horizontal="center")

    ws["A2"] = "姓名：________  班级：________  学号：________"
    ws.merge_cells("A2:E2")

    thin = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin'))

    ws.append([])
    ws.append(["题号", "A", "B", "C", "D"])
    for cell in ws[4]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    for i in range(1, question_count + 1):
        ws.append([str(i), "", "", "", ""])
        for cell in ws[ws.max_row]:
            cell.border = thin
            cell.alignment = Alignment(horizontal="center")

    Path("data/output").mkdir(parents=True, exist_ok=True)
    output = f"data/output/{title}_答题卡_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    wb.save(output)
    return output

"""格式化输出：标准试卷排版"""

from datetime import datetime
from pathlib import Path

W = 76  # 正文宽度


def _sep() -> str:
    return "─" * W


def _center(text: str) -> str:
    pad = max((W - len(text)) // 2, 0)
    return " " * pad + text


def _fill_line(label: str, placeholder: str) -> str:
    """带下划线的填写行，如：姓名：________"""
    return f"{label}{placeholder}"


def _draw_table(headers: list[str], rows: list[list], col_widths: list[int]) -> list[str]:
    """画 ASCII 表格"""
    lines = []
    sep_line = "┌" + "┬".join("─" * w for w in col_widths) + "┐"
    mid_line = "├" + "┼".join("─" * w for w in col_widths) + "┤"
    bot_line = "└" + "┴".join("─" * w for w in col_widths) + "┘"

    def _row(vals):
        return "│" + "│".join(str(v).center(w) for v, w in zip(vals, col_widths)) + "│"

    lines.append("  " + sep_line)
    lines.append("  " + _row(headers))
    lines.append("  " + mid_line)
    for r in rows:
        lines.append("  " + _row(r))
    lines.append("  " + bot_line)
    return lines


def format_paper(title: str, sections: list[dict], total_score: int,
                 time: str = "120 分钟", with_answer: bool = True,
                 school: str = "", semester: str = "", course: str = "") -> str:
    lines = []

    # ===== 学校 / 学期 / 科目 =====
    if school:
        lines.append(_center(school))
    if semester or course:
        meta = "  ".join(filter(None, [semester, course]))
        lines.append(_center(meta))
    lines.append("")

    # ===== 试卷标题 =====
    lines.append(_sep())
    lines.append(_center(title))
    lines.append(_sep())
    lines.append("")

    # ===== 考生信息 =====
    lines.append("  姓名：__________    班级：__________    学号：__________")
    lines.append("")

    # ===== 得分表 =====
    table_rows = []
    for i, sec in enumerate(sections):
        sec_score = sec.get("count", 0) * sec.get("marks", 0)
        table_rows.append([
            _num_to_cn(i + 1),
            sec.get("name", ""),
            str(sec_score),
            ""
        ])

    if table_rows:
        lines.extend(_draw_table(
            ["题号", "题型", "分值", "得分"],
            table_rows,
            [6, 32, 8, 10]
        ))
    lines.append(f"                           合计{' ' * 22}{total_score}")
    lines.append("")

    # ===== 注意事项 =====
    lines.append("  注意事项：")
    lines.append(f"  1. 本试卷考试时间 {time}，满分 {total_score} 分。")
    lines.append(f"  2. 请将答案写在答题纸上，试卷上作答无效。")
    lines.append(f"  3. 考试结束后，试卷和答题纸一并交回。")
    lines.append("")

    # ===== 各 Section =====
    for i, sec in enumerate(sections):
        sec_score = sec.get("count", 0) * sec.get("marks", 0)
        lines.append(_sep())
        lines.append(f"  {_num_to_cn(i + 1)}、{sec['name']}"
                     f"（每题 {sec['marks']} 分，共 {sec.get('count', '')} 题，"
                     f"共 {sec_score} 分）")
        lines.append(_sep())
        lines.append("")

        questions = sec.get("questions", "").strip()
        for line in questions.split("\n"):
            ls = line.strip()
            if not ls:
                lines.append("")
                continue

            # 题号开头的行 → 题目行
            if ls[0].isdigit() and (". " in ls[:5] or "．" in ls[:5] or "、" in ls[:3]):
                lines.append(f"  {ls}")
            elif ls.startswith("答案") or ls.startswith("参考答案"):
                if with_answer:
                    lines.append(f"      【{ls}】")
            elif ls.startswith("解析") or ls.startswith("评分要点") or ls.startswith("考点"):
                if with_answer:
                    lines.append(f"      {ls}")
            else:
                if with_answer:
                    lines.append(f"      {ls}")
        lines.append("")

    # ===== 结束 =====
    lines.append(_sep())
    lines.append(_center("=== 试卷到此结束 ==="))
    lines.append(_sep())
    return "\n".join(lines)


def format_answer_only(full_text: str) -> str:
    lines = []
    for line in full_text.split("\n"):
        s = line.strip()
        if s.startswith("【") and ("答案" in s or "参考" in s):
            lines.append(s)
        if ("答案" in s or "解析" in s or "评分要点" in s) and not s.startswith("【"):
            lines.append(s)
    return "\n".join(lines) if lines else "未找到答案内容"


def save_paper(content: str, output_dir: str, title: str) -> str:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = f"{output_dir}/{title}_{timestamp}.txt"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath


def _num_to_cn(n: int) -> str:
    """数字转中文序号（一～十）"""
    nums = "一二三四五六七八九十"
    if 1 <= n <= 10:
        return nums[n - 1]
    return str(n)

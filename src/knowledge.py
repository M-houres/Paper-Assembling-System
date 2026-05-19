"""知识点提取 + 覆盖报告 + 思维导图数据"""

import json
import config
from src.utils import get_client


def extract_knowledge_points(text: str) -> list[str]:
    """用 AI 从教材提取知识点清单"""
    client = get_client()
    response = client.chat.completions.create(
        model=config.MODEL_NAME,
        messages=[{
            "role": "user",
            "content": (
                "你是一位资深教材分析专家。请从以下教材内容中提取所有重要知识点，"
                "以 JSON 数组格式返回，每个元素是一个知识点名称（10字以内）。"
                "只返回 JSON 数组，不要其他内容。\n\n教材内容：\n" + text[:8000]
            ),
        }],
        temperature=0.3,
        max_tokens=2000,
    )
    try:
        raw = response.choices[0].message.content.strip()
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception:
        raise RuntimeError(f"知识点解析失败，AI 返回格式异常：{raw[:200]}")


def extract_knowledge_tree(text: str) -> list[dict]:
    """提取知识点树结构（父子关系），用于思维导图"""
    client = get_client()
    response = client.chat.completions.create(
        model=config.MODEL_NAME,
        messages=[{
            "role": "user",
            "content": (
                "请分析以下教材内容的知识结构，返回 JSON 数组。"
                "每个元素格式：{\"name\": \"章节/知识点名\", \"children\": [{\"name\": \"子知识点\"}, ...]}。"
                "只返回 JSON，不要其他内容。\n\n教材内容：\n" + text[:6000]
            ),
        }],
        temperature=0.3,
        max_tokens=3000,
    )
    try:
        raw = response.choices[0].message.content.strip()
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception:
        return [{"name": "知识点", "children": [{"name": p} for p in extract_knowledge_points(text)]}]


def compute_coverage(points: list[str], questions_text: str) -> dict:
    """计算知识点覆盖情况"""
    covered = []
    uncovered = []
    for pt in points:
        found = False
        for q_line in questions_text.split("\n"):
            if len(pt) >= 2 and pt in q_line:
                found = True
                break
        if found:
            covered.append(pt)
        else:
            uncovered.append(pt)
    total = len(points)
    return {
        "total": total,
        "covered_count": len(covered),
        "coverage_rate": round(len(covered) / total * 100, 1) if total > 0 else 0,
        "covered": covered,
        "uncovered": uncovered,
    }

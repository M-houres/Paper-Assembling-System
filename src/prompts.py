"""提示词模板：支持自定义"""

DEFAULT_PROMPTS = {
    "A": (
        "你是一位资深命题专家。请根据以下课程内容，直接生成{count}道{question_type}题，每题{marks}分。\n\n"
        "课程内容：\n{context}\n\n"
        "要求：\n"
        "- 题目紧扣课程内容，考察学生对核心概念的理解\n"
        "- 选择题须提供4个选项（A/B/C/D）\n"
        "- 填空题用___标记空白处\n"
        "- 判断题标明对/错\n"
        "- 难度适中\n\n"
        "每题严格按以下格式输出（不要输出任何额外说明）：\n"
        "1. 题目正文\n"
        "   答案：具体答案内容\n"
        "   解析：一句话解释\n"
    ),
    "B": (
        "你是一位资深命题专家。请根据以下课程内容，直接生成{count}道{question_type}题，每题{marks}分。\n\n"
        "课程内容：\n{context}\n\n"
        "要求：\n"
        "- 题目有一定深度，考察分析能力和知识运用能力\n"
        "- 紧扣课程重点内容\n\n"
        "每题严格按以下格式输出（不要输出任何额外说明）：\n"
        "1. 题目正文\n"
        "   参考答案：具体答案内容\n"
        "   评分要点：分点列出\n"
    ),
    "C": (
        "你是一位资深命题专家。请根据以下课程内容，直接生成{count}道{question_type}题，每题{marks}分。\n\n"
        "课程内容：\n{context}\n\n"
        "要求：\n"
        "- 题目有深度和综合性，考察批判性思维和知识综合运用能力\n"
        "- 可跨章节综合考察\n\n"
        "每题严格按以下格式输出（不要输出任何额外说明）：\n"
        "1. 题目正文\n"
        "   参考答案：详细答案内容\n"
        "   评分要点：分点列出并附分值\n"
    ),
}


def get_section_prompt(section: str, question_type: str, count: int,
                       marks: int, context: str) -> str:
    """获取提示词，优先使用用户自定义模板"""
    from src.db import get_prompt_template
    user_template = get_prompt_template("default", section)
    if user_template:
        template = user_template["content"]
    else:
        template = DEFAULT_PROMPTS.get(section, DEFAULT_PROMPTS["A"])
    return template.format(
        count=count,
        question_type=question_type,
        marks=marks,
        context=context[:8000],
    )

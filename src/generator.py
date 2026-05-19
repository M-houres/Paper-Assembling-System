"""题目生成器：并行出题 + 重试"""

import socket
import httpx
from concurrent.futures import ThreadPoolExecutor, as_completed
import config
from src.prompts import get_section_prompt
from src.utils import retry_api_call

# DNS 多 IP 兜底：DeepSeek CDN 部分节点可能不可用
_DEEPSEEK_IPS = ["60.165.20.182", "113.142.27.193"]
_orig_getaddrinfo = socket.getaddrinfo

def _patch_dns(host, port, family=0, type=0, proto=0, flags=0):
    if host == "api.deepseek.com":
        results = []
        for ip in _DEEPSEEK_IPS:
            results.extend(_orig_getaddrinfo(ip, port, family, type, proto, flags))
        # 追加原始解析（含可能不可用的 IP）
        results.extend(_orig_getaddrinfo(host, port, family, type, proto, flags))
        return results
    return _orig_getaddrinfo(host, port, family, type, proto, flags)

socket.getaddrinfo = _patch_dns


def _make_openai_client():
    if not config.OPENAI_API_KEY:
        raise RuntimeError("未配置 API Key，请先到「设置」页配置模型和 Key")
    from openai import OpenAI
    return OpenAI(
        api_key=config.OPENAI_API_KEY,
        base_url=config.OPENAI_BASE_URL,
        http_client=httpx.Client(verify=False),
        timeout=120,
    )


def _clean_ai_output(text: str) -> str:
    """清除 AI 输出中残留的空占位符和提示指令"""
    lines = []
    for line in text.split("\n"):
        s = line.strip()
        # 跳过纯格式占位行
        if s in ("参考答案：", "答案：", "解析：", "评分要点：",
                 "参考答案:", "答案:", "解析:", "评分要点:",
                 "**参考答案：**", "**答案：**", "**解析：**", "**评分要点：**",
                 "参考答案：无", "答案：无", "解析：无"):
            continue
        # 跳过模板残留
        if s == "请按照以下格式输出：(" or s == "[题目内容]" or s.startswith("要求：") and len(s) < 10:
            continue
        lines.append(line)
    return "\n".join(lines).strip()


class QuestionGenerator:
    def __init__(self, rag_engine, on_section_done=None, difficulty: str = "medium"):
        self.rag = rag_engine
        self.client = _make_openai_client()
        self.on_section_done = on_section_done
        self.model_name = config.MODEL_NAME
        self.difficulty = difficulty

    def generate_section(self, section: str, question_type: str,
                         count: int, marks: int,
                         extra_requirement: str = "",
                         perturb: bool = False) -> str:

        # 动态检索 query：按题型匹配不同关键词
        type_keywords = {
            "选择题": "定义 分类 特征 概念 区别",
            "填空题": "术语 关键参数 核心概念 数值",
            "判断题": "定义 性质 特征 原理 条件",
            "简答题": "概念 原理 过程 原因 关系",
            "名词解释": "定义 概念 含义 特征",
            "计算题": "公式 计算 推导 参数 数值",
            "论述题": "原理 关系 影响 分析 论证",
            "案例分析": "问题 原因 方案 措施 评价",
            "综合分析题": "原理 关系 影响 分析 综合",
        }
        type_kw = type_keywords.get(question_type, "核心概念 重点知识")

        if self.difficulty == "easy":
            type_kw += " 基础 入门 概念"
        elif self.difficulty == "hard":
            type_kw += " 深度 综合 应用 论证"

        if perturb:
            import random
            perturb_words = ["重要", "核心", "关键", "重点", "难点", "要点", "考点"]
            type_kw = f"{random.choice(perturb_words)} {type_kw}"

        context = self.rag.retrieve(type_kw)

        prompt = get_section_prompt(section, question_type, count, marks, context)

        if extra_requirement:
            prompt += f"\n\n额外要求：{extra_requirement}"

        # 难度调整 temperature
        temp = config.TEMPERATURE
        if self.difficulty == "easy":
            temp = min(temp, 0.5)
        elif self.difficulty == "hard":
            temp = max(temp, 0.9)

        def _call():
            return self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=temp,
                max_tokens=config.MAX_TOKENS,
            )

        response = retry_api_call(_call, max_retries=3)
        return _clean_ai_output(response.choices[0].message.content.strip())

    def generate_all_parallel(self, sections_data: list[dict],
                              perturb: bool = False) -> list[dict]:
        results = []

        def _do(idx, sec):
            try:
                questions = self.generate_section(
                    section=sec["section"],
                    question_type=sec["type"],
                    count=sec["count"],
                    marks=sec["marks"],
                    extra_requirement=sec.get("extra_requirement", ""),
                    perturb=perturb,
                )
                return {"index": idx, "questions": questions, "error": None}
            except Exception as e:
                return {"index": idx, "questions": "", "error": str(e)}

        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = {executor.submit(_do, i, sec): i for i, sec in enumerate(sections_data)}
            for future in as_completed(futures):
                r = future.result()
                results.append(r)
                if self.on_section_done:
                    self.on_section_done(r["index"], r["questions"], r["error"])

        results.sort(key=lambda x: x["index"])
        return results

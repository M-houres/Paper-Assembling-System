"""公共工具：重试、Token估算、费用、Simhash 去重"""

import time
import hashlib
import socket
import httpx
import config
from openai import OpenAI

# DNS 多 IP 兜底
_DEEPSEEK_IPS = ["60.165.20.182", "113.142.27.193"]
_orig_getaddrinfo = socket.getaddrinfo

def _patch_dns(host, port, family=0, type=0, proto=0, flags=0):
    if host == "api.deepseek.com":
        results = []
        for ip in _DEEPSEEK_IPS:
            results.extend(_orig_getaddrinfo(ip, port, family, type, proto, flags))
        results.extend(_orig_getaddrinfo(host, port, family, type, proto, flags))
        return results
    return _orig_getaddrinfo(host, port, family, type, proto, flags)

socket.getaddrinfo = _patch_dns

TOKEN_FACTOR = 2.0

PRICING = {
    "deepseek-chat":     {"input": 1, "output": 2},
    "deepseek-reasoner": {"input": 4, "output": 16},
    "qwen-plus":         {"input": 0.8, "output": 2},
    "qwen-max":          {"input": 2.5, "output": 10},
    "gpt-4o":            {"input": 2.5, "output": 10},
    "gpt-4o-mini":       {"input": 0.15, "output": 0.6},
    "glm-4-flash":       {"input": 0.1, "output": 0.1},
    "glm-4-plus":        {"input": 1, "output": 1},
    "Baichuan4":         {"input": 0.8, "output": 0.8},
    "moonshot-v1-8k":    {"input": 0.8, "output": 0.8},
    "deepseek-ai/DeepSeek-V3": {"input": 1, "output": 2},
    "Qwen/Qwen2.5-7B-Instruct": {"input": 0.5, "output": 1},
}


def estimate_tokens(text: str) -> int:
    return int(len(text) * TOKEN_FACTOR)


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    pricing = PRICING.get(model, {"input": 1, "output": 2})
    cost = (input_tokens * pricing["input"] + output_tokens * pricing["output"]) / 1_000_000
    return round(cost, 6)


def calc_paper_estimate(sections_data: list[dict], context_chars: int,
                        model: str | None = None) -> dict:
    """独立函数：预估出卷 Token 与费用"""
    model = model or config.MODEL_NAME
    prompt_overhead = 500
    input_tokens = estimate_tokens("组卷任务" * 3) + estimate_tokens("试题" * (context_chars // 100)) + prompt_overhead
    output_tokens = sum(s["count"] * 350 for s in sections_data)
    cost = estimate_cost(model, input_tokens, output_tokens)
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "estimated_cost_yuan": cost,
        "model": model,
    }


def get_client() -> OpenAI:
    if not config.OPENAI_API_KEY:
        raise RuntimeError("未配置 API Key，请先到「设置」页配置模型和 Key")
    return OpenAI(
        api_key=config.OPENAI_API_KEY,
        base_url=config.OPENAI_BASE_URL,
        http_client=httpx.Client(verify=False),
        timeout=120,
    )


def retry_api_call(func, max_retries: int = 3, base_delay: float = 1.0):
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(base_delay * (2 ** attempt))
            else:
                raise e


def simhash(text: str, n_bits: int = 64) -> int:
    """简单 Simhash，用于题库去重"""
    words = text.replace("\n", " ").replace("  ", " ").split(" ")
    v = [0] * n_bits
    for w in words:
        h = int(hashlib.md5(w.encode()).hexdigest(), 16) & ((1 << n_bits) - 1)
        for j in range(n_bits):
            if h & (1 << j):
                v[j] += 1
            else:
                v[j] -= 1
    result = 0
    for j in range(n_bits):
        if v[j] > 0:
            result |= 1 << j
    return result


def hamming_distance(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def is_duplicate(text1: str, text2: str, threshold: int = 8) -> bool:
    """True 表示 text1 和 text2 很可能是重复题目"""
    h1 = simhash(text1)
    h2 = simhash(text2)
    return hamming_distance(h1, h2) <= threshold

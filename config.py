"""配置模块：多模型支持 + 自定义设置"""

import os
import json
from pathlib import Path

# 预设模型列表
PRESET_MODELS = [
    {"name": "DeepSeek", "base_url": "https://api.deepseek.com", "models": ["deepseek-chat", "deepseek-reasoner"]},
    {"name": "硅基流动", "base_url": "https://api.siliconflow.cn/v1", "models": ["deepseek-ai/DeepSeek-V3", "Qwen/Qwen2.5-7B-Instruct"]},
    {"name": "火山引擎", "base_url": "https://ark.cn-beijing.volces.com/api/v3", "models": ["需要接入点ID"]},
    {"name": "OpenRouter", "base_url": "https://openrouter.ai/api/v1", "models": ["deepseek/deepseek-chat"]},
    {"name": "通义千问", "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "models": ["qwen-plus", "qwen-max"]},
    {"name": "智谱GLM", "base_url": "https://open.bigmodel.cn/api/paas/v4", "models": ["glm-4-flash", "glm-4-plus"]},
    {"name": "百川", "base_url": "https://api.baichuan-ai.com/v1", "models": ["Baichuan4"]},
    {"name": "Moonshot", "base_url": "https://api.moonshot.cn/v1", "models": ["moonshot-v1-8k"]},
    {"name": "自定义", "base_url": "", "models": []},
]

_CONFIG_PATH = Path.home() / ".ai_exam_generator" / "config.json"

# 默认值（首次运行时使用，用户保存后会覆盖）
OPENAI_API_KEY = ""
OPENAI_BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"
TEMPERATURE = 0.7
MAX_TOKENS = 4096
CHUNK_SIZE = 600
CHUNK_OVERLAP = 100
DEFAULT_TIME = "120 分钟"


def load_config():
    """从文件加载保存的配置"""
    global OPENAI_API_KEY, OPENAI_BASE_URL, MODEL_NAME
    if _CONFIG_PATH.exists():
        try:
            cfg = json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
            OPENAI_API_KEY = cfg.get("api_key", OPENAI_API_KEY)
            OPENAI_BASE_URL = cfg.get("base_url", OPENAI_BASE_URL)
            MODEL_NAME = cfg.get("model_name", MODEL_NAME)
        except Exception:
            pass


def save_config():
    """保存当前配置到文件"""
    _CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    _CONFIG_PATH.write_text(
        json.dumps({
            "api_key": OPENAI_API_KEY,
            "base_url": OPENAI_BASE_URL,
            "model_name": MODEL_NAME,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


# 加载持久化配置
load_config()

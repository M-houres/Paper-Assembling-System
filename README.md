# AI 智能组卷系统 Pro

上传教材 → 配置结构 → AI 生成 → 多格式导出（Word / PDF / 答题卡）

## 快速开始

```bash
# 1. 克隆
git clone https://github.com/M-houres/Paper-Assembling-System.git
cd Paper-Assembling-System

# 2. 创建虚拟环境（可选）
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Mac/Linux

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动
streamlit run main.py
```

浏览器打开 `http://localhost:8501`，在设置页配置 API Key。

## 打包为 exe（Windows）

```bash
.venv\Scripts\python -m PyInstaller pyinstaller.spec --noconfirm --clean
```

产物在 `dist\AI智能组卷系统.exe`，单文件自包含，无需安装 Python。

## 多平台

| 平台 | 方式 |
|------|------|
| Windows | 源码运行 或 下载 exe |
| macOS | 源码运行（`pip install -r requirements.txt && streamlit run main.py`） |
| Linux | 同上 |

## 项目结构

```
├── main.py           # Streamlit 主入口
├── launcher.py       # 桌面启动器（exe 入口）
├── config.py         # 配置模块
├── pages/            # Streamlit 多页面
├── src/              # 核心逻辑
│   ├── exporter.py   # Word/PDF/Excel 导出
│   ├── formatter.py  # 试卷排版
│   ├── generator.py  # AI 出题
│   ├── rag_engine.py # 知识检索
│   ├── db.py         # SQLite 数据库
│   └── ...
├── data/             # 数据目录
├── .streamlit/       # Streamlit 主题配置
├── pyinstaller.spec  # PyInstaller 打包配置
└── requirements.txt  # 依赖清单
```

## 支持的 AI 模型

- DeepSeek
- 硅基流动 (SiliconFlow)
- 火山引擎
- 通义千问
- 智谱 GLM
- 百川 / Moonshot / OpenRouter
- 兼容 OpenAI API 的自定义模型

# AI 智能组卷系统 Pro

[![Platform](https://img.shields.io/badge/Windows-64bit-blue)](https://github.com/M-houres/Paper-Assembling-System)
[![Python](https://img.shields.io/badge/Python-3.10%2B-green)](https://python.org)

**上传教材 → AI 分析知识点 → 配置题型结构 → 一键批量出卷 → 导出 Word/PDF/答题卡**

告别手工组卷，让 AI 帮你快速生成标准格式的考试试卷。

---

## 功能一览

| 模块 | 说明 |
|------|------|
| 📄 **教材上传** | 批量上传 PDF / TXT，AI 自动提取知识点树 |
| ⚙️ **组卷配置** | 自由增减 Section，自定义题型、数量、分值、难度 |
| 🚀 **AI 出卷** | 并行调用 LLM 生成题目，支持 1-5 份平行卷 |
| 📊 **知识点覆盖** | 出卷后自动计算覆盖率，红色标注未考查知识点 |
| 📥 **标准导出** | Word（标准试卷排版）、PDF、答题卡 Excel |
| 📚 **题库管理** | 累积题库、关键词搜索、拼卷、Excel 导出 |
| 📋 **历史记录** | 浏览已生成试卷、重新下载、删除 |
| 🔧 **模型设置** | 8 个预设 AI 平台 + 自定义 OpenAI 兼容 API |

### 支持的题型

选择题 · 填空题 · 判断题 · 简答题 · 名词解释 · 计算题
论述题 · 案例分析 · 综合分析题 · 实验设计题 · 读图题 · 编程题

### 支持的 AI 模型

| 平台 | 模型 |
|------|------|
| **DeepSeek** | `deepseek-chat` · `deepseek-reasoner` |
| **硅基流动** | `DeepSeek-V3` · `Qwen2.5-7B` |
| **火山引擎** | 需接入点 ID |
| **通义千问** | `qwen-plus` · `qwen-max` |
| **智谱 GLM** | `glm-4-flash` · `glm-4-plus` |
| **百川** | `Baichuan4` |
| **Moonshot** | `moonshot-v1-8k` |
| **OpenRouter** | `deepseek/deepseek-chat` |
| **自定义** | 任意 OpenAI 兼容 API |

---

## 快速开始

### 方式一：直接运行（推荐开发者）

```bash
git clone https://github.com/M-houres/Paper-Assembling-System.git
cd Paper-Assembling-System

pip install -r requirements.txt
streamlit run main.py
```

浏览器打开 `http://localhost:8501`，在 **设置** 页配置 API Key 即可使用。

### 方式二：下载 exe（Windows 普通用户）

到 [Releases](https://github.com/M-houres/Paper-Assembling-System/releases) 页面下载 `AI智能组卷系统.exe`，双击运行。

- 无需安装 Python 或任何依赖
- 自带 Streamlit 服务，自动打开浏览器
- 首次使用需在设置页填 API Key

---

## 📖 使用指南（源码运行）

克隆项目后只需 **5 步**：

### 1. 环境准备

```bash
# 需要 Python 3.10 或更高版本
python --version
# 如果没有，去 https://python.org 下载安装（勾选 ✓ Add to PATH）
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 启动

```bash
streamlit run main.py
```

浏览器自动打开 `http://localhost:8501`

### 4. 配置 API Key

进入左侧 **🔧 设置** 页面：
- 选择一个模型平台（推荐 DeepSeek，便宜好用）
- 填入 API Key（去对应平台注册获取，DeepSeek 新用户送免费额度）
- 点击保存

### 5. 开始出卷

按首页①②③步骤操作：
1. **上传教材** — 拖入 PDF 或 TXT 文件，AI 自动提取知识点
2. **配置组卷** — 设标题/时间/难度，增减 Section，选题型和数量
3. **AI 出卷** — 点击「开始出卷」，等待生成，下载 Word/PDF/答题卡

### ⚠️ 常见问题

| 问题 | 解决 |
|------|------|
| 没 API Key | DeepSeek 注册送额度：[platform.deepseek.com](https://platform.deepseek.com) |
| Mac 报错 `PIL` | `pip install Pillow` |
| 提示词模板想改 | 设置页 → 提示词模板 → 自定义 |
| 出卷失败 | 检查 API Key 是否填对，切换到「自定义」试其他 API |

---

## 打包 exe（Windows）

```bash
.venv\Scripts\python -m PyInstaller pyinstaller.spec --noconfirm --clean
```

产物：`dist\AI智能组卷系统.exe`（约 200MB，单文件自包含）

---

## 多平台

| 平台 | 方式 |
|------|------|
| Windows | 源码运行 或 下载 exe |
| macOS | 源码运行：`pip install -r requirements.txt && streamlit run main.py` |
| Linux | 同上 |

---

## 项目结构

```
├── main.py              # Streamlit 主入口
├── launcher.py          # 桌面启动器（exe 入口，负责启动 streamlit + 打开浏览器）
├── config.py            # 配置模块（模型列表、API 持久化）
├── pages/               # Streamlit 多页面
│   ├── 1_📄_教材.py      # 上传教材 & AI 分析
│   ├── 2_⚙️_配置.py      # 组卷结构配置
│   ├── 3_🚀_出卷.py      # AI 出卷 & 下载
│   ├── 4_📚_题库.py      # 题库管理
│   ├── 5_📋_历史.py      # 历史记录
│   └── 6_🔧_设置.py      # 模型 & Key 设置
├── src/                 # 核心逻辑
│   ├── rag_engine.py    # RAG 检索增强（jieba 分词 + BM25 + 文本分块）
│   ├── generator.py     # AI 出题引擎（并行调用 LLM）
│   ├── prompts.py       # 提示词模板（基础/分析/综合三级难度）
│   ├── exporter.py      # Word/PDF/答题卡 导出
│   ├── formatter.py     # 标准试卷排版
│   ├── db.py            # SQLite 数据库
│   ├── knowledge.py     # 知识点提取 & 覆盖率计算
│   ├── loader.py        # PDF/TXT 文件解析
│   ├── style.py         # 全局 CSS 样式
│   ├── sidebar.py       # 共享侧边栏
│   └── utils.py         # 工具函数（SimHash 去重等）
├── .streamlit/          # Streamlit 主题配置
├── data/                # 示例数据
├── pyinstaller.spec     # PyInstaller 打包配置
└── requirements.txt     # Python 依赖清单
```

---

## 技术栈

- **前端框架**：Streamlit
- **AI 引擎**：OpenAI 兼容 API（支持 8 个平台）
- **RAG 检索**：jieba 分词 + BM25 + RecursiveCharacterTextSplitter
- **文档解析**：PyPDF2、python-docx
- **文档生成**：python-docx（Word）、ReportLab（PDF）、openpyxl（Excel）
- **数据库**：SQLite
- **打包**：PyInstaller

import json
import os
import urllib3
urllib3.disable_warnings()
import warnings
warnings.filterwarnings("ignore")

# 加载 opencode 的 API key
cfg = os.path.expanduser("~/.local/share/opencode/auth.json")
with open(cfg) as f:
    auth = json.load(f)

os.environ["OPENAI_API_KEY"] = auth["deepseek"]["key"]

from src.loader import load_document
from src.rag_engine import RAGEngine
from src.generator import QuestionGenerator
from src.formatter import format_paper, save_paper

# 模拟教材内容
sample_text = """
第一章 计算机网络概述

计算机网络是指将地理位置不同的多台计算机及外部设备，通过通信线路连接起来，实现资源共享和信息传递的系统。

1.1 计算机网络的分类

按覆盖范围可分为：
- 局域网（LAN）：覆盖范围在几公里以内，如一个办公室、一栋楼
- 城域网（MAN）：覆盖范围在一个城市内
- 广域网（WAN）：覆盖范围可达一个国家甚至全球

1.2 OSI 七层模型

OSI 参考模型将网络通信分为七个层次：
(1) 物理层：负责比特流的传输，定义了电气特性、机械特性等
(2) 数据链路层：负责帧的传输，提供差错控制和流量控制
(3) 网络层：负责路由选择和分组转发，核心协议是 IP
(4) 传输层：提供端到端的可靠传输，核心协议是 TCP 和 UDP
(5) 会话层：管理会话的建立、维护和终止
(6) 表示层：数据的表示、加密和压缩
(7) 应用层：为用户提供网络应用服务，如 HTTP、FTP、SMTP

1.3 TCP/IP 协议族

TCP/IP 是互联网的核心协议，分为四层：
- 网络接口层：对应 OSI 的物理层和数据链路层
- 网际层（IP 层）：对应 OSI 的网络层，负责寻址和路由
- 传输层：对应 OSI 的传输层，TCP 提供可靠传输，UDP 提供不可靠传输
- 应用层：对应 OSI 的会话层、表示层和应用层

TCP 三次握手过程：
1. 客户端发送 SYN=1, seq=x 到服务器
2. 服务器回复 SYN=1, ACK=1, seq=y, ack=x+1
3. 客户端发送 ACK=1, seq=x+1, ack=y+1

1.4 IP 地址

IP 地址是互联网上设备的唯一标识，分为 IPv4 和 IPv6。
IPv4 地址是 32 位的二进制数，通常用点分十进制表示，如 192.168.1.1。
IPv4 地址分为 A、B、C、D、E 五类。
子网掩码用于区分网络位和主机位，如 255.255.255.0 表示前 24 位是网络位。
"""

print("=" * 60)
print("测试：加载教材文本")
print("=" * 60)

with open("data/sample.txt", "w", encoding="utf-8") as f:
    f.write(sample_text)

text = load_document("data/sample.txt")
print(f"加载成功：{len(text)} 字符")

print("\n构建 RAG 知识库...")
rag = RAGEngine()
chunks = rag.build(text)
print(f"已切分 {chunks} 个知识块")

print("\n生成 Section A — 选择题...")
gen = QuestionGenerator(rag)
try:
    questions = gen.generate_section("A", "选择题", 3, 2)
    print(questions)
    print("\n[OK] 选择题生成成功")
except Exception as e:
    print(f"[FAIL] {e}")

print("\n生成 Section B — 简答题...")
try:
    questions_b = gen.generate_section("B", "简答题", 2, 5)
    print(questions_b)
    print("\n[OK] 简答题生成成功")
except Exception as e:
    print(f"[FAIL] {e}")

print("\n生成 Section C — 论述题...")
try:
    questions_c = gen.generate_section("C", "论述题", 1, 10)
    print(questions_c)
    print("\n[OK] 论述题生成成功")
except Exception as e:
    print(f"[FAIL] {e}")

sections = [
    {"name": "一、选择题", "questions": questions, "marks": 2, "count": 3},
    {"name": "二、简答题", "questions": questions_b, "marks": 5, "count": 2},
    {"name": "三、论述题", "questions": questions_c, "marks": 10, "count": 1},
]
paper = format_paper("计算机网络期末考试", sections, 3*2 + 2*5 + 1*10, "120 分钟")
print("\n\n" + paper)

path = save_paper(paper, "data/output", "计算机网络期末考试")
print(f"\n试卷已保存至：{path}")

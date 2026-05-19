"""RAG 引擎：jieba 分词 + BM25 检索 + 预算截断 + 去重"""

import math
from collections import defaultdict
from langchain_text_splitters import RecursiveCharacterTextSplitter
import config

_jieba_loaded = False


def _tokenize(text: str) -> list[str]:
    global _jieba_loaded
    if not _jieba_loaded:
        import jieba
        _jieba_loaded = True
    import jieba
    return [w.strip() for w in jieba.cut(text) if w.strip()]


class BM25Engine:
    def __init__(self, chunks: list[str]):
        self.chunks = chunks
        self.docs = [_tokenize(c) for c in chunks]
        self.n = len(self.docs)
        self.avgdl = sum(len(d) for d in self.docs) / max(self.n, 1)
        self.df = defaultdict(int)
        self.idf = {}
        for doc in self.docs:
            for term in set(doc):
                self.df[term] += 1
        for term, freq in self.df.items():
            self.idf[term] = math.log((self.n - freq + 0.5) / (freq + 0.5) + 1)

    def score(self, query: str, k1: float = 1.5, b: float = 0.75) -> list[tuple[float, str]]:
        q_tokens = _tokenize(query)
        scores = []
        for i, doc in enumerate(self.docs):
            doc_len = len(doc)
            score = 0.0
            tf = {}
            for t in doc:
                tf[t] = tf.get(t, 0) + 1
            for term in q_tokens:
                if term not in self.idf:
                    continue
                tfd = tf.get(term, 0)
                numerator = tfd * (k1 + 1)
                denominator = tfd + k1 * (1 - b + b * doc_len / self.avgdl)
                score += self.idf[term] * numerator / denominator
            scores.append((score, self.chunks[i]))
        scores.sort(key=lambda x: x[0], reverse=True)
        return scores


class RAGEngine:
    def __init__(self):
        self.chunks = []
        self.bm25 = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            separators=["\n\n", "\n", "。", ".", " ", ""],
        )

    def build(self, text: str) -> int:
        self.chunks = self.text_splitter.split_text(text)
        self.bm25 = BM25Engine(self.chunks)
        return len(self.chunks)

    def retrieve(self, query: str, budget: int = 8000) -> str:
        """按预算截断 + 相邻去重"""
        if not self.chunks or not self.bm25:
            raise RuntimeError("请先调用 build() 构建知识库")
        results = self.bm25.score(query)
        # 按预算累加
        selected = []
        seen = set()
        total = 0
        for _, chunk in results:
            # 简单去重：相邻 chunk 前 30 字相同则跳过
            head = chunk[:30]
            if head in seen:
                continue
            seen.add(head)
            if total + len(chunk) > budget:
                # 尝试截断当前 chunk 以填空预算
                remaining = budget - total
                if remaining > 100:
                    selected.append(chunk[:remaining])
                break
            selected.append(chunk)
            total += len(chunk)
        return "\n\n".join(selected)

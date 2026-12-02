"""知识库服务：把 data/kb 下的 markdown 切块、向量化，存进 ChromaDB。

这一段依赖比较重（chromadb + sentence-transformers + torch），
所以整份文件只在真正用到 AI 的时候才 import，业务系统不装它也能跑。
"""

import os
from pathlib import Path

# 国内下载 HuggingFace 模型经常卡住，换成镜像
# 必须放在 import sentence_transformers 之前
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

import chromadb
from chromadb.utils import embedding_functions

from app.config import BASE_DIR

CHROMA_DIR = BASE_DIR / "data" / "chroma"
KB_DIR = BASE_DIR / "data" / "kb"

COLLECTION_NAME = "lab_knowledge"
EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"

_collection = None


def get_collection():
    """懒加载：第一次用到时才建 client、加载模型"""
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL
        )
        _collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=embedding_fn,
            metadata={"hnsw:space": "cosine"},  # 用余弦距离，后面 1-distance 才是相似度
        )
    return _collection


def split_text(text: str, chunk_size: int = 300, overlap: int = 50) -> list[str]:
    """按段落切块，块之间留一点重叠，避免答案正好被切断"""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks: list[str] = []
    buffer = ""
    for p in paragraphs:
        if len(buffer) + len(p) <= chunk_size:
            buffer = f"{buffer}\n\n{p}" if buffer else p
        else:
            if buffer:
                chunks.append(buffer)
            # 单段就超长的话，硬切
            if len(p) > chunk_size:
                for i in range(0, len(p), chunk_size - overlap):
                    chunks.append(p[i : i + chunk_size])
                buffer = ""
            else:
                buffer = p
    if buffer:
        chunks.append(buffer)

    # 加上重叠尾巴
    if overlap > 0 and len(chunks) > 1:
        result = []
        for i, c in enumerate(chunks):
            if i > 0:
                c = chunks[i - 1][-overlap:] + "\n\n" + c
            result.append(c)
        return result

    return chunks


def build_knowledge_base():
    """把 data/kb 下所有 md 文件写进向量库（重复执行会先清空）"""
    if not KB_DIR.exists():
        return 0

    collection = get_collection()

    documents: list[str] = []
    metadatas: list[dict] = []
    ids: list[str] = []

    for file in sorted(KB_DIR.glob("*.md")):
        text = file.read_text(encoding="utf-8")
        for index, chunk in enumerate(split_text(text)):
            documents.append(chunk)
            metadatas.append({"source": file.name})
            ids.append(f"{file.stem}-{index}")

    if not documents:
        return 0

    # 简单粗暴地全量重建：先删掉同源的旧数据
    old = collection.get()
    if old["ids"]:
        collection.delete(ids=old["ids"])

    collection.add(documents=documents, metadatas=metadatas, ids=ids)
    return len(documents)


def search(query: str, top_k: int = 2, threshold: float = 0.5) -> list[str]:
    """检索和问题最相关的片段"""
    collection = get_collection()

    if collection.count() == 0:
        return []

    res = collection.query(query_texts=[query], n_results=top_k)

    docs = res.get("documents") or [[]]
    distances = res.get("distances") or [[]]

    hits = []
    for index, (doc, distance) in enumerate(zip(docs[0], distances[0])):
        score = 1 - distance  # cosine 距离转相似度
        if score >= threshold:
            source = (res.get("metadatas") or [[]])[0][index].get("source", "知识库")
            hits.append(f"[{source}] {doc}")
    return hits


def warmup():
    """服务启动时把知识库准备好（没有索引就建一次）"""
    try:
        collection = get_collection()
        if collection.count() == 0:
            build_knowledge_base()
    except Exception:
        import logging

        logging.getLogger("lab-agent").exception("知识库初始化失败")

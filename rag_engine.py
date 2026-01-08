"""
RAG 引擎核心 - 基于 FAISS 和 LangChain 实现向量检索
"""
import os
import pickle
from pathlib import Path
from typing import List, Dict, Optional
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.docstore.document import Document
import config


class RAGEngine:
    """RAG 引擎 - 管理文章向量索引和检索"""

    def __init__(self):
        """初始化 RAG 引擎"""
        # 初始化 OpenAI Embeddings
        self.embeddings = OpenAIEmbeddings(
            model=config.EMBEDDING_MODEL,
            openai_api_key=config.OPENAI_API_KEY,
            openai_api_base=config.OPENAI_BASE_URL
        )

        # 初始化 LLM
        self.llm = ChatOpenAI(
            model=config.LLM_MODEL,
            openai_api_key=config.OPENAI_API_KEY,
            openai_api_base=config.OPENAI_BASE_URL,
            temperature=0.7
        )

        # 文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            length_function=len
        )

        # FAISS 索引路径
        self.index_path = Path(config.FAISS_INDEX_PATH)
        self.index_path.mkdir(parents=True, exist_ok=True)

        # 加载或创建向量存储
        self.vectorstore = self._load_or_create_vectorstore()

    def _load_or_create_vectorstore(self) -> Optional[FAISS]:
        """加载已有的 FAISS 索引，如果不存在则创建新的"""
        index_file = self.index_path / "index.faiss"

        if index_file.exists():
            try:
                # 加载已有索引
                vectorstore = FAISS.load_local(
                    str(self.index_path),
                    self.embeddings,
                    allow_dangerous_deserialization=True
                )
                print(f"成功加载 FAISS 索引，共 {vectorstore.index.ntotal} 条向量")
                return vectorstore
            except Exception as e:
                print(f"加载 FAISS 索引失败: {e}，将创建新索引")

        # 创建空索引
        print("创建新的 FAISS 索引")
        return None

    def add_article(self, article_id: int, title: str, content: str, keywords: str = ""):
        """添加文章到向量索引"""
        # 构建文档内容
        full_text = f"标题: {title}\n关键词: {keywords}\n内容: {content}"

        # 分割文本
        chunks = self.text_splitter.split_text(full_text)

        # 创建文档对象
        documents = [
            Document(
                page_content=chunk,
                metadata={
                    "article_id": article_id,
                    "title": title,
                    "keywords": keywords,
                    "chunk_index": i
                }
            )
            for i, chunk in enumerate(chunks)
        ]

        # 添加到向量存储
        if self.vectorstore is None:
            # 首次创建
            self.vectorstore = FAISS.from_documents(documents, self.embeddings)
        else:
            # 追加文档
            self.vectorstore.add_documents(documents)

        # 保存索引
        self._save_vectorstore()
        print(f"文章 [{title}] 已添加到 FAISS 索引，共 {len(chunks)} 个分块")

    def search_similar_articles(self, query: str, top_k: int = 5) -> List[Dict]:
        """检索相似文章"""
        if self.vectorstore is None or self.vectorstore.index.ntotal == 0:
            print("FAISS 索引为空，无法检索")
            return []

        try:
            # 执行相似度搜索
            results = self.vectorstore.similarity_search_with_score(query, k=top_k)

            # 格式化结果
            similar_articles = []
            seen_ids = set()

            for doc, score in results:
                article_id = doc.metadata.get("article_id")
                if article_id not in seen_ids:
                    similar_articles.append({
                        "article_id": article_id,
                        "title": doc.metadata.get("title", ""),
                        "keywords": doc.metadata.get("keywords", ""),
                        "content_preview": doc.page_content[:200],
                        "similarity_score": float(score)
                    })
                    seen_ids.add(article_id)

            return similar_articles

        except Exception as e:
            print(f"检索失败: {e}")
            return []

    def _save_vectorstore(self):
        """保存 FAISS 索引到磁盘"""
        if self.vectorstore:
            self.vectorstore.save_local(str(self.index_path))
            print(f"FAISS 索引已保存到 {self.index_path}")

    def get_index_stats(self) -> Dict:
        """获取索引统计信息"""
        if self.vectorstore is None:
            return {"total_vectors": 0, "index_exists": False}

        return {
            "total_vectors": self.vectorstore.index.ntotal,
            "index_exists": True,
            "index_path": str(self.index_path)
        }


# 全局 RAG 引擎实例
rag_engine = None

def get_rag_engine() -> RAGEngine:
    """获取全局 RAG 引擎实例"""
    global rag_engine
    if rag_engine is None:
        rag_engine = RAGEngine()
    return rag_engine

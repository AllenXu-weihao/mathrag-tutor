"""TF-IDF 检索引擎 — 完全离线，零模型下载"""
import pickle, os, json
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from pydantic import Field, PrivateAttr
from typing import List, Any

class TFIDFRetriever(BaseRetriever):
    """基于 TF-IDF 的本地向量检索器，兼容 LangChain"""
    
    index_dir: str = Field(default="./chroma_math_db_university")
    k: int = Field(default=3)
    
    _vectorizer: Any = PrivateAttr()
    _tfidf_matrix: Any = PrivateAttr()
    _metas: list = PrivateAttr()
    
    def __init__(self, index_dir="./chroma_math_db_university", k=3):
        super().__init__(index_dir=index_dir, k=k)
        with open(os.path.join(index_dir, "vectorizer.pkl"), "rb") as f:
            self._vectorizer = pickle.load(f)
        self._tfidf_matrix = np.load(os.path.join(index_dir, "tfidf_matrix.npy"))
        with open(os.path.join(index_dir, "metas.json"), "r", encoding="utf-8") as f:
            self._metas = json.load(f)
    
    def _get_relevant_documents(self, query: str, *, run_manager=None) -> List[Document]:
        q_vec = self._vectorizer.transform([query])
        similarities = cosine_similarity(q_vec, self._tfidf_matrix)[0]
        top_k = np.argsort(similarities)[::-1][:self.k]
        
        docs = []
        for idx in top_k:
            meta = self._metas[idx]
            content = f"Question: {meta['question']}\n\nAnswer: {meta['answer']}"
            docs.append(Document(
                page_content=content,
                metadata={"score": float(similarities[idx]), "source_id": meta["id"]}
            ))
        return docs
    
    async def _aget_relevant_documents(self, query: str, *, run_manager=None) -> List[Document]:
        return self._get_relevant_documents(query)

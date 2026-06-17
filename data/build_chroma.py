"""构建 Chroma 向量数据库，供 RAG 检索使用"""
import json, os, sys, time

# 先检查依赖
try:
    from langchain_core.documents import Document
    from langchain_chroma import Chroma
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_text_splitters import CharacterTextSplitter
except ImportError as e:
    print("需要安装依赖:")
    print("  pip install langchain-chroma langchain-huggingface langchain-text-splitters")
    sys.exit(1)

print("=" * 60)
print("  构建大学数学题库向量数据库")
print("=" * 60)

# 1. 加载文档
print("\n[1/4] 加载题目...")
docs = []
jsonl_path = "data/university_math/train.jsonl"
with open(jsonl_path, "r", encoding="utf-8") as f:
    for line in f:
        item = json.loads(line)
        q = item.get("question", "").strip()
        a = item.get("answer", "").strip()
        if q and a:
            docs.append(Document(page_content=f"Question: {q}\n\nAnswer: {a}"))
print(f"  加载 {len(docs)} 条文档")

# 2. 文本分割
print("\n[2/4] 文本分割...")
text_splitter = CharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
split_docs = text_splitter.split_documents(docs)
print(f"  分割为 {len(split_docs)} 个块")

# 3. 创建嵌入模型（首次会下载 ~90MB 模型）
print("\n[3/4] 创建嵌入模型...")
# 设置 HuggingFace 镜像（国内用户必备）
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
print(f"  HF_ENDPOINT: {os.environ.get('HF_ENDPOINT', 'default')}")

model_name = "sentence-transformers/all-MiniLM-L6-v2"
t0 = time.time()

# 先尝试用 sentence_transformers 直接下载（更稳定）
try:
    from sentence_transformers import SentenceTransformer
    print(f"  正在下载模型: {model_name}（约90MB，首次较慢）...")
    st_model = SentenceTransformer(model_name)
    embedding_model = HuggingFaceEmbeddings(model_name=model_name)
    print(f"  嵌入模型就绪 (耗时 {time.time()-t0:.1f}s)")
except Exception as e:
    print(f"  ⚠️ 下载失败: {e}")
    print(f"  尝试使用备用模型...")
    # 尝试备用: 使用更小的模型
    fallback = "sentence-transformers/paraphrase-MiniLM-L3-v2"
    print(f"  正在下载: {fallback}（约60MB）...")
    embedding_model = HuggingFaceEmbeddings(model_name=fallback)
    print(f"  备用模型就绪 (耗时 {time.time()-t0:.1f}s)")

# 4. 构建并持久化向量库
print("\n[4/4] 构建向量数据库...")
chroma_path = "./chroma_math_db_university"
t0 = time.time()
vectordb = Chroma.from_documents(
    split_docs, 
    embedding_model, 
    persist_directory=chroma_path
)
print(f"  向量库构建完成 (耗时 {time.time()-t0:.1f}s)")
print(f"  存储位置: {chroma_path}/")

# 5. 验证检索
print("\n[验证] 测试检索...")
query = "求极限 lim x 趋于 0 sin(x) 除以 x"
results = vectordb.similarity_search(query, k=3)
print(f"  查询: {query}")
for i, doc in enumerate(results):
    content = doc.page_content[:100].replace('\n', ' ')
    print(f"  结果{i+1}: {content}...")

print(f"\n{'='*60}")
print("  RAG 向量数据库已就绪！")
print(f"  文档数: {len(docs)} → 向量数: {len(split_docs)}")
print(f"  在讲解模式中输入题目即可检索相似题")
print(f"{'='*60}")

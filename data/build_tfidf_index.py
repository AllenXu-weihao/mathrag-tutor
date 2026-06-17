"""构建本地向量检索引擎 — 使用 TF-IDF（完全离线，无需下载任何模型）
优势: 零依赖下载 | 数学题关键词匹配天然适合 TF-IDF | 秒级构建
"""
import json, os, pickle, time
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

print("=" * 60)
print("  构建大学数学题库向量检索引擎（TF-IDF）")
print("=" * 60)

# 1. 加载文档
print("\n[1/3] 加载题目...")
jsonl_path = "data/university_math/train.jsonl"
texts = []
metas = []

with open(jsonl_path, "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        item = json.loads(line)
        q = item.get("question", "").strip()
        a = item.get("answer", "").strip()
        if q and a:
            full_text = f"题目：{q}\n\n答案：{a}"
            texts.append(full_text)
            metas.append({"id": i, "question": q, "answer": a, "full_text": full_text})

print(f"  加载 {len(texts)} 条文档")

# 2. 构建 TF-IDF 矩阵
print("\n[2/3] 构建 TF-IDF 向量矩阵...")
t0 = time.time()
vectorizer = TfidfVectorizer(
    max_features=5000,
    ngram_range=(1, 2),       # 单字+双字组合，对中文数学题很关键
    sublinear_tf=True,         # 1+log(tf)，抑制高频词
    analyzer='char_wb',        # 字符级n-gram，对中英文混合友好
)
tfidf_matrix = vectorizer.fit_transform(texts)
print(f"  矩阵形状: {tfidf_matrix.shape}")
print(f"  特征数: {len(vectorizer.get_feature_names_out())}")
print(f"  耗时: {time.time()-t0:.1f}s")

# 3. 保存
print("\n[3/3] 保存检索引擎...")
output_dir = "chroma_math_db_university"
os.makedirs(output_dir, exist_ok=True)

with open(os.path.join(output_dir, "vectorizer.pkl"), "wb") as f:
    pickle.dump(vectorizer, f)

with open(os.path.join(output_dir, "tfidf_matrix.npy"), "wb") as f:
    np.save(f, tfidf_matrix.toarray())

with open(os.path.join(output_dir, "metas.json"), "w", encoding="utf-8") as f:
    json.dump(metas, f, ensure_ascii=False, indent=2)

print(f"  保存到: {output_dir}/")
print(f"    - vectorizer.pkl  (TF-IDF 向量化器)")
print(f"    - tfidf_matrix.npy (500xN 向量矩阵)")
print(f"    - metas.json       (题目元数据)")

# 4. 验证检索
print("\n[验证] 测试检索...")

def search(query, k=3):
    """检索最相似的 k 个题目"""
    q_vec = vectorizer.transform([query])
    similarities = cosine_similarity(q_vec, tfidf_matrix)[0]
    top_k = np.argsort(similarities)[::-1][:k]
    results = []
    for idx in top_k:
        results.append({
            "score": float(similarities[idx]),
            "question": metas[idx]["question"],
            "answer": metas[idx]["answer"][:80]
        })
    return results

for test_query in [
    "求极限 lim x 趋于 0 sin(x) 除以 x",
    "矩阵特征值怎么求",
    "掷骰子概率问题",
    "解微分方程",
]:
    print(f"\n  查询: {test_query}")
    for r in search(test_query):
        print(f"    [{r['score']:.3f}] {r['question'][:60]}...")

print(f"\n{'='*60}")
print("  向量检索引擎构建完成！")
print(f"  文档数: {len(texts)} | 向量维度: {tfidf_matrix.shape[1]}")
print(f"  支持中英文混合查询，完全离线可用")
print(f"{'='*60}")

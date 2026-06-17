# 📐 mathrag-tutor — 大学数学 RAG 智能辅导系统

基于 **RAG（检索增强生成）** 的离线大学数学智能辅导应用，包含 500 道中文数学题，支持刷题练习、AI 讲解、自动批改与学习进度追踪。

> 🎯 **核心特点**：完全离线运行 · 多 Agent 协作架构 · 自研 TF-IDF 检索引擎 · 500 道大学数学题

---

## 🚀 功能

| 模式 | 说明 |
|------|------|
| 🧪 **刷题练习** | 随机出题，支持输入答案并批改，实时统计正确率 |
| 💡 **AI 讲解** | 基于 RAG 检索相似题目，用本地 LLM 生成详细讲解 |
| 🎯 **批改评分** | 对比正确答案，给出评分和反馈 |
| 📊 **学习进度** | 按正确率、科目维度可视化进度 |
| 📝 **会话日志** | 回顾每次练习的题目、答案和反馈 |

---

## 🏗️ 技术架构

```
用户 → Streamlit UI
         │
         ├─ Supervisor Agent（路由分发）
         │    ├─ Explainer Agent（RAG 检索 + LLM 生成）
         │    ├─ Grader Agent（答案对比评分）
         │    └─ Memory Agent（进度追踪）
         │
         └─ TF-IDF 检索引擎（离线，百毫秒级）
              └─ 500 道大学数学题库（微积分/线代/概率/离散）
```

### 技术栈

- **前端**: Streamlit（`st.navigation` 原生路由，零卡顿）
- **RAG**: 自研 TF-IDF + 余弦相似度（scikit-learn），检索 < 100ms
- **Agent**: LangChain + Pydantic 多 Agent 协作
- **LLM**: Ollama 本地模型（可选，离线也能用）
- **数据**: JSONL 题库 + Obsidian Markdown 笔记

---

## ⚙️ 快速开始

### 1. 环境要求

- Python 3.10+
- pip

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. （可选）启动本地 LLM

如果你想用 AI 讲解功能：

```bash
# 安装 Ollama: https://ollama.com
ollama run qwen:7b
```

> 不装 Ollama 也能刷题和批改，只是讲解功能会用规则替代。

### 4. 运行

```bash
streamlit run main.py
```

然后浏览器打开 `http://localhost:8501`

### 一键启动（Windows）

双击 `start.bat` 即可。

---

## 📁 项目结构

```
mathrag-tutor/
├── main.py                          # Streamlit 主应用（5 页面）
├── start.bat                        # Windows 一键启动脚本
├── requirements.txt                 # Python 依赖
├── agents/
│   ├── supervisor.py                # 路由分发 Agent
│   ├── explainer.py                 # 讲解 Agent（RAG + LLM）
│   ├── grader.py                    # 批改评分 Agent
│   ├── memory_agent.py              # 进度追踪 Agent
│   └── tfidf_retriever.py           # 自研 TF-IDF 检索引擎
├── practice/
│   ├── practice.py                  # 刷题逻辑
│   └── session_tracker.py           # 会话追踪
├── data/
│   ├── university_math/             # 500 道大学数学题
│   │   ├── train.jsonl              # 题库主文件
│   │   └── obsidian/                # Obsidian 笔记
│   ├── build_tfidf_index.py         # TF-IDF 索引构建脚本
│   └── generate_500.py              # 题库生成脚本
└── chroma_math_db_university/       # TF-IDF 索引文件（自动生成）
    ├── vectorizer.pkl
    ├── tfidf_matrix.npy
    └── metas.json
```

---

## 🔧 开发指南

### 重新生成题库

```bash
python data/generate_500.py
```

### 重建 TF-IDF 索引

```bash
python data/build_tfidf_index.py
```

---

## 📦 部署

详见 [DEPLOY.md](./DEPLOY.md)，支持：

- 本地运行（双击 bat）
- Streamlit Cloud 免费部署
- 阿里云 / 腾讯云 ECS 部署

---

## 📄 License

MIT License

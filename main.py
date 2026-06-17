# 📁 mathrag/main.py — 大学数学智能辅导 (st.navigation 零卡顿版)
import streamlit as st
import json, random, re, time

st.set_page_config(page_title="大学数学智能辅导", layout="wide")

# ============================================================
# 🔥 缓存层（模块级，所有页面共享）
# ============================================================

@st.cache_resource
def load_questions_raw():
    qlist = []
    with open("./data/university_math/train.jsonl", "r", encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            q = item.get("question", "").strip()
            a = item.get("answer", "").strip()
            if q and a:
                qlist.append({"question": q, "answer": a})
    return qlist

@st.cache_resource
def make_question_map(_qlist):
    return {q["question"]: q["answer"] for q in _qlist}

@st.cache_resource
def load_index_data():
    import pickle
    import numpy as _np
    idx_dir = "./chroma_math_db_university"
    with open(f"{idx_dir}/vectorizer.pkl", "rb") as f:
        vectorizer = pickle.load(f)
    tfidf_matrix = _np.load(f"{idx_dir}/tfidf_matrix.npy")
    with open(f"{idx_dir}/metas.json", "r", encoding="utf-8") as f:
        metas = json.load(f)
    return vectorizer, tfidf_matrix, metas

questions = load_questions_raw()
qmap = make_question_map(questions)
TOTAL_COUNT = len(questions)

# ---- Session State ----
if "tracker" not in st.session_state:
    from practice.session_tracker import SessionTracker
    from agents.memory_agent import MemoryAgent
    st.session_state.tracker = SessionTracker()
    st.session_state.memory = MemoryAgent(st.session_state.tracker)
    st.session_state._score = (0, 0)

tracker = st.session_state.tracker
memory = st.session_state.memory

def inc_score(ok: bool):
    c, t = st.session_state._score
    st.session_state._score = (c + 1 if ok else c, t + 1)

def get_score():
    return st.session_state._score

# ============================================================
# 工具函数
# ============================================================

def _clean_answer(a: str) -> str:
    a = re.sub(r"<<[^<>]+>>", "", a)
    return re.sub(r"\s{2,}", " ", a).strip()

def _normalize(t: str) -> str:
    t = t.lower().strip()
    for ch in ["hours","hour","minutes","minute","=",":",","]:
        t = t.replace(ch, "")
    return t.strip()

def quick_grade(q: str, student: str):
    raw = qmap.get(q)
    if not raw:
        return "⚠️ 题目未找到。", ""
    correct = _clean_answer(raw)
    cs, cc = _normalize(student), _normalize(correct)
    try:
        if float(cs) == float(cc):
            return "✅ 正确！", correct
    except: pass
    m = re.search(r"####\s*(\d+(\.\d+)?)", raw)
    if m:
        try:
            if float(cs) == float(m.group(1)):
                return "✅ 正确！", correct
        except: pass
    if cs in cc or cc in cs:
        return "✅ 正确！", correct
    return f"❌ 不正确。正确答案: {correct}", correct

def _check_ollama():
    import subprocess
    try:
        r = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=3)
        for m in ["mistral","qwen","llama","phi","gemma","deepseek"]:
            if m in r.stdout:
                return True, True, ""
        return True, False, "未检测到模型。请运行: ollama pull mistral"
    except FileNotFoundError:
        return False, False, "Ollama 未安装。https://ollama.com"
    except subprocess.TimeoutExpired:
        return False, False, "Ollama 超时。请运行: ollama serve"
    except Exception as e:
        return False, False, f"异常: {e}"

# ============================================================
# 📝 练习页面
# ============================================================
def practice_page():
    st.subheader("🎯 练习模式")
    st.caption(f"已加载 {TOTAL_COUNT:,} 道大学数学题")

    if "cq" not in st.session_state:
        st.session_state.cq = random.choice(questions)
    if "fb" not in st.session_state:
        st.session_state.fb = ""

    col1, col2 = st.columns([3, 1])
    with col1:
        if st.button("🌀 换一题", use_container_width=True):
            st.session_state.cq = random.choice(questions)
            st.session_state.fb = ""
            st.session_state.pa_input = ""
    with col2:
        st.toggle("仅错题", key="mistake_toggle")

    cq = st.session_state.cq
    st.markdown(f"### ❓ {cq['question']}")

    student_input = st.text_input("你的答案:", key="pa_input")

    if st.button("✅ 提交答案", use_container_width=True) and student_input:
        fb, correct = quick_grade(cq["question"], student_input)
        inc_score("✅" in fb)
        tracker.log_attempt(cq["question"], student_input, correct, fb, "math")
        st.session_state.fb = fb

    if st.session_state.fb:
        st.subheader("反馈")
        st.info(st.session_state.fb)

    c, t = get_score()
    pct = round(c / t * 100, 1) if t > 0 else 0
    st.caption(f"📊 成绩: {c}/{t} 正确 ({pct}%)")

# ============================================================
# 💡 讲解页面
# ============================================================
def explain_page():
    import numpy as np
    from sklearn.metrics.pairwise import cosine_similarity

    st.subheader("💡 讲解模式")
    st.caption("输入任意数学题，从题库中搜索最相似题目作为参考解答。")

    # ---- Ollama ----
    if "ollama_status" not in st.session_state:
        st.session_state.ollama_status = None
    if "ollama_ready" not in st.session_state:
        st.session_state.ollama_ready = False

    with st.expander("⚙️ AI 引擎设置", expanded=False):
        if st.button("🔍 检测 AI 引擎", use_container_width=True):
            st.session_state.ollama_status = _check_ollama()
            st.session_state.ollama_ready = (
                st.session_state.ollama_status[0] and st.session_state.ollama_status[1]
            )
        s = st.session_state.ollama_status
        if s:
            if s[0] and s[1]:
                st.success("✅ AI 引擎就绪")
            else:
                st.warning(f"⚠️ {s[2]}")

    # ---- 搜索 ----
    if "explain_result" not in st.session_state:
        st.session_state.explain_result = None
    if "explain_last_q" not in st.session_state:
        st.session_state.explain_last_q = ""

    c1, c2 = st.columns([4, 1])
    with c1:
        q = st.text_input(
            "输入数学题:", key="explain_q",
            placeholder="例如：求极限 lim(x→0) (sin x)/x",
            label_visibility="collapsed"
        )
    with c2:
        go = st.button("🔍 搜索", key="explain_search_btn", use_container_width=True)

    if go and q.strip():
        qs = q.strip()
        if qs != st.session_state.explain_last_q:
            with st.spinner("正在检索..."):
                vec, mat, metas = load_index_data()
                qv = vec.transform([qs])
                sims = cosine_similarity(qv, mat)[0]
                top = np.argsort(sims)[::-1][:3]
                st.session_state.explain_result = {
                    "question": qs,
                    "top_indices": top.tolist(),
                    "scores": [float(sims[i]) for i in top]
                }
                st.session_state.explain_last_q = qs

    if st.session_state.explain_result:
        er = st.session_state.explain_result
        _, _, metas = load_index_data()

        st.divider()
        st.subheader(f"📚 检索结果（共 {TOTAL_COUNT} 题中匹配）")
        for rank, idx in enumerate(er["top_indices"]):
            m = metas[idx]
            score = er["scores"][rank]
            with st.container():
                st.markdown(f"**相似度 {score*100:.0f}%** | 第 {m['id']+1} 题")
                st.markdown(f"> {m['question']}")
                with st.expander(f"查看答案 {rank+1}"):
                    st.success(_clean_answer(m['answer']))

        # ---- AI ----
        if st.session_state.ollama_ready:
            if "ollama_llm" not in st.session_state:
                try:
                    from langchain_ollama import OllamaLLM as Ollama
                    st.session_state.ollama_llm = Ollama(model="mistral", timeout=30)
                except Exception as e:
                    st.error(f"Ollama 连接失败: {e}")
                    st.session_state.ollama_ready = False
            if "ollama_llm" in st.session_state:
                st.divider()
                if st.button("🤖 生成 AI 详细解答", key="ai_btn", use_container_width=True):
                    with st.spinner("AI 正在组织解答..."):
                        try:
                            ctx_parts = []
                            for idx in er["top_indices"]:
                                m = metas[idx]
                                ctx_parts.append(f"题目：{m['question']}\n解答：{_clean_answer(m['answer'])}")
                            ctx = "\n\n".join(ctx_parts)
                            prompt = f"""你是一位专业耐心的大学数学辅导老师。你必须仅使用中文回答，不得使用任何英文单词（数学符号和公式除外）。请根据以下参考题目，对用户的问题给出详细的解答过程。

参考题目：
{ctx}

用户问题：{er['question']}

请用中文给出详细的解题步骤和最终答案："""
                            resp = st.session_state.ollama_llm.invoke(prompt)
                            st.subheader("🤖 AI 解答")
                            st.success(resp)
                        except Exception as e:
                            st.error(f"AI 生成失败: {e}")

# ============================================================
# ✏️ 批改页面
# ============================================================
def grade_page():
    st.subheader("✏️ 批改模式")
    st.caption("手动批改学生的答案。先自动比对，可选 AI 深度分析。")

    if "grade_result" not in st.session_state:
        st.session_state.grade_result = None

    with st.form("grade_form", clear_on_submit=False):
        gq = st.text_input("题目:", key="grade_q", placeholder="例如：求矩阵 [[1,2],[3,4]] 的行列式")
        ca = st.text_input("正确答案:", key="grade_ca", placeholder="-2")
        sa = st.text_input("学生答案:", key="grade_sa", placeholder="2")
        go = st.form_submit_button("🔍 批改", use_container_width=True)

    if go and gq and ca and sa:
        cs, cc = _normalize(sa), _normalize(ca)
        ok = (cs == cc)
        try:
            if float(cs) == float(cc):
                ok = True
        except: pass
        st.session_state.grade_result = {
            "question": gq, "correct_answer": ca,
            "student_answer": sa, "is_correct": ok
        }

    if st.session_state.grade_result:
        gr = st.session_state.grade_result
        if gr["is_correct"]:
            st.success("✅ 正确！")
        else:
            st.error(f"❌ 不正确。正确答案：{gr['correct_answer']}")

        if not gr["is_correct"]:
            if "ollama_ready" not in st.session_state:
                st.session_state.ollama_ready = False
            if st.session_state.ollama_ready:
                if "ollama_llm" not in st.session_state:
                    try:
                        from langchain_ollama import OllamaLLM as Ollama
                        st.session_state.ollama_llm = Ollama(model="mistral", timeout=30)
                    except:
                        st.session_state.ollama_ready = False
                if "ollama_llm" in st.session_state:
                    if st.button("🤖 AI 深度分析错因", key="grade_ai_btn", use_container_width=True):
                        with st.spinner("AI 正在分析..."):
                            prompt = f"""你是一位大学数学老师。你必须仅使用中文回答，不得使用任何英文单词（数学符号和公式除外）。请分析学生这道题的错误原因，并给出改进建议。

题目：{gr['question']}
正确答案：{gr['correct_answer']}
学生答案：{gr['student_answer']}

请用中文分析：学生可能犯了什么错误？如何避免？"""
                            st.subheader("🔍 AI 分析")
                            st.info(st.session_state.ollama_llm.invoke(prompt))

# ============================================================
# 📈 进度页面
# ============================================================
def progress_page():
    st.subheader("📈 学习进度")
    stats = memory.get_session_stats()
    c1, c2, c3 = st.columns(3)
    c1.metric("总做题数", stats["total_questions"])
    c2.metric("正确数", stats["correct_answers"])
    c3.metric("正确率", f"{stats['accuracy_percent']}%")
    st.markdown("### 📤 导出记录")
    ca, cb = st.columns(2)
    with ca:
        if st.button("导出 JSON", use_container_width=True):
            st.success(f"✅ 已保存至 {memory.export_json()}")
    with cb:
        if st.button("导出 CSV", use_container_width=True):
            st.success(f"✅ 已保存至 {memory.export_csv()}")

# ============================================================
# 📋 记录页面
# ============================================================
def log_page():
    st.subheader("📋 答题记录")
    logs = tracker.get_history()
    if not logs:
        st.info("暂无记录。去练习模式刷题吧！")
    else:
        for i, e in enumerate(logs):
            with st.container():
                st.markdown(f"**#{i+1}** — {e.get('question','')[:80]}...")
                st.caption(f"你的答案: {e.get('student_answer','')} | 反馈: {e.get('feedback','')[:100]}")
                st.markdown("---")

# ============================================================
# 🏠 导航入口
# ============================================================
pg = st.navigation({
    "大学数学辅导": [
        st.Page(practice_page, title="📝 练习", icon="📝"),
        st.Page(explain_page, title="💡 讲解", icon="💡"),
        st.Page(grade_page, title="✏️ 批改", icon="✏️"),
        st.Page(progress_page, title="📈 进度", icon="📈"),
        st.Page(log_page, title="📋 记录", icon="📋"),
    ]
})
pg.run()

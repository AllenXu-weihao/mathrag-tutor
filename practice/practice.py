import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import random
import re
from langchain_core.documents import Document
from agents.grader import GraderAgent

class PracticeAgent:
    def __init__(self, documents: list[Document], grader: GraderAgent):
        self.questions = self._extract_questions(documents)
        # Build fast lookup: question -> answer
        self._question_map = {q["question"]: q["answer"] for q in self.questions}
        self.grader = grader

    def _extract_questions(self, docs):
        qna_pairs = []
        for doc in docs:
            content = doc.page_content
            if "Question:" in content and "Answer:" in content:
                try:
                    q = content.split("Question:")[1].split("Answer:")[0].strip()
                    a = content.split("Answer:")[1].strip()
                    qna_pairs.append({"question": q, "answer": a})
                except:
                    continue
        return qna_pairs

    def _clean_answer(self, answer: str) -> str:
        cleaned = re.sub(r"<<[^<>]+>>", "", answer)
        cleaned = re.sub(r"\s{2,}", " ", cleaned)
        return cleaned.strip()

    def get_random_question(self):
        return random.choice(self.questions)

    def grade_answer(self, question, student_answer):
        # Fast O(1) lookup
        match = self._question_map.get(question)
        if not match:
            return "⚠️ Question not found.", ""

        correct = self._clean_answer(match)
        feedback = self.grader.grade(question, student_answer, correct)
        return feedback, correct

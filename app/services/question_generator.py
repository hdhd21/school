from typing import List, Tuple
import re

# Very simple heuristic question generator for demo purposes
# - True/False: generate from sentences containing key patterns
# - MCQ: pick a noun phrase-like target and create distractors by small variations (demo-only)


def split_sentences(text: str) -> List[str]:
    if not text:
        return []
    # naive split on punctuation
    parts = re.split(r"(?<=[\.\!\؟\!\?])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def generate_true_false(sentences: List[str], max_q: int = 3) -> List[Tuple[str, bool]]:
    tf_questions: List[Tuple[str, bool]] = []
    for s in sentences:
        if len(tf_questions) >= max_q:
            break
        if len(s.split()) >= 6:
            tf_questions.append((f"صواب أم خطأ: {s}", True))
    return tf_questions


def generate_mcq(sentences: List[str], max_q: int = 3) -> List[Tuple[str, List[str], int]]:
    mcq_questions: List[Tuple[str, List[str], int]] = []
    for s in sentences:
        if len(mcq_questions) >= max_q:
            break
        words = [w for w in re.findall(r"\w+", s) if len(w) > 3]
        if not words:
            continue
        target = words[0]
        question = f"اختر الإجابة الصحيحة: في الجملة التالية، ما هي الكلمة الرئيسية؟\n{s}"
        options = [target, target[::-1], target.lower(), target.upper()]
        correct_index = 0
        mcq_questions.append((question, options, correct_index))
    return mcq_questions


def generate_questions_from_text(text: str, max_tf: int = 3, max_mcq: int = 3):
    sentences = split_sentences(text)
    tf = generate_true_false(sentences, max_tf)
    mcq = generate_mcq(sentences, max_mcq)
    return tf, mcq

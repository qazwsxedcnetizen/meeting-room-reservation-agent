"""四份本地 Markdown 的离线检索，返回可追溯到小节的证据。"""
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "data" / "kb"

def grams(text):
    return {a+b for word in re.findall(r"[\w]+", text.casefold()) for a,b in zip(word, word[1:])}

def retrieve(query, k=2):
    terms = grams(query)
    scored = []
    for path in sorted(ROOT.glob("*.md")):
        for section in path.read_text(encoding="utf8").split("\n## ")[1:]:
            title, _, body = section.partition("\n")
            words = grams(title + body)
            overlap = terms & words
            score = (len(overlap) + len(terms & grams(title))) / math.sqrt(max(1,len(terms)*len(words)))
            if overlap and score >= 0.075:
                scored.append((score, path.name, title.strip(), body.strip()))
    return sorted(scored, reverse=True)[:k]

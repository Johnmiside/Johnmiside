"""搜索一组短字幕。运行 python examples/search.py 迟到 376"""

import re
import sys
from collections import defaultdict
from unicodedata import normalize


CUES = (
    "00:07  镜头转向第 376 号观测站。",
    "00:16  同一束光，怎么会晚到 376 天？",
    "00:24  迟到的消息终于传回来了。",
    "00:31  相机一共拍下 1376 张照片。",
    "00:45  第二次闪光比第一次晚了好几个月。",
)
SYNONYMS = ({"迟到", "晚到", "延迟"}, {"闪光", "亮光"})


def clean(text):
    return normalize("NFKC", text).casefold()


def alternatives(term):
    return next((group for group in SYNONYMS if term in group), {term})


def explain(query, cue):
    line = clean(cue)
    for term in dict.fromkeys(clean(query).split()):
        if term not in line:
            for word in sorted(alternatives(term)):
                if word in line:
                    yield f"{term} → {word}"
                    break


def tokens(text):
    """连续数字和拉丁词整体索引，中文使用相邻双字和单字。"""
    for word in re.findall(r"[0-9]+|[a-z]+|[一-鿿]+", text):
        if word.isascii():
            yield word
        else:
            yield from word
            for i in range(len(word) - 1):
                yield word[i:i + 2]


class SubtitleIndex:
    def __init__(self, cues):
        self.cues = list(cues)
        self.lines = [clean(cue.split(maxsplit=1)[1]) for cue in self.cues]
        self.postings = defaultdict(set)
        for i, line in enumerate(self.lines):
            for key in tokens(line):
                self.postings[key].add(i)

    def find(self, query, expand=True):
        """空格分隔的词组取交集，同义词取并集，按原词命中数优先。"""
        groups = list(dict.fromkeys(clean(query).split()))
        if not groups:
            return []
        results = None
        for term in groups:
            choices = alternatives(term) if expand else {term}
            hits = set()
            for word in choices:
                lists = [self.postings.get(k, set()) for k in tokens(word)]
                if not lists:
                    continue
                # 双字可能在句中分散出现，最后仍要检查连续短语。
                pattern = re.escape(word)
                if word.isascii() and word.isalnum():
                    pattern = r"(?<![a-z0-9])" + pattern + r"(?![a-z0-9])"
                hits.update(i for i in set.intersection(*lists)
                            if re.search(pattern, self.lines[i]))
            results = hits if results is None else results & hits
            if not results:
                return []

        def rank(i):
            return -sum(t in self.lines[i] for t in groups), i

        ranked = sorted(results, key=rank)
        return [self.cues[i] for i in ranked]


if __name__ == "__main__":
    index = SubtitleIndex(CUES)
    query = " ".join(sys.argv[1:]) or "迟到 376"
    for mode in (False, True):
        matches = index.find(query, expand=mode)
        print("同义词检索" if mode else "原词检索", len(matches), "条")
        for cue in matches:
            print(cue)
            for reason in explain(query, cue):
                print(f"       {reason}")

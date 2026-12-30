"""检查结构化任务计划。只打印状态，不调用模型或执行任务。"""

from dataclasses import dataclass
from graphlib import TopologicalSorter


@dataclass(frozen=True)
class Step:
    name: str
    needs: tuple = ()


def evaluate(steps, paused=(), done=()):
    """只让未完成的依赖阻塞下游，保留无关任务的执行资格。"""
    graph = {s.name: s.needs for s in steps}
    if len(graph) != len(steps):
        raise ValueError("任务名重复")
    paused, done = set(paused), set(done)
    known = set(graph)
    references = {n for parents in graph.values() for n in parents}
    if (paused | done | references) - known:
        raise ValueError("存在未知任务")
    if paused & done:
        raise ValueError("同一任务不能同时暂停和完成")

    state = {}
    for name in TopologicalSorter(graph).static_order():
        pending = [n for n in graph[name] if n not in done]
        if name in done:
            if pending:
                raise ValueError("前置任务尚未完成")
            state[name] = "已完成"
        elif name in paused:
            state[name] = "暂停"
        elif pending:
            state[name] = "等待" + "、".join(pending)
        else:
            state[name] = "可执行"
    return {name: state[name] for name in graph}


STEPS = (
    Step("校对字幕"),
    Step("配音"),
    Step("混音", ("配音",)),
    Step("导出", ("校对字幕", "混音")),
)

if __name__ == "__main__":
    # 上游已把“配音先停，字幕继续”转成动作和目标。
    for title, paused, done in (
        ("暂停配音", {"配音"}, set()),
        ("字幕已校对，恢复配音", set(), {"校对字幕"}),
        ("配音完成", set(), {"校对字幕", "配音"}),
    ):
        print(f"\n{title}")
        for name, state in evaluate(STEPS, paused, done).items():
            print(f"  {name} → {state}")

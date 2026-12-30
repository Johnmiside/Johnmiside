"""检查一条视频轨道上的帧区间，首尾帧都计入镜头。"""

import argparse


def inspect(cuts, total):
    """返回 (问题类型, 起始帧, 结束帧)，兼容乱序和嵌套区间。"""
    if total <= 0:
        raise ValueError("总帧数应为正数")
    events = {0: 0, total: 0}
    for first, last in cuts:
        if not 0 <= first <= last < total:
            raise ValueError(f"非法镜头区间 {first}–{last}")
        events[first] = events.get(first, 0) + 1
        events[last + 1] = events.get(last + 1, 0) - 1

    issues = []
    active = 0
    previous = 0
    for pos in sorted(events):
        if pos > previous and active != 1:
            kind = "缺帧" if not active else "重叠"
            if issues and issues[-1][0] == kind and issues[-1][2] + 1 == previous:
                issues[-1] = (kind, issues[-1][1], pos - 1)
            else:
                issues.append((kind, previous, pos - 1))
        active += events[pos]
        previous = pos
    return issues


def timecode(frame, fps=24):
    """从 F0 起算，使用整数帧率、非丢帧时间码。"""
    seconds, ff = divmod(frame, fps)
    minutes, ss = divmod(seconds, 60)
    hh, mm = divmod(minutes, 60)
    return f"{hh:02}:{mm:02}:{ss:02}:{ff:02}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=49, help="第二个镜头的起始帧")
    args = parser.parse_args()
    errors = inspect([(0, 47), (args.start, 95), (96, 143)], total=144)
    for kind, a, b in errors:
        print(f"{kind}  F{a}" + (f"–F{b}" if b > a else "") + f"  {timecode(a)}")
    if not errors:
        print("通过  F0–F143 连续，无重叠")

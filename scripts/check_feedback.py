"""核对两张旧答表及笔记中的分组计数。只读 9、10 月的指定消息。"""

import argparse
from decimal import Decimal
from pathlib import Path
import re

import study

NOTE = Path(__file__).resolve().parents[1] / "topics" / "扛跌次日的四个窗口.md"
BEGIN, END = "<!-- feedback:begin -->", "<!-- feedback:end -->"
SEP = ("金健米业600127", "哈药股份", "万向德农", "国芳集团", "桂林旅游")
OCT = ("远东股份", "金安国纪", "澳弘电子", "超声电子", "崇达技术", "宝鼎科技")
ERROR = Decimal("0.005")  # 按涨跌幅保留两位小数，单位为百分点


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def table(lines, start, height):
    """行号含表头。拒绝截断、追加和缺列，不能把缺数当成零。"""
    require(start >= 2 and start - 1 + height < len(lines), "表格或边界缺行")
    block = lines[start - 1:start - 1 + height]
    require(not lines[start - 2].strip() and not lines[start - 1 + height].strip(),
            "表格边界改变，请重新核对成员")
    rows = [tuple(line.split("\t")) for line in block]
    require(all(len(row) == len(rows[0]) for row in rows), "表内列数不齐")
    return rows


def pct(value):
    require(re.fullmatch(r"[+-]\d+\.\d{2}%", value), "涨跌幅缺失或格式改变")
    return Decimal(value[:-1])


def sources():
    _, sep = study.selected("25.2", "study")
    _, oct_msg = study.selected("33.2", "oct")
    require(sep["role"] == oct_msg["role"] == "assistant", "旧答角色改变")
    a = table(sep["text"].splitlines(), 15, 7)
    b = table(oct_msg["text"].splitlines(), 37, 7)
    require(a[0] == ("日期", *SEP, "市场环境"), "9 月名单改变")
    require([r[0] for r in a[1:]] == ["9/17", "9/18", "9/21", "9/22", "9/23", "9/24"],
            "9 月日期改变")
    breadth = zip(a[-3:], (3000, 3500, 4300), strict=True)
    require(all(r[-1].startswith(f"{n}+下跌") for r, n in breadth), "9 月广度待核")
    require(b[0] == ("股票", "10/13", "10/14", "10/15", "10/16"), "10 月日期改变")
    require(tuple(r[0] for r in b[1:]) == OCT, "10 月名单改变")
    context = oct_msg["text"].splitlines()[10]
    require("超过 4400 家下跌" in context and "下跌超过 5100 家" in context, "10 月广度待核")
    sep_rows = {r[0]: dict(zip(SEP, map(pct, r[1:-1]), strict=True)) for r in a[-3:]}
    oct_rows = {day: {r[0]: pct(r[i]) for r in b[1:]} for i, day in enumerate(b[0][1:], 1)}
    return {**sep_rows, **oct_rows}


def compound(x, y):
    return x + y + x * y / 100


def count(rows, threshold):
    groups = [[], []]
    for x, y in rows:
        inside = x > 0 if threshold == 0 else x >= threshold
        groups[0 if inside else 1].append(y)
    return [f"{sum(y > 0 for y in g)}/{len(g)}" if g else "—" for g in groups]


def render(data):
    summary = ["| 窗口 | 当日涨 | 当日未涨 | 当日 ≥1% | 当日 <1% |",
               "|---|---:|---:|---:|---:|"]
    detail = ["| 窗口 | 对象 | 当日 % | 次日 % | 两日累计 % |",
              "|---|---|---:|---:|---:|"]
    for t, u in (("9/22", "9/23"), ("9/23", "9/24"), ("10/14", "10/15"), ("10/15", "10/16")):
        label = f"{t}→{u}"
        names = tuple(data[t])
        require(names == tuple(data[u]), f"{label} 名单不一致")
        require(names == (SEP if t.startswith("9/") else OCT), f"{label} 不符锁定名单")
        rows = [(data[t][name], data[u][name]) for name in names]
        # 保留原先锁定的五只，同时明列 10 月第六只造成的差异。
        for size in ([5, 6] if names == OCT else [5]):
            cells = count(rows[:size], 0) + count(rows[:size], 1)
            summary.append(f"| {label}（{size} 只） | " + " | ".join(cells) + " |")
        for name, (x, y) in zip(names, rows, strict=True):
            total = compound(x, y)
            low, high = (compound(x + d, y + d) for d in (-ERROR, ERROR))
            require(low * high > 0, "累计方向受取整影响")
            require(abs(x) > ERROR and abs(y) > ERROR and abs(x - 1) > ERROR, "临界分组待核")
            detail.append(f"| {label} | {name.removesuffix('600127')} | "
                          f"{x:+.2f} | {y:+.2f} | {total:+.2f} |")
    return "\n".join([*summary, "", *detail])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print", action="store_true", dest="show", help="打印计算表")
    args = parser.parse_args()
    data = sources()
    result = render(data)
    if args.show:
        print(result)
        return
    text = NOTE.read_text(encoding="utf-8")
    require(text.count(BEGIN) == text.count(END) == 1, "缺少唯一结果表标记")
    require(text.split(BEGIN)[1].split(END)[0].strip() == result, "结果不一致，用 --print 比较")
    print("四个窗口、22 行、两组门槛与原五只/全表分母一致。末位取整未改变分组和累计方向。")
    print("远东 10/13→14，单列，未计入窗口", data["10/13"]["远东股份"], data["10/14"]["远东股份"])
    print("仅核旧答表和笔记间的计算，不核行情或发言含义。")


if __name__ == "__main__":
    main()

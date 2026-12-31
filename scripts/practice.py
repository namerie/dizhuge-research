"""分轮显示练习 02。平时只打开所选轮的练习页，--check 才核对三页。"""

import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / "validation" / "practice"
PAGES = {1: "02-题面.md", 2: "02-补证.md", 3: "02-核对.md"}
CASES = ("A", "B", "C")
SECTION = re.compile(r"^## ([ABC])　", flags=re.MULTILINE)


def page(stage):
    path = ROOT / PAGES[stage]
    if path.is_symlink() or path.resolve().parent != ROOT:
        raise ValueError("练习页必须位于练习目录内")
    text = path.read_text(encoding="utf-8")
    if tuple(SECTION.findall(text)) != CASES:
        raise ValueError(f"第 {stage} 轮题号不全或顺序改变")
    intro, *parts = re.split(r"(?=^## )", text, flags=re.MULTILINE)
    footer = "## 复查说明" if stage == 3 else "## 下一轮"
    if len(parts) != 4 or not parts[-1].startswith(footer):
        raise ValueError(f"第 {stage} 轮标题结构改变")
    return intro, dict(zip(CASES, parts[:3], strict=True))


def display(stage, case):
    intro, cases = page(stage)
    text = (intro + cases[case]).rstrip()
    if stage < 3:
        text += f"\n\n保留本轮记录后再运行 `python -B scripts/practice.py {case} --stage {stage+1}`。\n"
    return text.strip()


def check():
    # 仅检查选定的泄露线索。换题须重做人工审读，不以词表替代语义核对。
    later = {1: ("2.88", "29.10", "龙版", "10:00:50", "10:31:45"),
             2: ("3.80", "未加第二笔", "11:07", "13:07", "11:04", "11:08", "6.86%")}
    for stage in PAGES:
        intro, cases = page(stage)
        text = intro + "".join(cases.values())
        if stage < 3:
            forbidden = [word for n, words in later.items() if n >= stage for word in words]
            if any(word in text for word in forbidden) or re.search(r"\]\(|\d+\.\d+ L\d", text):
                raise ValueError(f"第 {stage} 轮出现后续内容、链接或答案引文")
        for case, section in cases.items():
            if not section.startswith(f"## {case}　") or SECTION.findall(display(stage, case)) != [case]:
                raise ValueError(f"第 {stage} 轮题目交叉")
            if stage == 3 and re.findall(r"^(\d+)\. ", section, re.MULTILINE) != list("1234"):
                raise ValueError("核对点应为四个")
    print("三页九段检查通过。只检指定提示词和文档结构，不判断语义或盲测资格。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES, default="A", nargs="?", help="题号，默认 A")
    parser.add_argument("--stage", type=int, choices=PAGES, default=1, help="1 题面，2 补证，3 核对")
    parser.add_argument("--check", action="store_true", help="维护时核对三页，不输出答案")
    args = parser.parse_args()
    if args.check:
        check()
    else:
        print(display(args.stage, args.case))


if __name__ == "__main__":
    main()

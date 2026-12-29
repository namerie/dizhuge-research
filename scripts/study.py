"""按导出编号读取原话、历史回答和来源链接。只使用本地文件。"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "raw"
LABEL = {"user": "用户提交材料", "assistant": "旧 ChatGPT 回答"}
SCOPES = {"study": {"08", "09"}, "oct": {"10"}, "nov": {"11"}, "undated": {""}}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def records(scope):
    for rec in load_json(ROOT / "核对清单.json")["records"]:
        month = (rec.get("date") or "")[:2]
        if scope == "all" or month in SCOPES[scope]:
            yield rec


def messages(rec):
    path, = (ROOT / "JSON").glob(f"{rec['seq']:02d}_*.json")
    return load_json(path)["messages"]


def header(rec, msg=None):
    num = f"{rec['seq']:02d}"
    if msg:
        num += f".{msg['sequence']} {LABEL.get(msg['role'], msg['role'])}"
    return f"{num}  {rec.get('date') or '日期未定'}  {rec['title']}"


def selected(ref, scope):
    match = re.fullmatch(r"(\d+)\.(\d+)", ref)
    if not match:
        raise ValueError("用 会话号.消息号 定位，例如 11.1")
    number, seq = map(int, match.groups())
    rec = next((r for r in records(scope) if r["seq"] == number), None)
    if rec is None:
        raise ValueError("当前范围没有该会话，请先用 list 和相应 --scope 定位。")
    msg = next((m for m in messages(rec) if m["sequence"] == seq), None)
    if msg is None:
        raise ValueError("该会话没有这个消息号。")
    return rec, msg


def show(args):
    rec, msg = selected(args.ref, args.scope)
    print(header(rec, msg))
    if args.action == "links":
        links = msg.get("links") or []
        print(f"本条消息附 {len(links)} 个链接。链接属于整条消息，具体数字出处仍需辨别。")
        for n, (title, url) in enumerate(links, 1):
            print(n, " ".join(title.split()), url)
        return
    lines = msg["text"].splitlines()
    lo, hi = 1, len(lines)
    if args.lines:
        match = re.fullmatch(r"(\d+)(?:-(\d+))?", args.lines)
        if not match:
            raise ValueError("行号写成 9 或 9-21。")
        lo = int(match[1])
        hi = int(match[2] or match[1])
        if lo < 1 or hi < lo or lo > len(lines):
            raise ValueError(f"本条共 {len(lines)} 行，所选起止位置无效。")
    for num in range(lo, min(hi, len(lines)) + 1):
        print(f"L{num}  {lines[num-1]}")
    if not args.lines:
        for img in msg.get("images") or []:
            print("配图", img.get("file") or img.get("reason") or "未留存")


def search(args):
    wanted = {"user": {"user"}, "gpt": {"assistant"}, "both": set(LABEL)}[args.role]
    term = re.compile(re.escape(args.term), re.IGNORECASE)
    found = 0
    for rec in records(args.scope):
        for msg in messages(rec):
            if msg["role"] not in wanted:
                continue
            for line_no, line in enumerate(msg["text"].splitlines(), 1):
                hit = term.search(line)
                if not hit:
                    continue
                if found >= args.limit:
                    print("仅显示前", found, "处，可用 --limit 增加上限。")
                    return
                start = max(0, hit.start() - 50)
                end = hit.end() + 70
                excerpt = ("…" if start else "") + line[start:end]
                print(header(rec, msg), f"L{line_no}", excerpt + ("…" if end < len(line) else ""))
                found += 1
    print(f"找到 {found} 处。分支可能重复，命中次数不代表独立案例数。")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("list", "show", "search", "links"):
        sub = commands.add_parser(name)
        sub.add_argument("--scope", choices=[*SCOPES, "all"], default="study",
                         help="study 为 8、9 月，oct 为 10 月，nov 为 11 月，undated 为未定日期，all 为全部")
        if name in ("show", "links"):
            sub.add_argument("ref", help="会话号.消息号，例如 11.1")
        if name == "show":
            sub.add_argument("--lines", help="消息内行号或范围，例如 9-21")
        if name == "search":
            sub.add_argument("term", help="字面检索，不区分英文大小写")
            sub.add_argument("--role", choices=["user", "gpt", "both"], default="user")
            sub.add_argument("--limit", type=int, default=15)
    args = parser.parse_args()
    try:
        if args.action == "list":
            for rec in records(args.scope):
                print(header(rec), f"共 {rec['messages_count']} 条消息")
        elif args.action == "search":
            if not args.term.strip() or args.limit < 1:
                parser.error("关键词不能为空，--limit 应为正数。")
            search(args)
        else:
            show(args)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

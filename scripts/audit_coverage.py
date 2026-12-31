"""只读第 1–38 组、一篇周期笔记和 8–10 月消息。仅输出统计和行号。"""

import argparse
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import check_notes
import study

ROOT = Path(__file__).resolve().parents[1]
NOTE = ROOT / "topics" / "前三十八组的引用缺口.md"
BEGIN, END = "<!-- coverage:begin -->", "<!-- coverage:end -->"


def sources():
    notes = [ROOT / "cycles" / "09-17至24-金丹与金健.md"]
    for i in range(1, 39):
        path, = (ROOT / "questions").glob(f"{i:02d}-*.md")
        notes.append(path)
    cites = defaultdict(set)
    for path in notes:
        for ref, start, end in check_notes.CITE.findall(path.read_text(encoding="utf-8")):
            cites[ref].update(range(int(start), int(end or start) + 1))
    groups, months = defaultdict(list), {}
    for scope in ("study", "oct"):
        for record in study.records(scope):
            month = record["date"][:2]
            if month not in ("08", "09", "10"):
                raise ValueError("超出训练范围")
            for msg in study.messages(record):
                ref = f"{record['seq']:02d}.{msg['sequence']}"
                if ref in months or msg["role"] not in study.LABEL:
                    raise ValueError("消息编号重复或角色未知")
                months[ref] = month
                groups[msg["role"], msg["text"]].append(ref)
                if not msg["text"].strip() and not msg.get("images"):
                    raise ValueError("存在无正文且无附图的消息，须另核")
    if cites.keys() - months.keys():
        raise ValueError("引用不在训练清单")
    return groups, months, cites


def runs(left, right, minimum=3):
    """两文逐行精确比较。每条对角线只取连续相同段，去掉段首尾空白行。"""
    for i, line in enumerate(left):
        for j, other in enumerate(right):
            if line != other or (i and j and left[i-1] == right[j-1]):
                continue
            offsets = []
            for k, (x, y) in enumerate(zip(left[i:], right[j:])):
                if x != y:
                    break
                if x.strip():
                    offsets.append(k)
            if len(offsets) >= minimum and sum(len(left[i+k]) for k in offsets) >= 30:
                yield [(i+k+1, j+k+1) for k in offsets]


def render(groups, months, cites):
    table = ["| 材料 | 原编号有引 / 全部 | 同文合并有引 / 全部 | 非空行有引 / 全部 |",
             "|---|---:|---:|---:|"]
    texts, used = {}, {}
    for role, title in (("user", "提交材料"), ("assistant", "旧答")):
        ids, hits, lines, covered = [], 0, 0, 0
        missing = []
        for (kind, body), refs in groups.items():
            if kind != role:
                continue
            ids.extend(refs)
            key = refs[0]
            valid = {i for i, s in enumerate(body.splitlines(), 1) if s.strip()}
            used[key] = valid.intersection(set().union(*(cites.get(k, set()) for k in refs)))
            lines += len(valid)
            covered += len(used[key])
            if used[key]:
                hits += 1
            else:
                missing.append(key + ("（无正文）" if not valid else ""))
            if role == "user" and valid:
                texts[key] = body.splitlines()
        table.append(f"| {title} | {sum(r in cites for r in ids)} / {len(ids)} | "
                     f"{hits} / {hits+len(missing)} | {covered} / {lines} |")
        table.append(f"| 同文合并后无引 | {'、'.join(missing)} | — | — |")

    def blocks(minimum):
        for a, b in combinations(texts, 2):
            for pairs in runs(texts[a], texts[b], minimum):
                both = sum(i in used[a] and j in used[b] for i, j in pairs)
                yield a, b, pairs, both

    table += ["", "| 提交材料左段 | 右段 | 相同非空行对 | 两边都被引 |",
              "|---|---|---:|---:|"]
    for a, b, pairs, both in blocks(3):
        first, last = pairs[0], pairs[-1]
        table.append(f"| `{a} L{first[0]}–{last[0]}` | `{b} L{first[1]}–{last[1]}` | "
                     f"{len(pairs)} | {both} |")
    strict = list(blocks(5))
    table += ["", f"提高到至少五个非空行，剩 {len(strict)} 段，"
              f"两边都被引的有 {sum(row[3] for row in strict)} 对。"]
    duplicate = ["/".join(v) for v in groups.values() if len(v) > 1]
    table += ["", f"同文多编号共 {len(duplicate)} 组。", "", "、".join(duplicate)]
    sessions = {int(k.split(".")[0]) for k in months}
    cited = {int(k.split(".")[0]) for k in cites}
    table += ["", f"带行号引用涉及 {len(cited)} / {len(sessions)} 份会话。"]
    return "\n".join(table)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print", action="store_true", dest="show")
    args = parser.parse_args()
    result = render(*sources())
    if args.show:
        print(result)
        return
    note = NOTE.read_text(encoding="utf-8")
    if note.count(BEGIN) != 1 or note.count(END) != 1 or (
        note.partition(BEGIN)[2].partition(END)[0].strip() != result
    ):
        raise SystemExit("覆盖统计已变化，请用 --print 复查")
    print("第 1–38 组和一篇周期笔记的编号、正文、非空行、重合段及会话覆盖与表一致。")


if __name__ == "__main__":
    main()

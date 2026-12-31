"""核对研究笔记的引用范围和仓库内相对链接，只读 8 至 10 月的被引材料。"""

from collections import Counter
from functools import cache
from pathlib import Path
import re

import study

ROOT = Path(__file__).resolve().parents[1]
CITE = re.compile(r"(?<!\d)(\d{1,2}\.\d+) L(\d+)(?:[–-](\d+))?")
LINK = re.compile(r"\]\(([^)]+)\)")


def main():
    scopes = {
        rec["seq"]: scope
        for scope in ("study", "oct")
        for rec in study.records(scope)
    }

    @cache
    def cited_message(ref):
        number = int(ref.split(".")[0])
        if number not in scopes:
            raise ValueError(f"{ref} 超出 8 至 10 月范围，未读正文")
        _, message = study.selected(ref, scopes[number])
        return message["role"], message["text"].splitlines()

    notes = [ROOT / "PROGRESS.md"]
    for folder in ("questions", "cycles", "topics", "validation", "validation/practice"):
        notes.extend(sorted((ROOT / folder).glob("*.md")))
    roles = Counter()
    links = 0
    for path in notes:
        for num, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            location = f"{path.relative_to(ROOT)} L{num}"
            for ref, lo, hi in CITE.findall(line):
                try:
                    role, lines = cited_message(ref)
                except ValueError as error:
                    raise SystemExit(f"{location} {error}") from error
                start, end = int(lo), int(hi or lo)
                valid = 1 <= start <= end <= len(lines)
                if not valid or not any(s.strip() for s in lines[start - 1:end]):
                    raise SystemExit(f"{location} {ref} L{start}–{end} 越界或全空")
                roles[role] += 1
            for link in LINK.findall(line):
                target = link.split("#", 1)[0]
                if not target or "://" in target or target.startswith("mailto:"):
                    continue
                dest = (path.parent / target).resolve()
                if not dest.is_relative_to(ROOT) or not dest.exists():
                    raise SystemExit(f"{location} 仓库内链接无效 {target}")
                links += 1

    print(f"{len(notes)} 份笔记及进度，{sum(roles.values())} 处带行号引用，"
          f"涉及 {cited_message.cache_info().currsize} 条消息，{links} 处本地链接")
    for role, count in sorted(roles.items()):
        print(study.LABEL.get(role, role), count)
    print("按引用出现次数计。未判断段内发言人、语义、行情真实性或独立样本数。")


if __name__ == "__main__":
    main()

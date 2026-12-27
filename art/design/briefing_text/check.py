"""Check both Chinese briefing files against the English display slots."""
from pathlib import Path
import re

root = Path(__file__).resolve().parent
allowed = set("RAM kB CD X CCWR BASIC PRINT GOTO RACV H M G P a b y f t o kqs "
              "kzzs wmp kqgs Mls kqls jFps kjgs bqs pgs mkgs Mvs mjrs gs".split())


def read(name, lang):
    return (root / f"{name}_{lang}.txt").read_text(encoding="utf-8")


def check(line, limit, where):
    body = line.lstrip()
    if limit == 28 and body.startswith(("%", "~")):
        body = body[1:].lstrip()
    assert not re.match(r'[，。！？、：；”’）】》…—,.!?;:)]', body) or re.match(
        r'\.\d', body), (where, line)
    assert sum(1 if c.isascii() else 2 for c in line) <= 2 * limit, (where, line)
    assert set(re.findall("[A-Za-z]+", line)) <= allowed, (where, line)


def missions(lang):
    return [part.splitlines() for part in read("missions", lang).removesuffix("\n").split("\n\n")]


source, target = missions("en"), missions("zh")
assert len(source) == len(target) == 70
for (heading, *en), (title, *zh) in zip(source, target):
    assert heading == title and all(s.strip() and s == s.strip() for s in zh), heading
    scroll = heading.startswith("[scroll ")
    assert 2 <= len(zh) <= (len(en) if scroll else 10), heading
    assert zh[0].startswith("%") == scroll and not any(s.startswith("%") for s in zh[1:])
    assert sum(s.startswith("~") for s in zh) == sum(s.startswith("~") for s in en), heading
    for line in zh:
        check(line, 28 if scroll else 26, heading)

source, target = [read("videos", lang).splitlines() for lang in ("en", "zh")]
assert len(source) == len(target)
assert sum(s.startswith("#### ") for s in source) == 30
for n, (en, zh) in enumerate(zip(source, target), 1):
    if en.startswith("#### ") or zh.startswith("#### "):
        assert en == zh, n
        continue
    assert en.strip() or not zh.strip(), n
    assert re.findall(r"\d+", en) == re.findall(r"\d+", zh), (n, en, zh)
    # Four stray letters are part of the original numeric tables.
    if re.fullmatch(r"[\s\d.%+()'=yfot-]+", en) and re.search(r"\d", en):
        assert en == zh, n
    check(zh, 13, n)
print(f"OK: 70 mission entries, 30 videos, {len(target)} video lines")

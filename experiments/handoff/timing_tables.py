"""Render study clocks without rounding before addition or subtraction."""
from itertools import groupby
import re


def seconds(ns, places=3, *, signed=False):
    sign = "+" if signed else ""
    return f"{ns / 1e9:{sign}.{places}f}".replace("-", "−")


def table(columns, rows, *, label=0):
    def line(cells):
        return "| " + " | ".join(map(str, cells)) + " |"

    names = columns.split(" | ")
    alignment = ["---" if i == label else "---:" for i in range(len(names))]
    return "\n".join([line(names), line(alignment), *map(line, rows)])


def check(page, record, *expected):
    """Associate each comparison with the tables after its own recording link."""
    link = f"]({record.name})"
    body = page.read_text(encoding="utf-8")
    if body.count(link) != 1:
        raise ValueError(f"{page.name} needs one link to {record.name}")
    lines = re.split(r"\]\([^)]*\.jsonl\)", body.partition(link)[2], maxsplit=1)[0].splitlines()
    blocks = ("\n".join(group) for rows, group in groupby(lines, lambda s: s.startswith("|")) if rows)
    for target in expected:
        if next(blocks, None) != target:
            raise ValueError(f"{page.name} has stale numbers for {record.name}\n{target}")

"""Markdown emission helpers — prevent trailing whitespace in generated evidence."""

from __future__ import annotations


def sanitize_markdown_line(line: str) -> str:
    return line.rstrip()


def render_markdown(lines: list[str]) -> str:
    cleaned = [sanitize_markdown_line(line) for line in lines]
    while cleaned and cleaned[-1] == "":
        cleaned.pop()
    return "\n".join(cleaned) + "\n"
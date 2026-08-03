"""Parse the model's full output into (thinking, html, suggestions).

Mirrors the frontend state machine. Includes degradation logic for when the
sentinel markers are missing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .agent import HTML_MARK, SUGGESTIONS_MARK, THINKING_MARK


@dataclass
class ParsedOutput:
    thinking: str = ""
    html: str = ""
    suggestions: list[str] = field(default_factory=list)


def _split_suggestions(raw: str) -> list[str]:
    parts = [p.strip() for p in raw.replace("｜", "|").split("|")]
    return [p for p in parts if p]


def parse_output(text: str) -> ParsedOutput:
    has_thinking = THINKING_MARK in text
    has_html = HTML_MARK in text
    has_suggestions = SUGGESTIONS_MARK in text

    # Happy path: HTML sentinel present.
    if has_html:
        _, _, after_html_mark = text.partition(HTML_MARK)

        thinking = ""
        if has_thinking:
            _, _, after_think = text.partition(THINKING_MARK)
            thinking = after_think.partition(HTML_MARK)[0].strip()
        else:
            thinking = text.partition(HTML_MARK)[0].strip()

        if has_suggestions:
            html_part, _, sugg_part = after_html_mark.partition(SUGGESTIONS_MARK)
            suggestions = _split_suggestions(sugg_part)
        else:
            html_part = after_html_mark
            suggestions = []

        return ParsedOutput(
            thinking=thinking,
            html=html_part.strip(),
            suggestions=suggestions,
        )

    # Degradation: no HTML sentinel. Try to detect an actual HTML document.
    match = re.search(r"<!DOCTYPE html|<html", text, re.IGNORECASE)
    if match:
        idx = match.start()
        thinking = text[:idx]
        if has_thinking:
            thinking = thinking.partition(THINKING_MARK)[2]
        html = text[idx:]
        suggestions: list[str] = []
        if has_suggestions:
            html, _, sugg_part = html.partition(SUGGESTIONS_MARK)
            suggestions = _split_suggestions(sugg_part)
        return ParsedOutput(
            thinking=thinking.strip(),
            html=html.strip(),
            suggestions=suggestions,
        )

    # No HTML at all: whole thing is thinking text.
    thinking = text
    if has_thinking:
        thinking = text.partition(THINKING_MARK)[2]
    return ParsedOutput(thinking=thinking.strip(), html="", suggestions=[])

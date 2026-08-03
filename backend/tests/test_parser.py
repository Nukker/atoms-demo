"""Tests for the generation output parser (core logic + degradation paths)."""
from app.agent import HTML_MARK, SUGGESTIONS_MARK, THINKING_MARK
from app.parser import parse_output

HTML_DOC = "<!DOCTYPE html><html><body><h1>Hi</h1></body></html>"


def test_full_three_sections():
    text = (
        f"{THINKING_MARK}\n我先规划一下。\n"
        f"{HTML_MARK}\n{HTML_DOC}\n"
        f"{SUGGESTIONS_MARK}\n城市搜索 | 定位 | 天气图标\n"
    )
    result = parse_output(text)
    assert result.thinking == "我先规划一下。"
    assert result.html == HTML_DOC
    assert result.suggestions == ["城市搜索", "定位", "天气图标"]


def test_html_contains_html_tags_not_confused():
    # The HTML document itself contains </html>; the namespaced sentinels
    # must not cause early truncation.
    text = f"{THINKING_MARK}\nplan\n{HTML_MARK}\n{HTML_DOC}\n{SUGGESTIONS_MARK}\na | b\n"
    result = parse_output(text)
    assert result.html == HTML_DOC
    assert "</html>" in result.html


def test_missing_suggestions():
    text = f"{THINKING_MARK}\nplan\n{HTML_MARK}\n{HTML_DOC}"
    result = parse_output(text)
    assert result.html == HTML_DOC
    assert result.suggestions == []


def test_missing_thinking_mark():
    text = f"some preamble\n{HTML_MARK}\n{HTML_DOC}\n{SUGGESTIONS_MARK}\nx | y\n"
    result = parse_output(text)
    assert result.html == HTML_DOC
    assert result.suggestions == ["x", "y"]


def test_degradation_no_marks_but_has_doctype():
    text = f"I thought about it. {HTML_DOC}"
    result = parse_output(text)
    assert result.html.startswith("<!DOCTYPE html")
    assert "I thought about it." in result.thinking


def test_degradation_no_html_at_all():
    text = "抱歉，我需要更多信息才能构建这个应用。"
    result = parse_output(text)
    assert result.html == ""
    assert "抱歉" in result.thinking


def test_fullwidth_suggestion_separator():
    text = f"{HTML_MARK}\n{HTML_DOC}\n{SUGGESTIONS_MARK}\n甲｜乙｜丙\n"
    result = parse_output(text)
    assert result.suggestions == ["甲", "乙", "丙"]

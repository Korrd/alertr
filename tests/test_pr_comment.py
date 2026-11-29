"""Tests for scripts/pr_comment.py, which posts the Claude review on PRs."""

import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "pr_comment", Path(__file__).parent.parent / "scripts" / "pr_comment.py"
)
assert _spec and _spec.loader
pr_comment = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pr_comment)

MARKER = "<!-- claude-review -->"


def _comment(id_: int, login: str, body: str) -> dict:
    return {"id": id_, "user": {"login": login}, "body": body}


class TestFindOwnComment:
    def test_ignores_marker_posted_by_someone_else(self):
        pages = [[_comment(1, "stranger", f"{MARKER}\nspoof")]]
        assert pr_comment.find_own_comment(pages, MARKER) is None

    def test_ignores_bot_comment_with_other_marker(self):
        pages = [[_comment(1, pr_comment.BOT, "<!-- other -->\nx")]]
        assert pr_comment.find_own_comment(pages, MARKER) is None

    def test_finds_bot_comment_on_a_later_page(self):
        first = [_comment(i, "someone", "hi") for i in range(99)]
        first.append(_comment(500, "stranger", f"{MARKER}\nspoof"))
        second = [_comment(777, pr_comment.BOT, f"{MARKER}\nold")]
        assert pr_comment.find_own_comment([first, second], MARKER) == 777

    def test_no_comments(self):
        assert pr_comment.find_own_comment([[]], MARKER) is None

    def test_stops_reading_pages_at_the_first_match(self):
        def pages():
            yield [_comment(42, pr_comment.BOT, f"{MARKER}\nold")]
            pytest.fail("read a page after the match")

        assert pr_comment.find_own_comment(pages(), MARKER) == 42


class TestCommentBody:
    def test_starts_with_marker(self):
        assert pr_comment.comment_body(MARKER, "text") == f"{MARKER}\ntext"

    def test_long_text_is_cut_to_fit(self):
        body = pr_comment.comment_body(MARKER, "x" * 70000)
        assert len(body) < 65536
        assert body.endswith("workflow run summary.)")

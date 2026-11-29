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


class FakeGitHub:
    """Stands in for pr_comment._request: serves comment pages, records writes."""

    def __init__(self, pages: list[list[dict]]):
        self.pages = pages
        self.calls: list[tuple[str, str, dict | None]] = []

    def __call__(self, method, url, token, payload=None):
        self.calls.append((method, url, payload))
        if method == "GET":
            page = int(url.rsplit("page=", 1)[1])
            return self.pages[page - 1] if page <= len(self.pages) else []
        return {"id": 1}

    def gets(self) -> list[str]:
        return [url for method, url, _ in self.calls if method == "GET"]

    def writes(self) -> list[tuple[str, str]]:
        return [(method, url) for method, url, _ in self.calls if method != "GET"]


def _full_page(start: int) -> list[dict]:
    return [_comment(start + i, "someone", "hi") for i in range(pr_comment.PAGE_SIZE)]


class TestCommentPages:
    def test_short_first_page_is_the_last(self, monkeypatch):
        fake = FakeGitHub([[_comment(1, "someone", "hi")]])
        monkeypatch.setattr(pr_comment, "_request", fake)
        pages = list(pr_comment._comment_pages("https://api", "2", "tok"))
        assert len(pages) == 1
        assert fake.gets() == ["https://api/issues/2/comments?per_page=100&page=1"]

    def test_full_page_is_followed_by_the_next(self, monkeypatch):
        fake = FakeGitHub([_full_page(0), [_comment(999, "someone", "hi")]])
        monkeypatch.setattr(pr_comment, "_request", fake)
        pages = list(pr_comment._comment_pages("https://api", "2", "tok"))
        assert [len(p) for p in pages] == [100, 1]
        assert [u.rsplit("page=", 1)[1] for u in fake.gets()] == ["1", "2"]

    def test_exactly_full_pages_end_with_an_empty_page(self, monkeypatch):
        fake = FakeGitHub([_full_page(0)])
        monkeypatch.setattr(pr_comment, "_request", fake)
        pages = list(pr_comment._comment_pages("https://api", "2", "tok"))
        assert [len(p) for p in pages] == [100, 0]


class TestMain:
    @pytest.fixture
    def run(self, monkeypatch, tmp_path):
        monkeypatch.setenv("GH_TOKEN", "tok")
        monkeypatch.setenv("PR_NUMBER", "2")
        monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")
        monkeypatch.setenv("GITHUB_API_URL", "https://api")
        review = tmp_path / "review.md"
        review.write_text("## Claude review\n")

        def run(pages):
            fake = FakeGitHub(pages)
            monkeypatch.setattr(pr_comment, "_request", fake)
            pr_comment.main(["pr_comment.py", "claude-review", str(review)])
            return fake

        return run

    def test_posts_when_there_is_no_earlier_comment(self, run):
        fake = run([[_comment(500, "stranger", f"{MARKER}\nspoof")]])
        assert fake.writes() == [("POST", "https://api/repos/owner/repo/issues/2/comments")]
        assert fake.calls[-1][2] == {"body": f"{MARKER}\n## Claude review\n"}

    def test_updates_its_comment_on_a_later_page(self, run):
        fake = run([_full_page(0), [_comment(777, pr_comment.BOT, f"{MARKER}\nold")]])
        assert fake.writes() == [("PATCH", "https://api/repos/owner/repo/issues/comments/777")]


class TestCommentBody:
    def test_starts_with_marker(self):
        assert pr_comment.comment_body(MARKER, "text") == f"{MARKER}\ntext"

    def test_long_text_is_cut_to_fit(self):
        body = pr_comment.comment_body(MARKER, "x" * 70000)
        assert len(body) < 65536
        assert body.endswith("workflow run summary.)")

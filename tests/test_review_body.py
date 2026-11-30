"""Tests for scripts/review_body.py, which decides whether Claude's review is posted."""

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "review_body", Path(__file__).parent.parent / "scripts" / "review_body.py"
)
assert _spec and _spec.loader
review_body = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(review_body)

TOKEN = "sk-ant-oat01-" + "a" * 40
REVIEW = "No findings."


class TestProblem:
    def test_clean_review_passes(self):
        assert review_body.problem(REVIEW, 0, TOKEN) is None

    def test_this_token_is_withheld(self):
        assert "token" in review_body.problem(f"{REVIEW}\n{TOKEN}", 0, TOKEN)

    def test_any_anthropic_token_is_withheld(self):
        other = "sk-ant-api03-" + "B" * 30
        assert "token" in review_body.problem(f"see {other}", 0, TOKEN)

    def test_short_sk_ant_mention_is_not_a_token(self):
        assert review_body.problem("tokens look like `sk-ant-...`", 0, TOKEN) is None

    def test_token_check_wins_over_a_failure_message(self):
        # The failure message quotes the output, so it must never carry a token.
        reason = review_body.problem(f"error {TOKEN}", 1, TOKEN)
        assert TOKEN not in reason
        assert "token" in reason

    def test_failed_run_shows_claudes_error(self):
        reason = review_body.problem("API Error: usage limit\nreached", 1, TOKEN)
        assert reason.startswith("::warning::")
        assert "exited with 1" in reason
        assert "usage limit reached" in reason

    def test_empty_output_is_not_posted(self):
        assert review_body.problem("", 0, TOKEN).startswith("::warning::")

    def test_whitespace_output_is_not_posted(self):
        assert review_body.problem(" \n\n", 0, TOKEN) is not None


class TestMain:
    def test_writes_the_comment_for_a_clean_review(self, tmp_path, monkeypatch):
        monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", TOKEN)
        body, review = tmp_path / "body.md", tmp_path / "review.md"
        body.write_text(f"{REVIEW}\n")
        assert review_body.main(["x", "0", str(body), str(review)]) == 0
        text = review.read_text()
        assert text.startswith("## Claude review\n\nNo findings.\n")
        assert text.rstrip().endswith(review_body.FOOTER)

    def test_writes_nothing_when_withheld(self, tmp_path, monkeypatch, capsys):
        monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", TOKEN)
        body, review = tmp_path / "body.md", tmp_path / "review.md"
        body.write_text(TOKEN)
        assert review_body.main(["x", "0", str(body), str(review)]) == 1
        assert not review.exists()
        assert TOKEN not in capsys.readouterr().out

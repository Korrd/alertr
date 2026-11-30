#!/usr/bin/env python3
"""Check Claude's output and write the PR comment, for scripts/pr-review.sh.

Exits 1, writing nothing, when the output contains a token, when Claude
failed (its error is shown as a warning on the run), or when it is empty.
Needs CLAUDE_CODE_OAUTH_TOKEN.

    scripts/review_body.py <claude-exit-status> <claude-output> <review.md>
"""

from __future__ import annotations

import os
import re
import sys

# Any Anthropic key or token, not just this one.
TOKEN_PATTERN = re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")
FOOTER = "<sub>Read-only review against AGENTS.md, by scripts/pr-review.sh. It does not block merging.</sub>"


def problem(text: str, status: int, token: str) -> str | None:
    """Why the output must not be posted, or None if it can be.

    The token check comes first, so a failure message never shows a token.
    It is a last check, not the control: it only catches a token written as is.
    """
    if (token and token in text) or TOKEN_PATTERN.search(text):
        return "The review contains a token, so it is not posted."
    if status != 0:
        # Claude prints its errors, such as a reached usage limit, where the
        # review would go.
        detail = " ".join(text[:1000].split())
        return f"::warning::No review: Claude exited with {status}. {detail}"
    if not text.strip():
        return "::warning::No review: Claude's output was empty."
    return None


def comment(text: str) -> str:
    return f"## Claude review\n\n{text.rstrip()}\n\n{FOOTER}\n"


def main(argv: list[str]) -> int:
    status, body_path, review_path = int(argv[1]), argv[2], argv[3]
    with open(body_path) as f:
        text = f.read()
    reason = problem(text, status, os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", ""))
    if reason:
        print(reason)
        return 1
    with open(review_path, "w") as f:
        f.write(comment(text))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

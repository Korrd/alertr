#!/usr/bin/env python3
"""Post <file> as a comment on the PR, or update the comment posted before
under the same <name>. Needs GH_TOKEN, GITHUB_REPOSITORY and PR_NUMBER.

    scripts/pr_comment.py <name> <file>
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from collections.abc import Iterable, Iterator
from typing import Any

BOT = "github-actions[bot]"
PAGE_SIZE = 100
# GitHub refuses comments over 65,536 characters.
MAX_TEXT = 64000


def find_own_comment(pages: Iterable[list[dict[str, Any]]], marker: str) -> int | None:
    """Return the id of the bot's comment that starts with marker, or None.

    Anyone can comment on a public repo, so the marker alone isn't enough.
    Stops reading pages at the first match.
    """
    for page in pages:
        for comment in page:
            if comment["user"]["login"] == BOT and comment["body"].startswith(marker):
                return int(comment["id"])
    return None


def comment_body(marker: str, text: str) -> str:
    """The marker line, then the text, cut short to fit GitHub's limit."""
    if len(text) > MAX_TEXT:
        text = text[:MAX_TEXT] + "\n\n(Cut short. The full review is in the workflow run summary.)"
    return f"{marker}\n{text}"


def _request(method: str, url: str, token: str, payload: dict[str, str] | None = None) -> Any:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def _comment_pages(api: str, pr: str, token: str) -> Iterator[list[dict[str, Any]]]:
    page = 1
    while True:
        comments = _request("GET", f"{api}/issues/{pr}/comments?per_page={PAGE_SIZE}&page={page}", token)
        yield comments
        if len(comments) < PAGE_SIZE:
            return
        page += 1


def main(argv: list[str]) -> None:
    name, path = argv[1], argv[2]
    token = os.environ["GH_TOKEN"]
    pr = os.environ["PR_NUMBER"]
    base = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    api = f"{base}/repos/{os.environ['GITHUB_REPOSITORY']}"
    marker = f"<!-- {name} -->"
    with open(path) as f:
        body = comment_body(marker, f.read())

    comment_id = find_own_comment(_comment_pages(api, pr, token), marker)
    if comment_id is None:
        _request("POST", f"{api}/issues/{pr}/comments", token, {"body": body})
    else:
        _request("PATCH", f"{api}/issues/comments/{comment_id}", token, {"body": body})


if __name__ == "__main__":
    main(sys.argv)

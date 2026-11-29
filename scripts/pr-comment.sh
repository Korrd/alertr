#!/usr/bin/env bash
# Posts <file> as a comment on the PR, or updates the comment it posted
# before under the same <name>. Needs GH_TOKEN, GITHUB_REPOSITORY and
# PR_NUMBER. Uses curl and python3, which the runner host has.
#
#   scripts/pr-comment.sh <name> <file>
set -euo pipefail

name=$1
file=$2
export MARKER="<!-- $name -->"
api="https://api.github.com/repos/$GITHUB_REPOSITORY"
auth=(-H "Authorization: Bearer $GH_TOKEN" -H "Accept: application/vnd.github+json")

# Its earlier comment: posted by the Actions bot and starting with the marker,
# on any page. Anyone can comment on a public repo, so the marker alone
# isn't enough.
id=""
page=1
while :; do
  found=$(curl -fsS "${auth[@]}" "$api/issues/$PR_NUMBER/comments?per_page=100&page=$page" \
    | python3 -c 'import json, os, sys
comments = json.load(sys.stdin)
mine = [c["id"] for c in comments if c["user"]["login"] == "github-actions[bot]" and c["body"].startswith(os.environ["MARKER"])]
print(mine[0] if mine else "-", len(comments))')
  read -r id count <<< "$found"
  [ "$id" = "-" ] && id=""
  if [ -n "$id" ] || [ "$count" -lt 100 ]; then break; fi
  page=$((page + 1))
done

# GitHub refuses comments over 65,536 characters.
python3 -c 'import json, os, sys
text = open(sys.argv[1]).read()
if len(text) > 64000:
    text = text[:64000] + "\n\n(Cut short. The full review is in the workflow run summary.)"
print(json.dumps({"body": os.environ["MARKER"] + "\n" + text}))' "$file" \
  | if [ -n "$id" ]; then
      curl -fsS -X PATCH "${auth[@]}" "$api/issues/comments/$id" --data @- > /dev/null
    else
      curl -fsS -X POST "${auth[@]}" "$api/issues/$PR_NUMBER/comments" --data @- > /dev/null
    fi

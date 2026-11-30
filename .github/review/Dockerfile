# Claude Code for scripts/pr-review.sh, built on the runner for each review
# (layers cached between runs).
FROM docker.io/library/node:24-slim@sha256:873f586f3794f52281bd039bf02c048a0be08fde619338f9941bad1eb6b34530

ARG CLAUDE_CODE_VERSION=2.1.332
RUN npm install --global "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}"

# It runs as the runner's user, who has no home in the image.
ENV HOME=/tmp

# Rules for coding agents in this repo

## General

- **Commit and push only when the maintainer asks for that change.** Otherwise leave changes uncommitted in the working tree.
- **These rules live only in this file.** Don't add a `CLAUDE.md` or `CLAUDE.local.md` here or above: Claude Code then stops reading `AGENTS.md`.
- **Do the simplest thing that works.** No new dependency, tool or component unless the need is real.
- **A change isn't done until it's verified.** `ruff check .` and `pytest` pass. A change to the image is built and run: the CLI starts, the dashboard answers, and trivy finds no high or critical vulnerability with a fix.

## Disks

- **Checks must not wake parked disks more than they have to.** SMART and LVM checks spin up disks that are parked to stay quiet and save wear. The homelab's 12-hour interval is deliberate: never shorten it, and never add disk access between runs.
- **A disk that stops answering must still raise an alert.** Dead-disk detection relies on smartctl's exit codes; a change to how smartctl is called keeps them meaningful.

## Data

- **No change may lose history.** Schema changes bump `SCHEMA_VERSION` in `db.py` and add a forward-only step to `Database._migrate`, with a test that migrates a database of the previous version.
- **Timestamps are UTC.** Write them with `timeutil.utcnow()` and read them with `timeutil.parse_ts()`.

## Alerts

- **An alert is never lost silently.** A failed send is retried on the next run, and a recovery is reported once the issue clears.

## Security

- **Only the collector is privileged.** The dashboard runs unprivileged: nothing under `web/` runs subprocesses or touches devices, and it reads what the collector stored.
- **Dashboard input is validated.** A bad query parameter returns 422, never 500.
- **This repo is public.** No secrets, hostnames, IP addresses, disk serials or other details of a real homelab in code, tests, fixtures or screenshots.
- **CI runs on the home server.** Workflows pin actions to a commit and give each job only the permissions it needs. Code from a fork's PR never runs there: it goes to GitHub's runners, without secrets, or doesn't run.

## Writing

- **Comments stay practical.** A comment says what the code does or why it has to be this way, and only where that isn't obvious. Never narrate changes or history.
- **Don't hard-wrap Markdown.** Write each paragraph and list item as one line.

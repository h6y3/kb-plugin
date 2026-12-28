# kb-plugin

[![test](https://github.com/h6y3/kb-plugin/actions/workflows/test.yml/badge.svg)](https://github.com/h6y3/kb-plugin/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Knowledge bases made of small Markdown notes that link to each other, with a linter that keeps
them honest. Coding agents and people can both read them and keep them up.

It comes as a plugin for [Claude Code](https://code.claude.com) and a package for
[pi](https://pi.dev), on top of one Python file that works without either.

## Why

Agents forget everything between sessions, and wikis rot because nothing checks them. A knowledge
base here is plain files in your repo or folder, with rules a program enforces:

- Every note makes one point and has a type, such as a decision or a procedure, with the sections
  that type needs.
- Every note is linked, and every note can be reached from one entry note. Nothing gets lost.
- Notes that have not been checked for too long get flagged. Notes about code get flagged when
  that code changes after them.
- Secrets are rejected by pattern before they are committed.
- The rules live in one file, `kb.toml`, and the written rules in `SYNTAX.md` are generated from
  it, so what an agent is told always matches what the linter checks.

It fits four kinds of knowledge base out of the box: general facts and knowledge, maintenance
manuals, a wiki for a codebase, and a commonplace book. You can change the note types to fit
anything else.

## What a knowledge base looks like

    docs/kb/
      README.md      how to read and change it, for people
      kb.toml        the rules
      SYNTAX.md      the rules in words, written from kb.toml
      tools/kb.py    the linter and helper commands
      notes/
        start-here.md
        decision-use-postgres.md
        ...

A note:

    ---
    id: decision-use-postgres
    title: Use Postgres for the job queue
    type: decision
    status: current
    created: 2026-03-02
    updated: 2026-03-02
    tags: [database, queue]
    ---
    # Use Postgres for the job queue

    ## Context

    We needed a queue and already run Postgres, see [[component-database]].
    ...

This repo keeps its own developer notes this way, in [docs/kb](docs/kb). Start at
[docs/kb/notes/start-here.md](docs/kb/notes/start-here.md) to see a real one.

## Install

Pick the one that matches how you work. You need Python 3.9 or newer and git.

### Claude Code

    claude plugin marketplace add h6y3/kb-plugin
    claude plugin install kb@kb-plugin

Start a new session afterwards.

### pi

    pi install git:github.com/h6y3/kb-plugin

### No agent, or a different agent

Clone the repo and run the tool directly. Nothing else is installed.

    git clone https://github.com/h6y3/kb-plugin
    python3 kb-plugin/tool/kb.py init path/to/kb \
      --profile kb-plugin/profiles/general.toml \
      --name "My notes" --purpose "What this covers and who reads it."

## Start a knowledge base

With the plugin, ask your agent: "set up a knowledge base for this repo", or run the `kb-init`
skill (`/kb:kb-init` in Claude Code, `/skill:kb-init` in pi). It picks a place and a preset with
you, creates the folder and writes the first real notes from what the project already has.

Presets:

| Preset | For | Note types |
|---|---|---|
| `general` | facts and knowledge on any subject | index, fact, concept, howto, decision, question |
| `operations` | machines, networks and services you run | index, bootstrap, reference, decision, runbook |
| `manual` | maintaining equipment: a car, a house, a machine | index, equipment, procedure, schedule, troubleshooting, part, record |
| `codebase` | a wiki for a code repo, kept beside the code | index, overview, component, decision, howto, runbook, reference |
| `commonplace` | quotes, ideas and sources collected over time | index, quote, idea, source |

## What the plugin adds

| | What it does |
|---|---|
| `kb-init` skill | Sets up a knowledge base and writes the first notes. |
| `kb-note` skill | Adds or changes notes the right way: search first, one idea per note, link both ways, lint, commit. |
| `kb-ask` skill | Answers a question from the notes, names the notes it used, and says when the notes do not have the answer. |
| `kb-audit` skill | Compares the notes with the real thing, works through stale notes, drafts and duplicates, tests the result on a fresh reader, and updates the knowledge base's copy of the tool. |
| Session message | When a session starts in a project with a knowledge base, the agent is told where it is and to look there first. |
| Lint after edit | Right after the agent edits a note, the linter runs and the agent sees that note's errors. |

## It works without the plugin

A knowledge base carries everything it needs, so a teammate who clones your repo and has never
heard of this plugin can still use it, with any editor or any coding agent.

- `tools/kb.py` is copied into the knowledge base. It is one file with no dependencies.
- `README.md` in the knowledge base tells people how to read it and how to change it.
- `init` adds a short section to the project's `AGENTS.md` and `CLAUDE.md` that tells any agent
  where the notes are, to look there before answering, and how to lint after a change. Run
  `init` with `--no-agents` to skip this, or `python3 tools/kb.py agents` to write it again.
- `SYNTAX.md` holds the full rules for writing a note.

To check notes in CI, add one step. No setup is needed beyond Python:

    - run: python3 docs/kb/tools/kb.py lint

## Commands

Run these from the knowledge base folder.

| Command | What it does |
|---|---|
| `python3 tools/kb.py lint` | Check every note. Errors exit 1, warnings do not. |
| `python3 tools/kb.py new TYPE ID "Title" --tags a,b` | Start a note with the front matter and sections its type needs. |
| `python3 tools/kb.py find TEXT --type T --tag T --status S` | List matching notes. Every part is optional. |
| `python3 tools/kb.py links ID` | Show what a note links to and what links to it. |
| `python3 tools/kb.py commit "message"` | Lint, list the files, then commit only the knowledge base's files. Pushes if `kb.toml` says so. With `--dry-run` it stops after the list. |
| `python3 tools/kb.py syntax` | Rewrite `SYNTAX.md` after `kb.toml` changes. |
| `python3 tools/kb.py agents` | Write the pointer section into `AGENTS.md` and `CLAUDE.md`. |

## Settings in kb.toml

| Setting | Meaning |
|---|---|
| `name`, `purpose` | Shown in `SYNTAX.md`, in the README and in the session message. |
| `local_rules` | Text added to the end of `SYNTAX.md` for rules only this knowledge base has. |
| `notes_dir`, `entry` | The notes folder and the id of the entry note. Defaults: `notes`, `start-here`. |
| `max_lines` | Longest note allowed. `0` means no limit. |
| `extra_keys` | Front matter keys any note may carry after `tags`. |
| `[tags] min`, `max` | How many tags a note needs. |
| `[links] links_out`, `orphans`, `unreachable` | Each is `error`, `warn` or `off`. |
| `[style] dashes` | `error`, `warn` or `off` for em and en dashes. |
| `[style] banned_words` | Words the linter warns about. |
| `[secrets] scan` | Reject lines that look like tokens, passwords or keys. |
| `[git] mode` | `push` commits and pushes, `commit` only commits, `off` never commits. |
| `[types.NAME]` | One note type: `description`, required `sections`, required extra `keys`, `hub = true` for index types, and `review_days`. |

Two settings do more than check format:

- `review_days` on a type makes the linter warn when a `current` note of that type has not been
  updated for that many days. Check the note against the real thing, then change `updated`.
- A note with `covers: [src/app.py, src/db/]` in its front matter gets a warning when one of those
  paths changed in git after the note's `updated` date. The `codebase` preset requires `covers` on
  `component` notes.

## Updating

    claude plugin marketplace update kb-plugin && claude plugin update kb@kb-plugin
    pi update

Each knowledge base has its own copy of the tool. The session message says when a copy is older
than the plugin's, and the `kb-audit` skill updates it. By hand, replace `tools/kb.py` with the
new `tool/kb.py` and run `python3 tools/kb.py syntax`.

## Development

    python3 tests/test_kb.py

See [CONTRIBUTING.md](CONTRIBUTING.md), and the developer notes in [docs/kb](docs/kb) for how the
parts fit together and why. Changes are listed in [CHANGELOG.md](CHANGELOG.md). To report a
security problem, see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)

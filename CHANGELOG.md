# Changelog

This project follows [Semantic Versioning](https://semver.org). The version is the `VERSION` line
in `tool/kb.py`, and `package.json` carries the same number.

## 1.1.0 - 2026-12-28

- `commit` lists the files it takes, each marked new, changed or deleted, before it commits.
  `commit "message" --dry-run` lints and prints that list, and commits nothing.
- The `operations` preset asks for a new check of `reference` and `runbook` notes after 60 days,
  because machines and services change without anyone touching the notes. A knowledge base that
  exists already keeps its own `kb.toml`; add `review_days = 60` to those two types to get this.
- The `kb-audit` skill compares the notes with the real thing they describe, and ends with a test in
  which a fresh reader answers questions from the notes alone.

## 1.0.0 - 2026-12-26

First release.

- `tool/kb.py`: one file with no dependencies that lints, scaffolds, searches and commits a
  knowledge base according to its `kb.toml`. Runs on Python 3.9 or newer.
- Five presets: `general`, `operations`, `manual`, `codebase` and `commonplace`.
- `SYNTAX.md` is written from `kb.toml`, and lint fails when the two disagree.
- Lint warns when a note has not been checked for longer than its type allows, and when the files
  a note covers changed in git after the note was last updated.
- `init` writes a `README.md` in the knowledge base and a pointer in the project's `AGENTS.md` and
  `CLAUDE.md`, so people and agents without the plugin can use it.
- Plugin for Claude Code and package for pi: four skills (`kb-init`, `kb-note`, `kb-ask`,
  `kb-audit`), a message at the start of a session that names the knowledge base, and a lint run
  after a note is edited.

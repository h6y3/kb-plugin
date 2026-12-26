# Changelog

This project follows [Semantic Versioning](https://semver.org). The version is the `VERSION` line
in `tool/kb.py`, and `package.json` carries the same number.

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

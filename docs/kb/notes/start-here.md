---
id: start-here
title: Start here
type: index
status: current
created: 2026-12-26
updated: 2026-12-26
tags: [entry, index]
---
# Start here

How kb-plugin is built and why, for anyone who changes it. It is also a working example of a
knowledge base made with the `codebase` preset.

Every note follows the rules in `SYNTAX.md` at the top of this folder; run
`python3 tools/kb.py lint` before you finish.

Read first:

- [[overview-how-the-parts-fit]]: the tool, the presets and the two agent integrations.

The parts:

- [[component-tool]]: `tool/kb.py`, the one file that does the work.
- [[component-presets]]: the starting `kb.toml` for each kind of knowledge base.
- [[component-agent-integrations]]: the skills, the hooks and the pi extension.

Why it is built this way:

- [[decision-copy-the-tool-into-each-knowledge-base]]: why every knowledge base carries its own
  `tools/kb.py`.
- [[decision-write-syntax-from-config]]: why `SYNTAX.md` is generated and checked.

Jobs:

- [[howto-add-a-lint-rule]]: change what the linter checks.
- [[howto-release]]: publish a new version.
